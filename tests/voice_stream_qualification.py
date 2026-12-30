"""Real authenticated capture protocol qualification. --speech adds actual
local ASR of original synthetic speech using FFmpeg/flite, not a human WER test.
No tokens, audio or transcripts are emitted in the report."""
import argparse,concurrent.futures,http.client,json,os,re,struct,subprocess,time,wave,io
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--speech',action='store_true');p.add_argument('--report',type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[1];server=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True,env=dict(os.environ,RAGE_ASR_MODEL=os.environ.get('RAGE_ASR_MODEL','tiny')))
checks=[]
def check(name,fn):
    fn();checks.append(name);print(name,'PASS',flush=True)
try:
    host=re.search(r'http://([^/]+)/',server.stdout.readline())[1]
    c=http.client.HTTPConnection(host,timeout=8);c.request('GET','/');key=re.search(r'data-key="([^"]+)"',c.getresponse().read().decode())[1];c.close()
    def post(path,b=b'',auth=True):
        c=http.client.HTTPConnection(host,timeout=40);c.request('POST',path,b,{'Origin':'http://'+host,'X-RT':key if auth else 'invalid'});r=c.getresponse();raw=r.read();c.close();return r.status,json.loads(raw) if r.status==200 else raw.decode()
    def start(mode=b'en'):
        status,id=post('/voice-stream/start',mode);assert status==200,(status,id);return id
    def chunk(id,seq,pcm):return post('/voice-stream/chunk/'+id,struct.pack('<I',seq)+pcm)
    def finish(id,seq,n):return post('/voice-stream/finish/'+id,struct.pack('<II',seq,n))
    def cancel(id):return post('/voice-stream/cancel/'+id)
    zeros=b'\0'*32000
    def unauthorized():assert post('/voice-stream/start',b'en',False)[0]==403
    def duplicate():
        id=start();assert chunk(id,0,zeros)[0]==200;assert chunk(id,0,zeros)[0]==422;assert chunk(id,1,zeros)[0]==422
    def gap():
        id=start();assert chunk(id,1,zeros)[0]==422;assert finish(id,1,16000)[0]==422
    def tail():
        id=start();assert chunk(id,0,zeros)[0]==200;assert finish(id,1,16001)[0]==422;assert finish(id,1,16000)[0]==422
    def cancel_check():
        id=start();assert chunk(id,0,zeros)[0]==200;assert cancel(id)[0]==200;assert finish(id,1,16000)[0]==422
    def capacity():
        ids=[start() for _ in range(4)]
        assert post('/voice-stream/start',b'en')[0]==422
        for x in ids:assert cancel(x)[0]==200
    def silence():
        id=start();assert chunk(id,0,zeros)[0]==200;status,v=finish(id,1,16000);assert status==422 and 'No clear speech' in v;assert finish(id,1,16000)[0]==422
    def limit():
        id=start()
        for i in range(25):assert chunk(id,i,zeros)[0]==200
        assert chunk(id,25,b'\0\0')[0]==422
    for name,fn in [('authorization',unauthorized),('duplicate_revokes',duplicate),('gap_revokes',gap),('tail_mismatch',tail),('cancel_revokes',cancel_check),('bounded_capacity',capacity),('silence_abstains',silence),('duration_limit',limit)]:check(name,fn)
    if a.speech:
        pcm=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-f','lavfi','-i','flite=text=Keep the database unchanged and verify the result. Allow only two retries when the request times out.:voice=slt','-ar','16000','-ac','1','-f','s16le','pipe:1'],capture_output=True,check=True).stdout
        def actual():
            id=start();seq=0;preview=[];start_time=time.perf_counter()
            for offset in range(0,len(pcm),16000):
                status,ack=chunk(id,seq,pcm[offset:offset+16000]);assert status==200 and ack['next']==seq+1;seq+=1
                cumulative=min(offset+16000,len(pcm))
                if cumulative>=80000 and (cumulative-(preview[-1][0] if preview else 0))>=80000:
                    st,result=post('/voice-stream/preview/'+id);assert st==200 and result['draft'];preview.append((cumulative,result))
            assert preview and preview[0][1]['stable']==''
            st,final=finish(id,seq,len(pcm)//2);assert st==200 and final
            assert finish(id,seq,len(pcm)//2)[0]==422
            buffer=io.BytesIO()
            with wave.open(buffer,'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(pcm)
            status,baseline=post('/voice/en',buffer.getvalue());assert status==200 and final==baseline
            return {'preview_count':len(preview),'sealed_matches_batch':True,'total_seconds_including_baseline_decode':time.perf_counter()-start_time,'audio_seconds':len(pcm)/32000}
        actual_evidence=actual();checks.append('real_speech_final_matches_batch');print('real_speech_final_matches_batch PASS',actual_evidence,flush=True)
        def cancel_inflight():
            id=start()
            for i,o in enumerate(range(0,len(pcm),16000)):assert chunk(id,i,pcm[o:o+16000])[0]==200
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(post,'/voice-stream/preview/'+id);time.sleep(.04);assert cancel(id)[0]==200;st,_=future.result();assert st==422,'Cancelled preview unexpectedly delivered'
            assert finish(id,0,0)[0]==422
        check('inflight_cancel_revokes',cancel_inflight)
        def retry_final(id,seq,samples):
            attempts=0;deadline=time.monotonic()+26
            while True:
                status,result=finish(id,seq,samples)
                if status!=429:return status,result,attempts
                attempts+=1;assert time.monotonic()<deadline,'busy retry deadline';time.sleep(.1)
        def contention():
            ids=[start(),start()]
            for id in ids:
                for i,o in enumerate(range(0,len(pcm),16000)):assert chunk(id,i,pcm[o:o+16000])[0]==200
            n=(len(pcm)+15999)//16000
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                # Two independent finals can contend. Busy must preserve the
                # sealed bytes, rather than requiring a new recording.
                a=pool.submit(retry_final,ids[0],n,len(pcm)//2)
                b=pool.submit(retry_final,ids[1],n,len(pcm)//2)
                x,y=a.result(),b.result()
            assert x[0]==y[0]==200 and x[1]==y[1] and x[2]+y[2]>0,(x,y)
            assert finish(ids[0],n,len(pcm)//2)[0]==422
            return x[2]+y[2]
        retries=contention();checks.append('busy_preserves_sealed_recording');print('busy_preserves_sealed_recording PASS',retries,'retries',flush=True)
        def supersede():
            id=start()
            for i,o in enumerate(range(0,len(pcm),16000)):assert chunk(id,i,pcm[o:o+16000])[0]==200
            n=(len(pcm)+15999)//16000
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                prev=pool.submit(post,'/voice-stream/preview/'+id)
                time.sleep(.04)
                fin=retry_final(id,n,len(pcm)//2)
                old=prev.result()
            assert fin[0]==200 and fin[1] and old[0] in (200,422),(fin,old)
            assert finish(id,n,len(pcm)//2)[0]==422
        check('finish_supersedes_preview',supersede)
    report={'passed':len(checks),'total':12 if a.speech else 8,'checks':checks,'speech':actual_evidence if a.speech else None,'scope':'authenticated local chunking and rolling full-prefix ASR; resident weights, not an incremental neural decoder'}
    if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
finally:server.terminate();server.wait(timeout=10)
