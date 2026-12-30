"""Pin and execute the independent Blood reference model. No production IPC.
Requires Blood 0.0.26 and Clang 16+, explicitly installed by the operator."""
import os,re,shutil,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'blood/model'
blood=os.environ.get('BLOOD_BIN') or shutil.which('blood')
if not blood:raise SystemExit('Blood compiler unavailable.')
def run(args,timeout=240):
    p=subprocess.run([blood,*args],cwd=root,capture_output=True,text=True,timeout=timeout,check=True)
    return p.stdout+p.stderr
version=run(['--version'])
assert re.search(r'blood 0\.0\.26\b',version),version
print(version.strip())
print(run(['check']).strip())
for mode in ('vm','native'):
    output=run(['test','--engine',mode]);summary=re.search(r'picked=(\d+) executed=(\d+) passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)',output)
    assert summary and tuple(map(int,summary.groups()))==(637,637,637,0,0,0),output[-2000:]
    print(mode,summary.group())

root=root.parent/'runtime'
print(run(['check']).strip())
for mode in ('vm','native'):
    output=run(['test','--engine',mode]);summary=re.search(r'picked=(\d+) executed=(\d+) passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)',output)
    assert summary and tuple(map(int,summary.groups()))==(11,11,11,0,0,0),output[-2000:]
    print('runtime',mode,summary.group())
