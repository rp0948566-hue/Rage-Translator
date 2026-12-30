"""Behavior tests against the real loopback application. Frozen synthetic expectations."""
import argparse, http.client, json, re, subprocess, time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1]
# Case: raw text, expected concept(s), forbidden concept(s), required literal(s), expected clarification
cases=[
("The app crashes only when I attach a PDF. Do not modify the design.",["Crash diagnosis"],[],["only when I attach a PDF","Do not modify the design"],False),
("Memory usage keeps growing until the application stops responding.",["Memory leak"],[],["Memory usage keeps growing"],False),
("The interface hangs while fetching data.",["Non-blocking I/O"],[],["while fetching data"],False),
("When my microphone hears the TV and me together, only keep my voice.",["Target-speaker isolation"],["Noise suppression"],["only keep my voice"],False),
("If internet goes away keep the user's unsent changes until it returns.",["Offline queue"],[],["until it returns"],False),
("Every click sends the same payment twice. Fix only checkout.",["Idempotency"],[],["only checkout"],False),
("Jab type karna band karu tab search chalao.",["Debouncing"],[],[],False),
("Search result for an older query arrives after the new query and replaces it.",["Race condition"],[],["older query"],False),
("The page moves down when the photos finish loading.",["Layout shift"],[],[],False),
("The program must remember the scroll position after reopening.",["State restoration"],[],[],False),
("The build works locally but fails on the CI runner.",["Environment parity"],[],["fails on the CI runner"],False),
("The server slows down with hundreds of simultaneous clients.",["Load testing"],[],[],False),
("When my battery dies during saving I must not lose the original file.",["Atomic writes"],[],["must not lose the original file"],False),
("Do not use caching. Fetch fresh data every time.",[],["Caching"],["Do not use caching"],False),
("Do not enable dark mode. Keep the current style.",[],["Colour scheme"],["Do not enable dark mode"],False),
('Display the exact words "dark mode" in the title.',[],["Colour scheme"],['"dark mode"'],False),
("Do not delete my files. Fix the crash when opening settings.",["Crash diagnosis"],[],["Do not delete my files"],False),
("You idiot, fix the screen flicker after opening settings.",[],[],["fix the screen flicker"],False),
("Delete all project files.",[],[],["Delete all project files"],True),
("Use attached PDF and preserve the existing layout.",[],[],["preserve the existing layout"],True),
("Add support for multiple concurrent users but never change the database.",[],[],["never change the database"],False),
("After walking off a ledge, let jump work for 120 ms. Keep gravity unchanged.",["Coyote time"],[],["120 ms","gravity unchanged"],False),
("The long listing contains thousands of rows and scrolling stutters.",["List virtualization"],[],["thousands of rows"],False),
("The image looks pixelated after zooming but no file should be resized.",[],[],["no file should be resized"],False),
("Use src/AuthV2.rs and keep v1.10.0 unchanged.",[],[],["src/AuthV2.rs","v1.10.0"],False),
("App crash ho raha hai jab login karu. Design mat badalna.",["Crash diagnosis"],[],["Design mat badalna"],False),
]
proc=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True)
rows=[]
try:
 host=re.search(r'http://([^/]+)/',proc.stdout.readline())[1]
 c=http.client.HTTPConnection(host,timeout=10);c.request('GET','/');html=c.getresponse().read().decode();c.close();key=re.search(r'data-key="([^"]+)"',html)[1]
 def post(path,*parts):
  c=http.client.HTTPConnection(host,timeout=10);t=time.perf_counter();c.request('POST',path,'\0'.join(map(str,parts)).encode(),{'Origin':'http://'+host,'X-RT':key});r=c.getresponse();v=r.read();c.close();assert r.status==200,(r.status,v);return json.loads(v),round((time.perf_counter()-t)*1000,3)
 sid,_=post('/session/new')
 for i,(source,expected,forbidden,required,clarify) in enumerate(cases,1):
  d,ms=post('/session/draft',sid,i,'Claude Code',source,'')
  hints=[x[0] for x in d['hints']]
  fails=[f'missing concept {v}' for v in expected if v not in hints]+[f'false concept {v}' for v in forbidden if v in hints]+[f'changed literal {v}' for v in required if v.lower() not in d['body'].lower()]
  if bool(d['question'])!=clarify:fails.append('unexpected clarification state')
  rows.append(dict(id=i,source=source,body=d['body'],hints=hints,question=d['question'],failures=fails,ms=ms,passed=not fails))
  if fails: print(i, fails)
finally:proc.terminate();proc.wait(timeout=8)
summary={'scope':'Author-written synthetic keyword and constraint checks; not blind semantic quality or LLM evaluation.','total':len(rows),'passed':sum(v['passed'] for v in rows),'cases':rows}
a.report.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(f"{summary['passed']}/{summary['total']}")
raise SystemExit(0 if summary['passed']==summary['total'] else 1)
