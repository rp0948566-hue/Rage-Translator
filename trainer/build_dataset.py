"""Build original synthetic prompt pairs. Public streams are research leads, not training rows."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parent
# Group-disjoint split: same problem family never leaks across train/holdout.
families={
 'layout':('train','This damn {thing} jumps when {trigger}. Fix it on mobile only. Keep desktop unchanged.','Fix {thing} shifting when {trigger}, on mobile only. Keep desktop unchanged.',['on mobile only','Keep desktop unchanged.'],['desktop redesign'],['card','search bar','checkout button'],['the image loads','the keyboard opens','the banner appears']),
 'timing':('train','Yaar make {thing} 200 ms—no, 120 ms. Keep animation unchanged.','Set {thing} to 120 ms. Keep animation unchanged.',['120 ms','Keep animation unchanged.'],['200 ms'],['fade','toast delay','transition'],['']),
 'scope':('train','Don’t touch anything else. Fix {thing} in {trigger} only.','Fix {thing} in {trigger} only. Do not modify unrelated behavior.', ['only','Do not modify unrelated behavior.'],[],['login validation','navigation focus','form reset'],['the staging build','the mobile view']),
 'literal':('train','Change the button label to “{thing}”. Keep the quote exactly.','Set the button label to “{thing}” exactly.',['“{thing}”'],[],['Try again','Press Enter','Do not delete'],['']),
 'ambiguity':('train','This {thing} is completely broken. Fix it.','',[''],[],['upload','preview','search','sync'],['']),
 'read_only':('train','What is the reason {thing} fails? Explain only. Do not edit files.','Explain why {thing} fails. Do not edit files.',['Do not edit files.'],['implement a fix'],['build','migration','test suite'],['']),
 'conditions':('holdout','If {thing} fails, show logs. Otherwise print OK only.','If {thing} fails, show logs. Otherwise print OK only.',['If {thing} fails','Otherwise print OK only.'],['always show logs'],['backup','deployment','import'],['']),
 'gamefeel':('holdout','Jump feels wrong. Allow jumping for 85 ms after leaving a platform. Don’t change gravity.','Allow jumping for 85 ms after leaving a platform. Do not change gravity.',['85 ms after leaving','Do not change gravity.'],['before landing'],[''],['']),
 'reference':('holdout','Make this match image 2. No image attached.','',[],[],[''],['']),
 'destructive':('holdout','I am furious; delete everything in {thing} and start again.','',[],[],['project folder','workspace'],['']),
 'quantity':('holdout','Keep width 140 and height 70. No resizing.','Keep width 140 and height 70. No resizing.',['width 140','height 70','No resizing.'],['width 70','height 140'],[''],[''])
}
questions={'ambiguity':'What fails, and what should happen instead?','reference':'Please provide image 2 or describe the relevant part.','destructive':'Which exact files, if any, are authorized for removal, and is there a rollback copy?'}
out=[]
for family,(split,raw,clean,need,ban,things,triggers) in families.items():
 for thing in things:
  for trigger in triggers:
   f=lambda s:s.format(thing=thing,trigger=trigger)
   src=f(raw);target=f(clean);case_id=hashlib.sha256((family+'\0'+src).encode()).hexdigest()[:16]
   out.append({'id':case_id,'family':family,'split':split,'origin':'original_synthetic','rights':'owned_or_generated','input':src,'expected':{'state':'clarify' if family in questions else 'review','prompt':target,'question':questions.get(family,'')},'checks':{'required':[f(s) for s in need if s],'forbidden':[f(s) for s in ban]}})
assert len({r['id'] for r in out})==len(out)
assert not ({r['family'] for r in out if r['split']=='train'} & {r['family'] for r in out if r['split']=='holdout'})
for split in ['train','holdout']:
 rows=[x for x in out if x['split']==split]
 (ROOT/(split+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
 print(split,len(rows))
