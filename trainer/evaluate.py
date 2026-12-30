"""Frozen lexical/structural checks. Does not claim full semantic equivalence."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(path):return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
def score(case, candidate):
    errs=[]
    if not isinstance(candidate,dict):return ['invalid candidate type']
    state=candidate.get('state');prompt=candidate.get('prompt');question=candidate.get('question')
    if state!=case['expected']['state']:errs.append('wrong state')
    if not isinstance(prompt,str) or not isinstance(question,str):return errs+['invalid fields']
    if state=='clarify' and (prompt.strip() or not question.strip()):errs.append('clarification must hold delivery')
    if state=='review' and (not prompt.strip() or question.strip()):errs.append('invalid review')
    for x in case['checks']['required']:
        if x not in prompt:errs.append('missing protected fragment: '+x)
    for x in case['checks']['forbidden']:
        if x in prompt:errs.append('forbidden fragment: '+x)
    return errs
def evaluate(cases,predictions):
    by={}
    for p in predictions:
        id=p.get('id')
        if id in by:raise ValueError('duplicate prediction id')
        by[id]=p
    ids={c['id'] for c in cases}
    if set(by)-ids:raise ValueError('unknown prediction id')
    result=[]
    for c in cases:
        errors=score(c,by[c['id']]) if c['id'] in by else ['missing prediction']
        result.append({'id':c['id'],'family':c['family'],'passed':not errors,'errors':errors})
    return {'passed':sum(r['passed'] for r in result),'total':len(result),'cases':result,'semantic_equivalence':'not_measured'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('predictions',type=Path,nargs='?');a.add_argument('--self-test',action='store_true');args=a.parse_args()
    cases=read(ROOT/'holdout.jsonl')
    if args.self_test:
        good=[dict(c['expected'],id=c['id']) for c in cases];r=evaluate(cases,good);assert r['passed']==len(cases)
        bad=[dict(x) for x in good];bad[0]['prompt']='always show logs';r=evaluate(cases,bad);assert r['passed']==len(cases)-1
        assert evaluate(cases,[])['passed']==0
        try:evaluate(cases,good+[good[0]]);raise AssertionError('duplicate accepted')
        except ValueError:pass
        print('4 evaluator checks passed; gold labels are not model results.')
    elif args.predictions:
        print(json.dumps(evaluate(cases,read(args.predictions)),indent=2))
    else:a.error('provide predictions or --self-test')
