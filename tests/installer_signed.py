"""Test-only ephemeral Ed25519 credentials; no production publishing."""
import hashlib,json,pathlib,subprocess,tempfile,zipfile
script=pathlib.Path(__file__).resolve().parents[1]/'release/install_linux.py'
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td);root=p/'app'
 def ssl(*args):return subprocess.run(['/usr/bin/openssl',*map(str,args)],check=True,capture_output=True)
 def key(name):
    priv=p/(name+'.pem');pub=p/(name+'.pub')
    ssl('genpkey','-algorithm','ED25519','-out',priv);ssl('pkey','-in',priv,'-pubout','-out',pub);return priv,pub
 priv,pub=key('publisher');other,other_pub=key('other')
 def archive(label):
    path=p/(label+'.zip');files={'bin/rage-translator':label.encode(),'bin/rage-asr':b'asr','bin/rage-blood-guard':b'blood','models/ggml-tiny.bin':b'model','models/ggml-silero-v5.1.2.bin':b'vad','run.sh':b'run'}
    with zipfile.ZipFile(path,'w') as z:
      for k,v in files.items():z.writestr(k,v)
      z.writestr('SHA256SUMS',''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n' for k,v in files.items()))
    return path,hashlib.sha256(path.read_bytes()).hexdigest()
 def statement(label,digest,sequence,signer=priv,**extra):
    m=p/(label+'.json');s=p/(label+'.sig')
    m.write_text(json.dumps(dict(schema=1,product='rage-translator',platform='linux-x86_64',sequence=sequence,sha256=digest)|extra))
    ssl('pkeyutl','-sign','-inkey',signer,'-rawin','-in',m,'-out',s);return m,s
 checks=0
 def run(*args,ok=True):
    global checks
    checks+=1
    r=subprocess.run(['python3',str(script),'--root',str(root),*map(str,args)],capture_output=True,timeout=8)
    assert (r.returncode==0)==ok,(args,r.stderr);return r
 def install(z,m,s,k=pub,minimum=1,ok=True):
    run('install-signed',z,m,s,k,'--minimum',minimum,ok=ok)
 def active(d):assert (root/'current').readlink()==pathlib.Path('versions')/d
 a,ha=archive('v1');b,hb=archive('v2');c,hc=archive('v3')
 m1,s1=statement('one',ha,1);m2,s2=statement('two',hb,2)
 # Minimum and signature/digest check before first activation.
 install(a,m1,s1,minimum=2,ok=False)
 install(b,m1,s1,ok=False)
 install(a,m1,s1,other_pub,ok=False)
 assert not (root/'current').exists()
 install(a,m1,s1);active(ha)
 install(a,m1,s1);active(ha)
 install(b,m2,s2);active(hb)
 install(a,m1,s1,ok=False);active(hb)
 run('activate',ha,ok=False);run('install',a,ha,ok=False);active(hb)
 wrong,ws=statement('same-sequence',hc,2);install(c,wrong,ws,ok=False);active(hb)
 changed,cs=statement('other-key',hc,3,other);install(c,changed,cs,other_pub,ok=False);active(hb)
 bad,bs=statement('wrong-platform',hc,3,platform='windows-x86_64');install(c,bad,bs,ok=False);active(hb)
 bad,bs=statement('bool',hc,True);install(c,bad,bs,ok=False);active(hb)
 m3,s3=statement('three',hc,3)
 original=s3.read_bytes();s3.write_bytes(bytes([original[0]^1])+original[1:]);install(c,m3,s3,ok=False);active(hb);s3.write_bytes(original)
 # Simulate a crash after floor advanced but before pointer activation.
 policy=root/'signed-policy.json';obj=json.loads(policy.read_text());obj.update(sequence=3,sha256=hc);policy.write_text(json.dumps(obj))
 run('status',ok=False);install(b,m2,s2,ok=False);install(c,m3,s3);active(hc)
 run('uninstall');assert not (root/'current').exists() and policy.exists()
 install(a,m1,s1,ok=False);install(c,m3,s3);active(hc)
 # Recover first-install interruption; do not trust a preexisting dev tree
 # with a coherently modified local manifest and record.
 root=p/'interrupted';run('install',a,ha);(root/'current').unlink()
 target=root/'versions'/ha;payload=target/'bin/rage-translator';manifest=target/'SHA256SUMS';record=root/'manifests'/ha
 old=payload.read_bytes();om=manifest.read_text();orr=record.read_text()
 payload.write_bytes(b'changed');manifest.write_text(om.replace(hashlib.sha256(old).hexdigest(),hashlib.sha256(b'changed').hexdigest()));record.write_text(hashlib.sha256(manifest.read_bytes()).hexdigest())
 install(a,m1,s1,ok=False);assert not (root/'current').exists()
 payload.write_bytes(old);manifest.write_text(om);record.write_text(orr)
 install(a,m1,s1);active(ha)
 print(f'Signed installer: {checks} command checks passed (publisher, minimum, digest, update, rollback, equivocation, key rotation rejection, schema, tamper, crash recovery, uninstall floor).')
