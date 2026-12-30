"""Reproducible synthetic speech stress check via FFmpeg flite. Not human WER."""
import argparse,json,subprocess,tempfile,sys,wave
from pathlib import Path
root=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser();a.add_argument('--report',type=Path,required=True);args=a.parse_args()
texts=['Fix the layout on mobile only.','Keep the database unchanged.','Allow two retries only when the request times out.','Tell me which tests failed.']
with tempfile.TemporaryDirectory() as td:
    d=Path(td);manifest=[]
    def run(filters,path):
        subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','lavfi','-i',filters,'-ar','16000','-ac','1','-c:a','pcm_s16le',str(path)],check=True)
        with wave.open(str(path),'rb') as w: data=w.readframes(w.getnframes())
        with wave.open(str(path),'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(data)
    for i,t in enumerate(texts):
        path=d/f'speech{i}.wav';run(f"flite=text='{t}':voice=slt",path)
        manifest.append({'wav':path.name,'expected':t,'language':'en'})
    for name,filter in [('silence','anullsrc=r=16000:cl=mono:d=3'),('noise','anoisesrc=r=16000:a=0.1:d=3:seed=123'),('tone','sine=f=440:r=16000:d=3')]:
        path=d/f'{name}.wav';run(filter,path);manifest.append({'wav':path.name,'expected':'','language':'en'})
    (d/'manifest.json').write_text(json.dumps(manifest))
    subprocess.run([sys.executable,str(root/'tests/audio_qualification.py'),str(d/'manifest.json'),'--root',str(root),'--report',str(args.report.resolve())],check=True)
