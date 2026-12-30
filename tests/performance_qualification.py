"""Offline deterministic-draft latency and correctness qualification.

No real prompts or credentials are recorded. The harness starts only the
specified local Rage Translator executable and communicates on 127.0.0.1.
Numbers measure HTTP round trips, not AI generation, browser debounce, ASR,
queue delay before a worker starts, hardware acceleration, or semantic quality.
"""
import argparse,concurrent.futures,hashlib,http.client,json,math,os,platform,queue,re,subprocess,tempfile,threading,time
from pathlib import Path

# Provisional engineering targets, not marketing benchmarks or production SLA.
# id, concurrency, exact samples, p95 ms, p99 ms
SCENARIOS=(("single",1,100,25,150),("parallel8",8,300,25,150),("parallel16",16,500,75,250))
CODES=("ok","wrong","timeout","busy","http_error","transport_error","deadline")
def percentile(values,rank):
    if not 0<rank<=1:raise ValueError("Invalid percentile")
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in values):raise ValueError("Invalid sample")
    if not values:return None
    ordered=sorted(values)
    return ordered[math.ceil(len(ordered)*rank)-1]

def summarize(rows,expected,p95_limit,p99_limit):
    counts={c:0 for c in CODES};valid=[]
    for code,ms in rows:
        if code not in counts:raise ValueError("Unknown outcome")
        counts[code]+=1
        if code=="ok":valid.append(ms)
    p50=percentile(valid,.5);p95=percentile(valid,.95);p99=percentile(valid,.99)
    return {"expected":expected,"completed":len(rows),"outcomes":counts,
            "p50_ms":p50,"p95_ms":p95,"p99_ms":p99,"p95_limit_ms":p95_limit,"p99_limit_ms":p99_limit,
            "passed":expected>0 and len(rows)==expected and counts["ok"]==expected and p95<=p95_limit and p99<=p99_limit}

def gate(candidate,reports):
    ids=[r["id"] for r in reports]
    return candidate is True and len(ids)==len(set(ids)) and set(ids)==({s[0] for s in SCENARIOS}|{"session8"}) and all(r["passed"] is True for r in reports)

def measure(port,key,index,deadline):
    if time.monotonic()>=deadline:return "deadline",0
    # Synthetic source contains distinct exact numeric values for cross-request isolation.
    text=f"This damn panel jumps when the image loads. Keep {index} px."
    expected=f"This panel jumps when the image loads. Keep {index} px."
    start=time.perf_counter()
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=2)
    code="transport_error"
    try:
        conn.request("POST","/draft",("Plain\0"+text+"\0").encode(),{"Origin":f"http://127.0.0.1:{port}","X-RT":key})
        r=conn.getresponse();raw=r.read(65537)
        if r.status==503:code="busy"
        elif r.status!=200:code="http_error"
        elif len(raw)>65536:code="wrong"
        else:
            obj=json.loads(raw)
            code="ok" if isinstance(obj,dict) and obj.get("body")==expected and not obj.get("question") else "wrong"
    except TimeoutError:code="timeout"
    except (ValueError,UnicodeError):code="wrong"
    except (OSError,http.client.HTTPException):code="transport_error"
    finally:conn.close()
    return code,(time.perf_counter()-start)*1000

def scenario(port,key,definition,offset):
    id,workers,count,p95,p99=definition
    start=time.monotonic();deadline=start+20
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        rows=list(pool.map(lambda x:measure(port,key,x,deadline),range(offset,offset+count)))
    r=summarize(rows,count,p95,p99);elapsed=time.monotonic()-start
    r.update(id=id,workers=workers,elapsed_ms=round(elapsed*1000,2),successful_requests_per_second=round(r["outcomes"]["ok"]/max(elapsed,.0001),2))
    # Rounding happens after acceptance decision.
    for k in ("p50_ms","p95_ms","p99_ms"):
        if r[k] is not None:r[k]=round(r[k],3)
    return r

def session_scenario(port,key):
    workers,count=8,30
    deadline=time.monotonic()+20
    start=time.monotonic()
    def post(path,parts):
        c=http.client.HTTPConnection("127.0.0.1",port,timeout=2)
        try:
            c.request("POST",path,"\0".join(parts).encode(),{"Origin":f"http://127.0.0.1:{port}","X-RT":key})
            r=c.getresponse();data=r.read(65537)
            if r.status!=200 or len(data)>65536:raise ValueError("Session request failed")
            return json.loads(data)
        finally:c.close()
    def worker(index):
        rows=[];sid=None;control=False
        try:
            sid=post("/session/new",[])
            if not isinstance(sid,str) or not re.fullmatch("[a-f0-9]{48}",sid):raise ValueError("Session ID invalid")
            for rev in range(1,count+1):
                if time.monotonic()>=deadline:rows.append(("deadline",0));continue
                number=10000+index*count+rev
                source=f"This damn panel jumps when the image loads. Keep {number} px."
                expected=f"This panel jumps when the image loads. Keep {number} px."
                t=time.perf_counter();code="transport_error"
                try:
                    d=post("/session/draft",[sid,str(rev),"Plain",source,""])
                    code="ok" if isinstance(d,dict) and d.get("revision")==rev and d.get("body")==expected and not d.get("question") else "wrong"
                except TimeoutError:code="timeout"
                except (ValueError,UnicodeError):code="wrong"
                except (OSError,http.client.HTTPException):pass
                rows.append((code,(time.perf_counter()-t)*1000))
            control=True
        except (OSError,ValueError,http.client.HTTPException):
            pass
        finally:
            if isinstance(sid,str) and re.fullmatch("[a-f0-9]{48}",sid):
                try:control=post("/session/close",[sid,""]) is True and control
                except (OSError,ValueError,http.client.HTTPException):control=False
        return rows+[("transport_error",0)]*(count-len(rows)),control
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        nested=list(pool.map(worker,range(workers)))
    rows=[r for rs,_ in nested for r in rs]
    report=summarize(rows,workers*count,75,250)
    report["session_lifecycle_passed"]=all(ok for _,ok in nested)
    report["passed"]=report["passed"] and report["session_lifecycle_passed"]
    report.update(id="session8",workers=workers,elapsed_ms=round((time.monotonic()-start)*1000,2))
    for k in ("p50_ms","p95_ms","p99_ms"):
        if report[k] is not None:report[k]=round(report[k],3)
    return report

def run(exe,allow_preview=False):
    exe=Path(exe).resolve()
    h=hashlib.sha256()
    with exe.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    sha=h.hexdigest()
    proc=subprocess.Popen([str(exe),"--no-open"],cwd=exe.parent,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding="utf-8",errors="replace")
    q=queue.Queue(maxsize=1)
    threading.Thread(target=lambda:q.put(proc.stdout.readline()),daemon=True).start()
    try:
        line=q.get(timeout=15);candidate=line.startswith("Rage Translator 0.2-dev  •")
        if not candidate and not allow_preview:raise RuntimeError("Fresh candidate required.")
        m=re.search(r"http://127\.0\.0\.1:(\d{1,5})/",line)
        if not m or not 1<=int(m[1])<=65535:raise RuntimeError("Invalid local endpoint.")
        port=int(m[1]);c=http.client.HTTPConnection("127.0.0.1",port,timeout=4)
        try:
            c.request("GET","/");r=c.getresponse();html=r.read(65537)
        finally:c.close()
        m=re.search(rb'data-key="([a-f0-9A-F]{48})"',html)
        if r.status!=200 or not m:raise RuntimeError("Local session unavailable.")
        key=m[1].decode()
        # Warm-up has separately checked correctness, never hidden as a passing sample.
        warm=[measure(port,key,i,time.monotonic()+5) for i in range(10)]
        results=[];offset=1000
        for definition in SCENARIOS:
            results.append(scenario(port,key,definition,offset));offset+=definition[2]
        results.append(session_scenario(port,key) if candidate else {"id":"session8","passed":False,"status":"not_applicable_to_legacy"})
        return {"schema":1,"binary":"0.2-dev" if candidate else "legacy preview","binary_sha256":sha,
                "platform":platform.system(),"architecture":platform.machine(),"scope":"deterministic authenticated localhost HTTP round trip; not AI, ASR or semantic quality",
                "warmup_passed":all(code=="ok" for code,_ in warm),"scenarios":results,
                "gate_passed":all(code=="ok" for code,_ in warm) and gate(candidate,results)}
    finally:
        proc.kill();proc.wait(timeout=10);proc.stdout.close()

def atomic_report(path,r):
    path=Path(path);fd,tmp=tempfile.mkstemp(prefix=".perf-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f:json.dump(r,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe",type=Path,default=Path(__file__).resolve().parents[1]/"bin/rage-translator")
    p.add_argument("--allow-preview",action="store_true")
    p.add_argument("--report",type=Path)
    a=p.parse_args();r=run(a.exe,a.allow_preview)
    if a.report:atomic_report(a.report,r)
    print(json.dumps(r,indent=2));return 0 if r["gate_passed"] else 1
if __name__=="__main__":raise SystemExit(main())
