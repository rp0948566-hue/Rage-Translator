"""Black-box independent Blood process and fail-closed Linux copy qualification."""
import http.client,itertools,json,pathlib,re,shutil,subprocess,tempfile
root=pathlib.Path(__file__).resolve().parents[1]
helper=root/'bin/rage-blood-guard'
count=0
for current,checked,approved,sealed,ticket,pending,expired in itertools.product(range(3),range(3),range(3),range(2),range(2),range(2),range(2)):
    result=subprocess.run([str(helper),*map(str,(current,checked,approved,sealed,ticket,pending,expired))],timeout=2).returncode
    expected=current>0 and current==checked==approved and sealed and ticket and not pending and not expired
    assert result==(0 if expected else 1),(current,checked,approved,sealed,ticket,pending,expired,result)
    count+=1
assert subprocess.run([str(helper)],timeout=2).returncode==2
for invalid in ['foo','01','18446744073709551616']:
    assert subprocess.run([str(helper),invalid,invalid,invalid,'1','1','0','0'],timeout=2).returncode==1
def exercise(state):
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);(p/'bin').mkdir();(p/'models').mkdir()
        shutil.copy2(root/'bin/rage-translator',p/'bin/rage-translator')
        if state!='missing':shutil.copy2(helper,p/'bin/rage-blood-guard')
        if state=='invalid':(p/'bin/rage-blood-guard').write_bytes(b'not trusted')
        proc=subprocess.Popen([str(p/'bin/rage-translator'),'--no-open'],cwd=p,stdout=subprocess.PIPE,text=True)
        try:
            host=re.search(r'http://([^/]+)/',proc.stdout.readline())[1]
            c=http.client.HTTPConnection(host,timeout=5);c.request('GET','/');key=re.search(r'data-key="([^"]+)"',c.getresponse().read().decode())[1];c.close()
            def post(path,*parts):
                c=http.client.HTTPConnection(host,timeout=5);c.request('POST',path,'\0'.join(map(str,parts)).encode(),{'Origin':'http://'+host,'X-RT':key});r=c.getresponse();raw=r.read();c.close();return r.status,json.loads(raw) if r.status==200 else raw.decode()
            _,sid=post('/session/new')
            _,d=post('/session/draft',sid,1,'Plain','Keep the database unchanged.','')
            _,a=post('/session/review',sid,1,d['body'])
            assert a['ticket']
            status,value=post('/session/copy',sid,1,a['ticket'])
            if state=='valid':
                assert status==200 and value==d['body']
                _,a=post('/session/review',sid,1,d['body'])
                (p/'bin/rage-blood-guard').write_bytes(b'changed after verify')
                status,value=post('/session/copy',sid,1,a['ticket'])
            assert status==422 and 'authorization' in value.lower(),(state,status,value)
            assert post('/session/copy',sid,1,a['ticket'])[0]==422
        finally:proc.terminate();proc.wait(timeout=5)
for s in ['valid','missing','invalid']:exercise(s)
print(f'Blood native independent authorization: {count} exhaustive finite combinations; missing, invalid, post-verification mutation and consumed-ticket checks passed.')
