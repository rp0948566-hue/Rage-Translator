"""Reproduce the original synthetic advisory model; no external qualification."""
import hashlib,json,pathlib,subprocess,sys,tempfile
root=pathlib.Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
 d=pathlib.Path(td)
 subprocess.run([sys.executable,str(root/'trainer/train_coach.py'),'--report',str(d/'report.json'),'--emit',str(d/'weights.rs'),'--vectors',str(d/'vectors.tsv')],check=True,capture_output=True,timeout=15)
 r=json.loads((d/'report.json').read_text())
 assert (d/'weights.rs').read_bytes()==(root/'src/coach_weights.rs').read_bytes()
 assert (d/'vectors.tsv').read_bytes()==(root/'trainer/qualification/coach_model_vectors.tsv').read_bytes()
 assert r['model_sha256']==hashlib.sha256((d/'weights.rs').read_bytes()).hexdigest()
 assert r['train_rows']==864 and r['holdout_rows']==72 and r['passed']>=66
 assert r['accepted']>=52 and r['accepted']==r['accepted_correct']
 c=r['challenge'];assert c['total']==96 and c['passed']>=90
 assert c['accepted']>=72 and c['accepted']==c['accepted_correct']
 print('Coach reproducibility and frozen synthetic challenge: 66/72+, 90/96+, no errors in high-confidence selections.')
