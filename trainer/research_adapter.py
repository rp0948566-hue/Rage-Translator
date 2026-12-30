"""Optional Agent Reach source metadata probe, never installed or executed automatically.
Requires a user-approved local installation and explicit --run. Only listed public
YouTube URLs are permitted; no Instagram session/cookies or transcript retention.
"""
import argparse,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('id');p.add_argument('--run',action='store_true');args=p.parse_args()
source=next((s for s in json.loads((ROOT/'sources.json').read_text()) if s['id']==args.id),None)
if not source or not source['url'].startswith('https://www.youtube.com/watch?v='):p.error('only listed public YouTube sources supported by this adapter')
cmd=['agent-reach','read',source['url']]
if not args.run:print(json.dumps({'command':cmd,'execution':'not_run','research_only':True}));raise SystemExit(0)
exe=shutil.which(cmd[0])
if not exe:raise SystemExit('Agent Reach not installed. Follow its reviewed official documentation; do not install automatically.')
r=subprocess.run([exe,*cmd[1:]],capture_output=True,text=True,timeout=45,check=False)
if r.returncode:raise SystemExit('Agent Reach request returned an error; inspect channel setup locally.')
obj=json.loads(r.stdout);items=obj.get('items',[])
print(json.dumps({'ok':obj.get('ok'),'items':[{'title':i.get('title'),'url':i.get('url'),'author':i.get('author'),'published_at':i.get('published_at'),'has_text':bool(i.get('text'))} for i in items if isinstance(i,dict)],'research_only':True},ensure_ascii=False))
