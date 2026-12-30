"""Target-local CUDA diagnostic. Needs consented 16 kHz mono WAV manifest.
No cloud, no GPU claim from device presence alone; tracks resident worker PID.
This is a bounded local engineering test, not independent production proof.
"""
import argparse,concurrent.futures,http.client,json,os,pathlib,re,shutil,statistics,subprocess,time,wave
p=argparse.ArgumentParser();p.add_argument('--manifest',type=pathlib.Path);p.add_argument('--report',type=pathlib.Path,required=True);a=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[1]
def command(*args):
    return subprocess.run(args,capture_output=True,text=True,timeout=5,check=True).stdout.strip()
def report(data,code):
    a.report.write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data,indent=2));raise SystemExit(code)
if not shutil.which('nvidia-smi'):
    report({'status':'blocked','reason':'nvidia-smi unavailable; no target GPU exposed in this environment','gpu_inference_verified':False},2)
try:gpu=command('nvidia-smi','--query-gpu=name,driver_version,memory.total','--format=csv,noheader')
except (OSError,subprocess.SubprocessError):
    report({'status':'blocked','reason':'NVIDIA driver/device query failed','gpu_inference_verified':False},2)
if not a.manifest:report({'status':'blocked','gpu':gpu,'reason':'Provide consented labeled speech fixtures using --manifest','gpu_inference_verified':False},2)
fixtures=json.loads(a.manifest.read_text())
if len(fixtures)<20:report({'status':'blocked','gpu':gpu,'reason':'At least 20 preselected labeled utterances required','gpu_inference_verified':False},2)
def words(s):return re.findall(r'\w+',s.casefold())
def distance(x,y):
    row=list(range(len(y)+1))
    for i,u in enumerate(x,1):
        nxt=[i]
        for j,v in enumerate(y,1):nxt.append(min(row[j]+1,nxt[-1]+1,row[j-1]+(u!=v)))
        row=nxt
    return row[-1]
proc=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True,env=dict(os.environ,RAGE_ASR_BACKEND='resident'))
rows=[];observed=False
try:
    host=re.search(r'http://([^/]+)/',proc.stdout.readline())[1]
    c=http.client.HTTPConnection(host,timeout=5);c.request('GET','/');html=c.getresponse().read().decode();c.close();key=re.search(r'data-key="([^"]+)"',html)[1]
    def ask(f):
        path=a.manifest.parent/f['wav']
        with wave.open(str(path),'rb') as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,16000);duration=w.getnframes()/16000
        t=time.perf_counter();c=http.client.HTTPConnection(host,timeout=30);c.request('POST','/voice/'+f.get('language','auto'),path.read_bytes(),{'Origin':'http://'+host,'X-RT':key});r=c.getresponse();raw=r.read();c.close()
        ref=words(f['expected']);assert ref
        return {'ok':r.status==200,'seconds':time.perf_counter()-t,'audio_seconds':duration,'words':len(ref),'errors':distance(ref,words(json.loads(raw))) if r.status==200 else len(ref)}
    def gpu_process():
        # nvidia-smi reports actual processes owning GPU allocations. Check
        # against the specific local helper and server parent, not other apps.
        try:lines=command('nvidia-smi','--query-compute-apps=pid,used_gpu_memory','--format=csv,noheader,nounits').splitlines()
        except (OSError,subprocess.SubprocessError):return False
        for line in lines:
            try:
                pid,mem=map(int,line.split(','));s=pathlib.Path(f'/proc/{pid}/status').read_text()
                if mem>0 and re.search(r'^PPid:\s+'+str(proc.pid)+r'\s*$',s,re.M) and re.search(r'^Name:\s+rage-asr\s*$',s,re.M):return True
            except (ValueError,OSError):continue
        return False
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        for _ in range(3):
            for f in fixtures:
                future=pool.submit(ask,f)
                while not future.done():
                    observed=gpu_process() or observed;time.sleep(.15)
                rows.append(future.result())
finally:proc.terminate();proc.wait(timeout=5)
rtfs=sorted(x['seconds']/x['audio_seconds'] for x in rows);p95=rtfs[max(0,__import__('math').ceil(len(rtfs)*.95)-1)]
wer=sum(x['errors'] for x in rows)/sum(x['words'] for x in rows);coverage=sum(x['ok'] for x in rows)/len(rows)
passed=observed and coverage==1 and p95<=1 and wer<=.05
report({'status':'pass' if passed else 'fail','gpu':gpu,'gpu_process_observed':observed,'cases':len(rows),'coverage':coverage,'wer':wer,'p95_realtime_factor':p95,'provisional_targets':{'coverage':1,'wer_max':.05,'p95_rtf_max':1},'scope':'local selected fixtures; not an independent or all-conditions guarantee'},0 if passed else 1)
