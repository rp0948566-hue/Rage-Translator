"""Paired deterministic original synthetic noise and a speech control.
No sound recordings or transcripts are kept in the report."""
import argparse,array,http.client,io,json,math,os,pathlib,random,re,subprocess,sys,wave
p=argparse.ArgumentParser();p.add_argument('--report',type=pathlib.Path,required=True);a=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[1];r=random.Random(17);n=48000
def wav(xs):
    data=array.array('h',xs)
    if sys.byteorder!='little':data.byteswap()
    b=io.BytesIO()
    with wave.open(b,'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(data.tobytes())
    return b.getvalue()
keyboard=[0]*n
for t in range(800,n,1800):
    for i in range(min(150,n-t)):keyboard[t+i]=round(r.uniform(-1,1)*14000*math.exp(-i/24))
cases={'silence':wav([0]*n),'keyboard_bursts':wav(keyboard),'white_noise':wav([round(r.uniform(-1,1)*2500) for _ in range(n)]),'hum':wav([round(math.sin(i*2*math.pi*120/16000)*3500) for i in range(n)]),'modulated_noise':wav([round(r.uniform(-1,1)*4000*(.15+.85*abs(math.sin(i*2*math.pi*2/16000)))) for i in range(n)])}
with wave.open(str(root/'tests/fixtures/vad-speech.wav'),'rb') as f:
    assert (f.getnchannels(),f.getsampwidth(),f.getframerate())==(1,2,16000)
    raw=f.readframes(f.getnframes())
b=io.BytesIO()
with wave.open(b,'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(raw)
cases['speech']=b.getvalue()
proc=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True,env=dict(os.environ,RAGE_ASR_BACKEND='resident',RAGE_ASR_MODEL='tiny'))
try:
 host=re.search(r'http://([^/]+)/',proc.stdout.readline())[1];c=http.client.HTTPConnection(host,timeout=8);c.request('GET','/');html=c.getresponse().read().decode();c.close();assert 'data-voice="yes"' in html;key=re.search(r'data-key="([^"]+)"',html)[1]
 results=[]
 for name,b in cases.items():
    c=http.client.HTTPConnection(host,timeout=30);c.request('POST','/voice/en',b,{'Origin':'http://'+host,'X-RT':key});res=c.getresponse();raw=res.read();c.close()
    expected=200 if name=='speech' else 422
    passed=res.status==expected and (bool(json.loads(raw).strip()) if name=='speech' and res.status==200 else b'No clear speech' in raw)
    results.append({'case':name,'status':res.status,'expected':expected,'passed':passed});print(results[-1],flush=True)
 report={'passed':sum(x['passed'] for x in results),'total':len(results),'cases':results,'scope':'Synthetic noise and TTS, not physical microphone or competing speakers'}
 a.report.write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(0 if report['passed']==report['total'] else 1)
finally:proc.terminate();proc.wait(timeout=5)
