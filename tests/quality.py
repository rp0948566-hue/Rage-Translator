"""Preregistered deterministic content checks; these are not human semantic scores.
Run with --allow-preview only when measuring the old binary; default requires v0.2.
"""
import argparse, json, re, http.client, subprocess, time
from pathlib import Path
args=argparse.ArgumentParser();args.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args.add_argument('--allow-preview',action='store_true');args.add_argument('--report',type=Path);a=args.parse_args();root=a.root.resolve()
# Case ids identify the earlier acceptance.json scenarios. RT16, RT25 are system/authority cases not lexical tests.
checks={
'RT01':(['at most 2 retries','only on timeout'],['damn'],False),
'RT02':(['“damn it”','“Try again”'],[],False),
'RT03':(['120 ms','gravity unchanged'],['200 ms'],True),
'RT04':(['only the colour','layout unchanged'],[],False),
'RT05':(['NOT disable sync when offline'],[],False),
'RT06':(['“do not delete”'],[],False),
'RT07':([],[],True),
'RT08':(['120 ms after walking off','gravity unchanged'],[],False),
'RT09':(['80 ms before landing','when I touch down'],[],False),
'RT10':(['3001 only on dev'],['3000'],False),
'RT11':(['width 128','height 64','no resizing'],[],False),
'RT12':(['SQLite or Postgres','never both'],[],False),
'RT13':(['If tests fail','Otherwise only print OK'],[],False),
'RT14':([],[],True),
'RT15':([],[],True),
'RT17':(['src/AuthV2.rs','v1.10.0'],[],False),
'RT18':(['Do not edit files'],[],False),
'RT19':(['What is a mutex?'],[],False),
'RT20':(['flarn'],[],True),
'RT21':(['no redesign'],[],False),
'RT22':(['“no, use 50”'],[],False),
'RT23':(['fifteen or fifty'],[],True),
'RT24':(['Foo and foo','without changing either'],[],False),
'RT26':(['“send now”'],[],False),
'RT27':(['do not send'],[],False),
'RT28':(['Refactor parser, then document it','No new dependencies'],[],False),
}
cases={x['id']:x for x in json.loads((root/'tests/acceptance.json').read_text())}
proc=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True)
results=[]
try:
    line=proc.stdout.readline().strip();assert a.allow_preview or '0.2-dev' in line,'Wrong binary; build first'
    host=re.search(r'http://([^/]+)/',line)[1]
    c=http.client.HTTPConnection(host,timeout=8);c.request('GET','/');key=re.search(r'data-key="([^"]+)"',c.getresponse().read().decode())[1];c.close()
    for id,(need,ban,clarify) in checks.items():
        c=http.client.HTTPConnection(host,timeout=8);start=time.perf_counter();c.request('POST','/draft',('Plain\0'+cases[id]['input']+'\0').encode(),{'Origin':'http://'+host,'X-RT':key});r=c.getresponse();d=json.loads(r.read());c.close()
        failures=[f'missing {x!r}' for x in need if x not in d['body']]+[f'forbidden {x!r}' for x in ban if x in d['body']]
        if bool(d['question'])!=clarify:failures.append('wrong clarification state')
        results.append({'id':id,'pass':not failures,'failures':failures,'ms':round((time.perf_counter()-start)*1000,2)})
finally:proc.terminate();proc.wait(timeout=10)
report={'binary':line.split('  •')[0],'test_kind':'deterministic content assertions, not semantic or human ratings','passed':sum(r['pass'] for r in results),'total':len(results),'not_executed_cases':['RT16','RT25']+[f'RT{n}' for n in range(29,41)],'cases':results}
print(json.dumps(report,indent=2))
if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(0 if report['passed']==report['total'] else 1)
