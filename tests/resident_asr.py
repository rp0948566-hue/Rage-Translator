"""Black-box verification of persistent weights, isolation, crash reset.
Generated TTS fixtures; no recordings, transcripts or secrets saved."""
import argparse,http.client,io,json,os,pathlib,re,signal,subprocess,time,wave
p=argparse.ArgumentParser();p.add_argument('--report',type=pathlib.Path);a=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[1]
def wav(text):
    raw=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-f','lavfi','-i','flite=text='+text+':voice=slt','-ar','16000','-ac','1','-f','s16le','pipe:1'],capture_output=True,check=True).stdout
    buf=io.BytesIO()
    with wave.open(buf,'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(raw)
    return buf.getvalue()
one=wav('Keep the database unchanged. Verify the result.');two=wav('The weather is warm and the sky is blue.')
def run(backend):
    proc=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True,env=dict(os.environ,RAGE_ASR_BACKEND=backend,RAGE_ASR_MODEL='tiny'))
    try:
        host=re.search(r'http://([^/]+)/',proc.stdout.readline())[1]
        c=http.client.HTTPConnection(host,timeout=5);c.request('GET','/');html=c.getresponse().read().decode();c.close();assert 'data-voice="yes"' in html
        key=re.search(r'data-key="([^"]+)"',html)[1]
        def ask(b):
            t=time.perf_counter();c=http.client.HTTPConnection(host,timeout=28)
            c.request('POST','/voice/en',b,{'Origin':'http://'+host,'X-RT':key});r=c.getresponse();raw=r.read();c.close()
            return r.status,json.loads(raw) if r.status==200 else None,time.perf_counter()-t
        def children():
            found=set()
            for f in pathlib.Path('/proc').glob('[0-9]*/status'):
                try:
                    text=f.read_text()
                    if re.search(r'^PPid:\s+'+str(proc.pid)+r'\s*$',text,re.M) and re.search(r'^Name:\s+rage-asr\s*$',text,re.M):
                        found.add(int(f.parent.name))
                except (FileNotFoundError,PermissionError,ProcessLookupError):pass
            return found
        seq=[]
        for i,b in enumerate([one,two,one]):
            status,text,sec=ask(b);assert status==200 and text;seq.append((text,sec))
            if backend=='resident':
                ids=children();assert len(ids)==1,ids
                if i==0:pid=next(iter(ids))
                else:assert ids=={pid},ids
        assert seq[0][0]==seq[2][0] and seq[0][0]!=seq[1][0]
        if backend=='resident':
            os.kill(pid,signal.SIGKILL);time.sleep(.05)
            assert ask(one)[0]==422
            status,text,sec=ask(one);assert status==200 and text==seq[0][0];new=children();assert len(new)==1 and pid not in new
        return {'seconds':[x[1] for x in seq],'outputs':[x[0] for x in seq]}
    finally:proc.terminate();proc.wait(timeout=5)
x=run('resident');y=run('cli')
report={'resident_seconds':x['seconds'],'cli_seconds':y['seconds'],'outputs_identical_to_cli':x['outputs']==y['outputs'],'same_worker_three_requests':True,'independent_decode_no_carryover_on_fixture':True,'crash_fails_closed_then_restores':True,'scope':'two synthetic speech utterances, Tiny model on Linux CPU; not full accuracy or GPU qualification'}
print(json.dumps(report,indent=2))
if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
