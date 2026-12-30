"""Portable stdin/stdout protocol; never opens browser, clipboard or network."""
import json,pathlib,subprocess
root=pathlib.Path(__file__).resolve().parents[1]
exe=root/'bin/rage-translator'
def run(target,data):
    return subprocess.run([str(exe),'--draft-stdin',target],input=data,capture_output=True,timeout=4)
def ok(target,data):
    p=run(target,data);assert p.returncode==0,p.stderr;d=json.loads(p.stdout);assert d['approved'] is False;return d
assert ok('Plain',b'This damn panel jumps when the image loads. Keep 120 px.')['body']=='This panel jumps when the image loads. Keep 120 px.'
assert ok('Cursor',b'Fix the panel.')['body'].startswith('Request for Cursor')
assert ok('Plain',b'The jump is garbage.')['state']=='clarify'
assert ok('Plain',b' ')['state']=='empty'
assert ok('Claude Code','No changes to the animation. सुधार करें।'.encode())['state']=='review'
for target,raw in [('bad',b'test'),('Plain',b'\xff'),('Plain',b'a\0b'),('Plain',b'x'*48001)]:
    assert run(target,raw).returncode!=0
assert any(k=='Memory leak' for k,v in ok('Plain',b'RAM usage steadily rises over time.')['hints'])
assert not ok('Plain',b'Do not use dark mode.')['hints']
assert not ok('Plain',b'Display "dark mode" literally.')['hints']
print('Portable stdin adapter: 12/12 tests passed; candidate only, never auto-delivered.')
