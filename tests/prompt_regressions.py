"""Fixed synthetic regression suite against actual portable Rust adapter."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--suite',type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[1]
cases=json.loads((a.suite or root/'trainer/qualification/prompt_regressions.json').read_text())
rows=[]
for x in cases:
    r=subprocess.run([str(root/'bin/rage-translator'),'--draft-stdin','Plain'],input=x['source'],capture_output=True,text=True,timeout=5,check=True)
    out=json.loads(r.stdout)
    checks=[out['state']==x['state'],out['approved'] is False]
    checks += [v in out['body'] for v in x['required']]
    checks += [v not in out['body'] for v in x['forbidden']]
    rows.append({'id':x['id'],'family':x['family'],'pass':all(checks),'expected_state':x['state'],'actual_state':out['state'],'failed_checks':sum(not c for c in checks)})
    if not all(checks):print(x['id'],x['source'],'->',out['state'],out['body'])
summary={'passed':sum(x['pass'] for x in rows),'total':len(rows),'families':{},'cases':rows,'scope':'fixed synthetic, self-authored regression assertions, not independent semantic evaluation'}
for f in sorted({x['family'] for x in rows}):
    sub=[x for x in rows if x['family']==f]
    summary['families'][f]={'passed':sum(x['pass'] for x in sub),'total':len(sub)}
a.report.write_text(json.dumps(summary,indent=2)+'\n')
print(summary['passed'], '/',summary['total'])
raise SystemExit(0 if summary['passed']==summary['total'] else 1)
