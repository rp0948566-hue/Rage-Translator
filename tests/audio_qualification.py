"""Target-laptop offline batch-ASR qualification using user-consented fixture WAVs.
A fixture manifest is JSON [{"wav":"file.wav","expected":"exact transcript","language":"en"}].
No audio/data is sent off device; output contains timings and WER, not transcripts.
This cannot measure streaming partial latency or competing-speaker safety.
"""
import argparse, json, re, subprocess, time, http.client, wave
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--report',type=Path,default=Path('audio-qualification.json'));p.add_argument('--denoise',action='store_true');a=p.parse_args()
def words(s):return re.findall(r'\w+',s.casefold(),flags=re.UNICODE)
def distance(x,y):
    row=list(range(len(y)+1))
    for i,u in enumerate(x,1):
        nxt=[i]
        for j,v in enumerate(y,1):nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(u!=v)))
        row=nxt
    return row[-1]
root=a.root.resolve();manifest=json.loads(a.manifest.read_text());assert isinstance(manifest,list) and manifest,'Empty manifest'
server=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True)
results=[]
try:
    line=server.stdout.readline();assert '0.2-dev' in line,'Build candidate first'
    host=re.search(r'http://([^/]+)/',line)[1];c=http.client.HTTPConnection(host,timeout=8);c.request('GET','/');key=re.search(r'data-key="([^"]+)"',c.getresponse().read().decode())[1];c.close()
    for i,f in enumerate(manifest):
        path=(a.manifest.parent/f['wav']).resolve();lang=f.get('language','auto');assert lang in {'en','hi','auto'}
        with wave.open(str(path),'rb') as w:
            assert w.getframerate()==16000 and w.getsampwidth()==2 and w.getnchannels()==1 and 0<w.getnframes()<=400000,'Expected 16 kHz mono 16-bit WAV up to 25 s'
            duration=w.getnframes()/16000
        t=time.perf_counter();c=http.client.HTTPConnection(host,timeout=40);c.request('POST','/voice/'+lang+('/denoise' if a.denoise else ''),path.read_bytes(),{'Origin':'http://'+host,'X-RT':key});r=c.getresponse();raw=r.read();c.close();elapsed=time.perf_counter()-t;reference=words(f['expected'])
        if r.status!=200:results.append({'fixture':i,'status':r.status,'seconds':elapsed,'audio_seconds':duration,'reference_words':len(reference),'speech_preflight_abstention':r.status==422 and b'No clear speech detected' in raw});continue
        hypothesis=words(json.loads(raw));results.append({'fixture':i,'status':r.status,'seconds':elapsed,'audio_seconds':duration,'word_errors':distance(reference,hypothesis),'reference_words':len(reference),'noise_hallucination':not reference and bool(hypothesis)})
finally:server.terminate();server.wait(timeout=10)
speech=[x for x in results if x.get('reference_words',0)>0]
noise=[x for x in results if x.get('reference_words')==0]
report={'end_to_end_wer':sum(x.get('word_errors',x['reference_words']) if x['status']==200 else x['reference_words'] for x in speech)/max(1,sum(x['reference_words'] for x in speech)),'speech_coverage':sum(x['status']==200 for x in speech)/len(speech) if speech else None,'accepted_speech_wer':sum(x.get('word_errors',0) for x in speech if x['status']==200)/max(1,sum(x['reference_words'] for x in speech if x['status']==200)),'noise_safe_abstentions':sum(x.get('speech_preflight_abstention',False) for x in noise),'noise_cases':len(noise),'cases':results,'successful':sum(x['status']==200 for x in results),'total':len(results),'streaming_partial_latency':'unmeasured','target_gpu':'unverified'}
a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
