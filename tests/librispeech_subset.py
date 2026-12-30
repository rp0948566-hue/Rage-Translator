"""A reproducible fixed, small human-speech subset of LibriSpeech test-clean.
Not a full leaderboard result. Reads FLAC members without extracting archive
paths, chooses 8 distinct speakers with deterministic stable hash ordering and
duration 2–6 seconds, independent of recognition output."""
import argparse,hashlib,json,os,subprocess,sys,tarfile,tempfile,wave
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as td:
    d=Path(td);manifest=[];trans={};audio={}
    with tarfile.open(a.archive,'r:gz') as ar:
        for member in ar:
            if not member.isfile() or member.size>10_000_000:continue
            if member.name.endswith('.trans.txt'):
                for line in ar.extractfile(member).read().decode().splitlines():
                    key,text=line.split(' ',1);trans[key]=text
            elif member.name.endswith('.flac'):
                key=Path(member.name).stem;audio[key]=ar.extractfile(member).read()
    speakers=set()
    for key in sorted(set(audio)&set(trans),key=lambda k:hashlib.sha256(('rage-librispeech-v1:'+k).encode()).digest()):
        sp=key.split('-')[0]
        if sp in speakers:continue
        path=d/f'{key}.wav'
        data=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-f','flac','-i','pipe:0','-f','s16le','-ar','16000','-ac','1','pipe:1'],input=audio[key],capture_output=True,check=True).stdout
        if not 64000<=len(data)<=192000:continue
        with wave.open(str(path),'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(data)
        manifest.append({'wav':path.name,'expected':trans[key],'language':'en'});speakers.add(sp)
        if len(speakers)==8:break
    assert len(manifest)==8
    (d/'manifest.json').write_text(json.dumps(manifest))
    (out/'librispeech-subset-selection.json').write_text(json.dumps({'dataset':'LibriSpeech test-clean CC BY 4.0 https://openslr.org/12','rule':'stable SHA256 key order, first 8 distinct speakers with 2–6 s audio, no model-based selection','utterances':[x['wav'][:-4] for x in manifest]},indent=2))
    for model in ['tiny','base','small-q5_1']:
        env=dict(os.environ,RAGE_ASR_MODEL=model)
        subprocess.run([sys.executable,str(root/'tests/audio_qualification.py'),str(d/'manifest.json'),'--root',str(root),'--report',str(out/f'librispeech-{model}.json')],env=env,check=True,stdout=subprocess.DEVNULL)
        print(model,json.loads((out/f'librispeech-{model}.json').read_text())['end_to_end_wer'],flush=True)
