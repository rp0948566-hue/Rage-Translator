"""Fixture-based transactional installer regressions; no changes to real home."""
import hashlib,pathlib,subprocess,tempfile,zipfile
root=pathlib.Path(__file__).resolve().parents[1];script=root/'release/install_linux.py'
with tempfile.TemporaryDirectory() as tmp:
 p=pathlib.Path(tmp);dest=p/'installed'
 def package(n,corrupt=False,traversal=False):
    z=p/f'{n}.zip'
    files={'bin/rage-translator':b'engine'+str(n).encode(),'bin/rage-asr':b'asr','bin/rage-blood-guard':b'guard','models/ggml-tiny.bin':b'model','models/ggml-silero-v5.1.2.bin':b'vad','run.sh':b'run'}
    with zipfile.ZipFile(z,'w') as f:
     for k,v in files.items():f.writestr(k,v)
     manifest='\n'.join(hashlib.sha256(v).hexdigest()+'  ./'+k for k,v in files.items())+'\n'
     f.writestr('SHA256SUMS',manifest if not corrupt else manifest.replace('bin/rage-asr','wrong'))
     if traversal:f.writestr('../escape','bad')
    return z,hashlib.sha256(z.read_bytes()).hexdigest()
 def cmd(*args,ok=True):
    result=subprocess.run(['python3',str(script),'--root',str(dest),*map(str,args)],capture_output=True,timeout=5)
    assert (result.returncode==0)==ok,result.stderr
    return result
 a,ha=package(1);b,hb=package(2)
 cmd('install',a,ha);assert (dest/'current/bin/rage-translator').read_bytes()==b'engine1'
 cmd('install',b,hb);assert (dest/'current/bin/rage-translator').read_bytes()==b'engine2'
 cmd('activate',ha);assert (dest/'current/bin/rage-translator').read_bytes()==b'engine1'
 cmd('install',b,'0'*64,ok=False)
 c,hc=package(3,corrupt=True);cmd('install',c,hc,ok=False)
 d,hd=package(4,traversal=True);cmd('install',d,hd,ok=False)
 assert not (p/'escape').exists() and (dest/'current/bin/rage-translator').read_bytes()==b'engine1'
 # A coherent modification of both installed payload and internal manifest is rejected.
 tree=dest/'versions'/hb;payload=tree/'bin/rage-translator';m=tree/'SHA256SUMS'
 original=payload.read_bytes();original_manifest=m.read_text()
 payload.write_bytes(b'tampered');m.write_text(original_manifest.replace(hashlib.sha256(original).hexdigest(),hashlib.sha256(b'tampered').hexdigest()))
 cmd('activate',hb,ok=False);cmd('uninstall',ok=False)
 assert (dest/'current/bin/rage-translator').read_bytes()==b'engine1'
 payload.write_bytes(original);m.write_text(original_manifest)
 # Legacy installs must recover their record via the trusted archive, not local data.
 (dest/'manifests'/hb).unlink();cmd('activate',hb,ok=False)
 cmd('install',b,hb);cmd('activate',ha)
 (dest/'keep-user-data').write_text('preserve')
 cmd('uninstall');assert not (dest/'current').exists() and (dest/'keep-user-data').read_text()=='preserve'
 assert not any((dest/'versions').iterdir()) and not any((dest/'manifests').iterdir())
 print('Linux installer: install, atomic upgrade, rollback, digest/manifest/traversal rejection, coherent tamper rejection, trusted legacy recovery, unchanged active version and uninstall preservation passed.')
