"""Measure real deterministic local draft output; no network beyond loopback."""
import argparse
import subprocess
import re
import http.client
import json
from pathlib import Path
from evaluate import read,evaluate

ROOT=Path(__file__).resolve().parent

def gate(version,passed,total):
    return version=="Rage Translator 0.2-dev" and type(total) is int and type(passed) is int and total>0 and passed==total

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--binary-root',type=Path,default=ROOT.parent)
    p.add_argument('--report',type=Path,default=ROOT/'model-report.json')
    p.add_argument('--allow-preview',action='store_true',help="Measure an old development preview; never passes the candidate gate.")
    a=p.parse_args()
    root=a.binary_root.resolve();cases=read(ROOT/'holdout.jsonl')
    proc=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True)
    pred=[]
    try:
        line=proc.stdout.readline().strip()
        version=line.split('  •')[0]
        if not a.allow_preview and version!="Rage Translator 0.2-dev":
            raise RuntimeError("Fresh v0.2 candidate required.")
        host=re.search(r'http://(127\.0\.0\.1:\d+)/',line)[1]
        with_connection=http.client.HTTPConnection(host,timeout=10)
        try:
            with_connection.request('GET','/')
            key=re.search(r'data-key="([^"]+)"',with_connection.getresponse().read().decode())[1]
        finally:
            with_connection.close()
        for case in cases:
            c=http.client.HTTPConnection(host,timeout=10)
            try:
                c.request('POST','/draft',('Plain\0'+case['input']+'\0').encode(),{'Origin':'http://'+host,'X-RT':key})
                r=c.getresponse();d=json.loads(r.read())
                if r.status!=200:raise RuntimeError("Draft failed.")
                pred.append({'id':case['id'],'state':'clarify' if d.get('question') else 'review','prompt':'' if d.get('question') else d['body'],'question':d.get('question','')})
            finally:c.close()
    finally:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
    report=evaluate(cases,pred);report['binary']=version
    report['route']='deterministic draft, not optional AI inference'
    report['candidate_gate_passed']=gate(version,report['passed'],report['total'])
    a.report.write_text(json.dumps(report,indent=2)+'\n')
    print(f"{version}: {report['passed']}/{report['total']}")
    return 0 if report['candidate_gate_passed'] else 1

if __name__=='__main__':raise SystemExit(main())
