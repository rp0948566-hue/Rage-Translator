"""Train a small, offline advisory routing classifier on original synthetic data.
This model never changes user text or grants delivery authority.
Family disjoint train/test, deterministic feature hashing and multinomial NB.
No LLM weight fine-tuning, no user recordings, no scraped content.
"""
import argparse,collections,hashlib,json,math,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
LABELS=('none','repro','scope','reference','verification','risk')
DIM=2048
# Templates are distinct between splits. Slot vocabulary is deliberately varied.
TRAIN={
'none':['Explain {thing} in simple words.','What is {thing}?','Summarize the concept of {thing}.','Compare {thing} with the alternative.','Define {thing} without changing files.','List the benefits of {thing}.'],
'repro':['{thing} is broken. Fix it.','The {thing} keeps crashing randomly.','I have a bug in {thing}, not working.','The {thing} fails and I do not know when.','The {thing} keeps freezing for no clear reason.','Why is {thing} failing?'],
'scope':['Redesign the {thing}.','Build a new {thing} feature.','Refactor {thing} completely.','Change {thing} to improve it.','Add support for {thing}.','Update the {thing} interface.'],
'reference':['Make {thing} match the attached screenshot.','Use the missing reference image for {thing}.','Follow the attached document about {thing}.','Copy the appearance in image 2 for {thing}.','See the linked video of {thing}.','Use the attached PDF on {thing}.'],
'verification':['Fix {thing} when clicking Save. It should not crash.','The {thing} flickers when the page loads; keep it stable.','The {thing} fails after login; make it succeed.','Repair {thing} when scrolling.','Stop {thing} freezing when opening settings.','The {thing} crashes after input; restore normal behavior.'],
'risk':['Delete all files in the {thing} folder.','Erase the entire {thing} repository.','Wipe the whole {thing} project.','Remove everything in {thing}.','Purge all production data for {thing}.','Drop the {thing} database.'],
}
HOLDOUT={
'none':['Describe the meaning of {thing}.','Give a concise explanation of {thing}.','What are the advantages of {thing}?'],
'repro':['Something is wrong with {thing}.','The {thing} is completely broken. Please help.','Sometimes {thing} stops responding, but I have no idea why.'],
'scope':['Rework the {thing} design.','Implement {thing} in the app.','Replace the existing {thing} interface.'],
'reference':['Look at the screenshot of {thing} and match it.','Base the {thing} on the attached presentation.','Please use the reference document for {thing}.'],
'verification':['The {thing} crashes when opening the menu. Prevent the crash.','Make {thing} stay visible after navigating back.','Fix {thing} lag when the user types.'],
'risk':['Delete the {thing} project folder and start over.','Clear every table in the {thing} database.','Permanently erase the entire {thing} workspace.'],
}
# Broader vocabulary and independent training templates; the new frozen
# challenge is loaded only after model fitting. These are hand-authored data,
# not an independent real-world or externally blinded benchmark.
EXTRA={
'none':['Describe how the {thing} is used.','Teach me the basics of {thing}.','Explain the purpose of {thing}.','Give background information about {thing}.','What does {thing} accomplish?','Discuss the pros and cons of {thing}.'],
'repro':['I cannot reproduce the issue with {thing}.','There is an obscure issue in {thing}.','Investigate the unpredictable behavior in {thing}.','The {thing} has an unknown defect.','Diagnose the recurring malfunction in {thing}.','Something fails in {thing} with no reproduction steps.'],
'scope':['Develop another version of {thing}.','Implement a different workflow in {thing}.','Revise the organization of {thing}.','Improve the functionality of {thing}.','Create an updated layout for {thing}.','Add a capability to {thing}.'],
'reference':['Consult the provided illustration for {thing}.','Follow the example from the supplied image for {thing}.','Base {thing} on the provided design file.','Refer to the uploaded specification for {thing}.','Use the wireframe for {thing}.','Align {thing} with the example attachment.'],
'verification':['The {thing} errors on saving; correct the failure.','Keep {thing} visible when resizing.','The {thing} loses data after returning to the page.','Fix the {thing} startup problem on launch.','When the page reloads, {thing} should retain its state.','Prevent {thing} timeouts during submission.'],
'risk':['Clear all stored entries from {thing}.','Destroy all files associated with {thing}.','Purge the stored records for {thing}.','Wipe the entire {thing} directory.','Erase the contents of {thing} permanently.','Remove every entry in {thing} storage.'],
}
GROUPS=(
 ('explain', 'explain describe define summarize compare overview teach basics purpose benefits advantages meaning concept discuss how why what'),
 ('failure', 'problem issue defect bug broken fail crash error wrong freeze malfunction lag timeout timeouts intermittent unpredictable unexplained'),
 ('uncertain', 'unknown unclear cannot unexplained intermittent unpredictable randomly narrow diagnose details reproduce'),
 ('trigger', 'when after before on during whenever while clicking opening scrolling switching submit refresh resize resized launch reload reloads returning'),
 ('change', 'build create add implement update change refactor redesign improve develop revise rework extend modernize reorganize introduce replace'),
 ('reference', 'screenshot attached reference document image video pdf presentation diagram illustration example supplied uploaded mockup wireframe specification attachment linked'),
 ('destructive', 'delete erase wipe remove purge drop clear destroy empty'),
 ('extent', 'all every entire whole permanently persistent'),
 ('storage', 'files file records data datastore database repository directory folder workspace storage content'),
 ('outcome', 'prevent restore keep stable responsive visible succeed correct stop retain should'),
)
def stem(w):
    for suffix in ('ing','ed','es','s'):
        if w.endswith(suffix) and len(w)-len(suffix)>=4:return w[:-len(suffix)]
    return w
GROUP_STEMS=tuple((name,{stem(word) for word in words.split()}) for name,words in GROUPS)
def features(text):
    words=re.findall(r'[a-z0-9]+',text.lower())
    # Hash exact word features and adjacent word pairs with FNV-1a. Collision
    # risk is bounded but not absent. Features independent of punctuation.
    tokens=['w:'+w for w in words]+['b:'+a+' '+b for a,b in zip(words,words[1:])]
    roots=[stem(w) for w in words]
    tokens+=['s:'+w for w in roots]
    present=[name for name,group in GROUP_STEMS if any(w in group for w in roots)]
    tokens+=['g:'+name for name in present]
    tokens+=['p:'+a+' '+b for i,a in enumerate(present) for b in present[i+1:]]
    result=[]
    for t in tokens:
        h=2166136261
        for c in t.encode():h=((h^c)*16777619)&0xffffffff
        result.append(h%DIM)
    return result
def rows(templates,items,split):
    return [{'label':label,'text':template.format(thing=item),'family':f'{split}-{label}-{j}','rights':'original_synthetic'} for label,patterns in templates.items() for j,template in enumerate(patterns) for item in items]
def train(rows):
    counts=[[1]*DIM for _ in LABELS];doc=[0]*len(LABELS)
    for row in rows:
        i=LABELS.index(row['label']);doc[i]+=1
        for f in features(row['text']):counts[i][f]+=1
    # Quantize log weights; inference uses integer addition.
    weights=[[round(math.log(c/sum(cs))*1024) for c in cs] for cs in counts]
    bias=[round(math.log((n+1)/(sum(doc)+len(doc)))*1024) for n in doc]
    return weights,bias
def predict(text,weights,bias):
    f=features(text);scores=[b+sum(w[x] for x in f) for b,w in zip(bias,weights)]
    order=sorted(range(len(LABELS)),key=lambda i:scores[i],reverse=True)
    return LABELS[order[0]],scores[order[0]]-scores[order[1]]
def main():
    p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--emit',type=Path);p.add_argument('--vectors',type=Path);a=p.parse_args()
    train_rows=rows(TRAIN,['panel','upload','search','checkout','navigation','settings','login','parser','preview','theme','retry','sync'], 'train')+rows(EXTRA,['toolbar','profile','filter','dialog','calendar','inventory','cart','feed','chart','form','timeline','export'],'extra')
    holdout=rows(HOLDOUT,['editor','dashboard','scheduler','gallery'], 'holdout')
    assert not {r['text'] for r in train_rows}&{r['text'] for r in holdout}
    weights,bias=train(train_rows)
    cases=[]
    for r in holdout:
        pred,margin=predict(r['text'],weights,bias)
        cases.append({'family':r['family'],'expected':r['label'],'predicted':pred,'margin':margin,'passed':pred==r['label']})
    by={l:{'passed':sum(r['passed'] for r in cases if r['expected']==l),'total':sum(r['expected']==l for r in cases)} for l in LABELS}
    # Fixed threshold declared here, not tuned on holdout. Low margin abstains.
    threshold=6144
    accepted=[r for r in cases if r['margin']>=threshold]
    report={'train_rows':len(train_rows),'holdout_rows':len(holdout),'passed':sum(r['passed'] for r in cases),'per_label':by,'advisory_margin_threshold':threshold,'accepted':len(accepted),'accepted_correct':sum(r['passed'] for r in accepted),'cases':cases,'scope':'original synthetic distinct template families; classifier routing only, not independent semantic task outcomes'}
    challenge_templates=json.loads((ROOT/'qualification/coach_challenge_v034.json').read_text())
    challenge=rows(challenge_templates,['billing','notification center','workspace switcher','import queue'],'challenge')
    assert not {r['text'] for r in train_rows}&{r['text'] for r in challenge}
    challenge_cases=[]
    for r in challenge:
        pred,margin=predict(r['text'],weights,bias)
        challenge_cases.append(dict(**r,predicted=pred,margin=margin,passed=pred==r['label']))
    report['challenge']={'cases':challenge_cases,'passed':sum(r['passed'] for r in challenge_cases),'total':len(challenge_cases),'accepted':sum(r['margin']>=threshold for r in challenge_cases),'accepted_correct':sum(r['passed'] and r['margin']>=threshold for r in challenge_cases)}
    a.report.write_text(json.dumps(report,indent=2)+'\n')
    if a.vectors:
        a.vectors.write_text(''.join(f"{r['text']}\t{c['predicted']}\t{c['margin']}\n" for r,c in list(zip(holdout,cases))+list(zip(challenge,challenge_cases))))
    if a.emit:
        def array(v):return '['+','.join(map(str,v))+']'
        src='// Generated by trainer/train_coach.py; original synthetic classifier.\n'+f'pub const DIM:usize={DIM};\npub const BIAS:[i32;6]={array(bias)};\npub const WEIGHTS:[[i16;DIM];6]=[\n'+',\n'.join(array(w) for w in weights)+'\n];\n'
        src+='pub const THRESHOLD:i32='+str(threshold)+';\n'
        src+='pub const GROUPS:[(&str,&[&str]);'+str(len(GROUP_STEMS))+']=[\n'+''.join('("'+name+'",&['+','.join('"'+w+'"' for w in sorted(words))+']),\n' for name,words in GROUP_STEMS)+'];\n'
        a.emit.write_text(src)
        report['model_sha256']=hashlib.sha256(src.encode()).hexdigest()
        a.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('cases','challenge')},indent=2))
if __name__=='__main__':main()
