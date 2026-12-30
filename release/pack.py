"""Verify an offline prompt pack with an independently provisioned Ed25519 public key.
No network, install, execution, private-key generation, or automatic activation.
The caller must keep a trusted monotonic minimum and use the returned verified
object, never re-read the original mutable files after verification.
"""
from pathlib import Path
import argparse,json,subprocess,tempfile
MAX_BYTES=65536
PROFILES={'General','Plain','Cursor','Claude Code','Codex','ChatGPT','Claude','Gemini','GitHub Copilot','Windsurf','Perplexity'}
def bounded(path,size):
    with Path(path).open('rb') as f:
        data=f.read(size+1)
    if not data or len(data)>size:raise ValueError('invalid size')
    return data
def unique_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON field')
        d[k]=v
    return d
def verify(payload,signature,public_key,minimum=1):
    try:
        if type(minimum) is not int or minimum<1:return None
        data=bounded(payload,MAX_BYTES);sig=bounded(signature,64);key=bounded(public_key,4096)
        if len(sig)!=64:return None
        # Verify exactly the immutable byte copies that will be parsed.
        with tempfile.TemporaryDirectory(prefix='rage-pack-') as tmp:
            root=Path(tmp);m=root/'msg';s=root/'sig';k=root/'key'
            m.write_bytes(data);s.write_bytes(sig);k.write_bytes(key)
            r=subprocess.run(['openssl','pkeyutl','-verify','-pubin','-inkey',str(k),'-rawin','-in',str(m),'-sigfile',str(s)],capture_output=True,timeout=5,check=False)
            if r.returncode!=0:return None
        obj=json.loads(data.decode('utf-8'),object_pairs_hook=unique_pairs)
        if not isinstance(obj,dict) or set(obj)!={'schema','version','profiles'}:return None
        if type(obj['schema']) is not int or obj['schema']!=1:return None
        if type(obj['version']) is not int or not minimum<=obj['version']<=2**53-1:return None
        profiles=obj['profiles']
        if not isinstance(profiles,dict) or not profiles or set(profiles)-PROFILES:return None
        for value in profiles.values():
            if not isinstance(value,str) or not value.strip() or len(value)>8192 or '\0' in value or '<|' in value:return None
        return obj
    except (OSError,ValueError,UnicodeError,subprocess.SubprocessError):return None
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('payload');p.add_argument('signature');p.add_argument('public_key');p.add_argument('--minimum',required=True,type=int);a=p.parse_args()
    result=verify(a.payload,a.signature,a.public_key,a.minimum)
    if result is None:raise SystemExit('Pack rejected; retain trusted existing pack.')
    print(json.dumps({'verified':True,'version':result['version'],'profiles':sorted(result['profiles'])}))
