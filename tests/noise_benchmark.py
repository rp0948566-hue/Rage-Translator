"""Paired synthetic corruption of public LibriSpeech human speech.
No vendor comparisons, no speech/ref publication. Same examples and noise
per arm; rejected speech counts as deletion. Output aggregates and IDs only.
"""
import argparse,array,hashlib,json,math,os,random,statistics,subprocess,sys,tarfile,tempfile,wave
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--model',default='base',choices=['tiny','base','small-q5_1']);p.add_argument('--speakers',type=int,default=8);p.add_argument('--neural',type=Path,help='Optional official DeepFilterNet CLI research comparator');a=p.parse_args()
assert 1<=a.speakers<=40
root=Path(__file__).resolve().parents[1];out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
def rms(xs):return math.sqrt(sum(x*x for x in xs)/len(xs))
def save(path,signal):
    scale=min(1.,32000/max(1,max(abs(x) for x in signal)))
    values=array.array('h',(round(x*scale) for x in signal))
    if sys.byteorder!='little':values.byteswap()
    with wave.open(str(path),'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(values.tobytes())
with tempfile.TemporaryDirectory() as td:
    d=Path(td);trans={};audio={}
    with tarfile.open(a.archive,'r:gz') as ar:
        for member in ar:
            if not member.isfile() or member.size>10_000_000:continue
            if member.name.endswith('.trans.txt'):
                for line in ar.extractfile(member).read().decode().splitlines():
                    key,text=line.split(' ',1);trans[key]=text
            elif member.name.endswith('.flac'):
                key=Path(member.name).stem;audio[key]=ar.extractfile(member).read()
    speakers=set();manifest=[];groups=[]
    for key in sorted(set(audio)&set(trans),key=lambda k:hashlib.sha256(('rage-noise-v1:'+k).encode()).digest()):
        sp=key.split('-')[0]
        if sp in speakers:continue
        data=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-f','flac','-i','pipe:0','-f','s16le','-ar','16000','-ac','1','pipe:1'],input=audio[key],capture_output=True,check=True).stdout
        if not 64000<=len(data)<=192000:continue
        x=array.array('h');x.frombytes(data)
        if sys.byteorder!='little':x.byteswap()
        speakers.add(sp);r=random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:16],16))
        no=[r.uniform(-1,1) for _ in x]
        fan=[];low=0
        for i,n in enumerate(no):
            low=.96*low+.04*n
            fan.append(.45*math.sin(2*math.pi*120*i/16000)+.16*math.sin(2*math.pi*360*i/16000)+1.5*low)
        for name,noise,snr in [('clean',None,None),('white_5db',no,5),('fan_0db',fan,0)]:
            gain=0. if noise is None else rms(x)/max(rms(noise),1e-9)*10**(-snr/20)
            signal=x if noise is None else [u+v*gain for u,v in zip(x,noise)]
            f=d/f'{key}-{name}.wav';save(f,signal)
            manifest.append({'wav':f.name,'expected':trans[key],'language':'en'});groups.append((key,name))
        if len(speakers)==a.speakers:break
    assert len(speakers)==a.speakers
    (d/'manifest.json').write_text(json.dumps(manifest))
    env=dict(os.environ,RAGE_ASR_MODEL=a.model)
    results={}
    for arm in (['neural'] if a.neural else ['raw','denoise']):
        path=out/f'{arm}.json'
        if arm=='neural':
            input48=d/'input48';input48.mkdir();processed=d/'neural';processed.mkdir();converted=d/'converted';converted.mkdir()
            inputs=[]
            for f in manifest:
                src=d/f['wav'];target=input48/f['wav']
                subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',str(src),'-ar','48000','-ac','1',str(target)],check=True);inputs.append(str(target))
            neural_start=__import__('time').perf_counter()
            subprocess.run([str(a.neural.resolve()),'-D','-a','20','-o',str(processed),*inputs],check=True,capture_output=True,timeout=300)
            neural_seconds=__import__('time').perf_counter()-neural_start
            for f in manifest:
                data=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-i',str(processed/f['wav']),'-ar','16000','-ac','1','-f','s16le','pipe:1'],capture_output=True,check=True).stdout
                with wave.open(str(converted/f['wav']),'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(data)
            (converted/'manifest.json').write_text(json.dumps(manifest))

        args=[sys.executable,str(root/'tests/audio_qualification.py'),str((converted if arm=='neural' else d)/'manifest.json'),'--root',str(root),'--report',str(path)]
        if arm=='denoise':args.append('--denoise')
        subprocess.run(args,env=env,check=True,stdout=subprocess.DEVNULL)
        cases=json.loads(path.read_text())['cases']; results[arm]={}
        for group in ['clean','white_5db','fan_0db']:
            c=[case for case,(_,g) in zip(cases,groups) if g==group]
            n=sum(v['reference_words'] for v in c);e=sum(v.get('word_errors',v['reference_words']) for v in c)
            results[arm][group]={'word_errors':e,'reference_words':n,'wer':e/n,'accepted':sum(v['status']==200 for v in c),'total':len(c),'median_seconds':statistics.median(v['seconds'] for v in c)}
        print(arm,results[arm],flush=True)
    summary={'dataset':'LibriSpeech test-clean, CC BY 4.0, https://openslr.org/12','selection':'first distinct speakers in stable SHA-256 order rage-noise-v1, 2-6s; no result-based selection','model':a.model,'paired':True,'groups':groups,'results':results}
    if a.neural:summary['neural_helper_sha256']=hashlib.sha256(a.neural.read_bytes()).hexdigest();summary['neural_processing_seconds']=neural_seconds;summary['neural_attenuation_limit_db']=20
    (out/('neural-summary.json' if a.neural else 'summary.json')).write_text(json.dumps(summary,indent=2)+'\n')
