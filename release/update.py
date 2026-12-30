"""Offline, explicit signed Windows executable staging and verification.

No network, secret signing key, automatic execution, automatic update, or
destructive response. Requires an independently trusted Ed25519 public key and
OpenSSL. Local state is not protected against an attacker with the same account
or administrator access; deletion/rollback of all local state needs an external
trust anchor. A header check is not proof that a binary actually works.
"""
import argparse,contextlib,hashlib,json,os,platform,re,shutil,stat,subprocess,tempfile
from pathlib import Path
from pack import bounded,unique_pairs
from windows_build import valid_pe_header
MAX_EXE=512*1024*1024
MAX_META=16384
ED25519_PREFIX=bytes.fromhex("302a300506032b6570032100")

def regular(path):
    m=Path(path).lstat()
    if not stat.S_ISREG(m.st_mode) or getattr(m,"st_file_attributes",0)&0x400:
        raise ValueError("Expected regular file.")
    return m

def directory(path):
    m=Path(path).lstat()
    if not stat.S_ISDIR(m.st_mode) or getattr(m,"st_file_attributes",0)&0x400:
        raise ValueError("Expected non-reparse directory.")

def read(path,limit):
    regular(path);return bounded(path,limit)

def digest(data):return hashlib.sha256(data).hexdigest()

@contextlib.contextmanager
def lock(root,create=False):
    root=Path(root)
    if create:root.mkdir(parents=True,exist_ok=True)
    directory(root)
    guard=root/".update-lock"
    try:guard.mkdir()
    except FileExistsError:raise ValueError("Update lock exists; verify recovery before removing it.") from None
    try:yield
    finally:guard.rmdir()

def verified_manifest(data,sig,key):
    if len(data)>MAX_META or len(sig)!=64:raise ValueError("Release metadata size invalid.")
    with tempfile.TemporaryDirectory(prefix="rt-update-verify-") as tmp:
        t=Path(tmp);m=t/"manifest";s=t/"signature";k=t/"public.pem"
        m.write_bytes(data);s.write_bytes(sig);k.write_bytes(key)
        def openssl(*args):
            r=subprocess.run(["openssl",*args],capture_output=True,timeout=8,check=False)
            if r.returncode:raise ValueError("Release signature or public key rejected.")
            return r.stdout
        der=openssl("pkey","-pubin","-in",str(k),"-pubout","-outform","DER")
        if len(der)!=44 or not der.startswith(ED25519_PREFIX):raise ValueError("Trust key must be Ed25519.")
        openssl("pkeyutl","-verify","-pubin","-inkey",str(k),"-rawin","-in",str(m),"-sigfile",str(s))
    d=json.loads(data.decode("utf-8"),object_pairs_hook=unique_pairs)
    if not isinstance(d,dict) or set(d)!={"schema","product","platform","version","size","sha256"}:raise ValueError("Unknown release fields.")
    if type(d["schema"]) is not int or d["schema"]!=1 or d["product"]!="rage-translator" or d["platform"]!="windows-x64":raise ValueError("Wrong release identity.")
    if type(d["version"]) is not int or not 1<=d["version"]<=2**53-1:raise ValueError("Invalid release version.")
    if type(d["size"]) is not int or not 1<=d["size"]<=MAX_EXE:raise ValueError("Invalid artifact size.")
    if not isinstance(d["sha256"],str) or not re.fullmatch("[a-f0-9]{64}",d["sha256"]):raise ValueError("Invalid artifact digest.")
    return d,digest(der)

def artifact_dir(root,version,sha):
    return root/("v"+str(version)+"-"+sha)

def state(root):
    p=root/"state.json"
    if not p.exists() and not p.is_symlink():
        if any(x.name!=".update-lock" for x in root.iterdir()):raise ValueError("Missing state with existing installation files; recovery required.")
        return None
    d=json.loads(read(p,MAX_META),object_pairs_hook=unique_pairs)
    if not isinstance(d,dict) or set(d)!={"version","sha256","key_sha256","manifest_sha256"}:raise ValueError("Invalid state.")
    if type(d["version"]) is not int or not 1<=d["version"]<=2**53-1:raise ValueError("Invalid state version.")
    for k in ("sha256","key_sha256","manifest_sha256"):
        if not isinstance(d[k],str) or not re.fullmatch("[a-f0-9]{64}",d[k]):raise ValueError("Invalid state digest.")
    return d

def verify_bytes(path,manifest,destination=None):
    regular(path);h=hashlib.sha256();n=0
    with Path(path).open("rb") as src:
        with (Path(destination).open("xb") if destination else contextlib.nullcontext()) as out:
            header=src.read(65536)
            if not valid_pe_header(header):raise ValueError("Expected Windows x64 PE.")
            for block in (header,):
                n+=len(block);h.update(block)
                if out:out.write(block)
            while True:
                block=src.read(1024*1024)
                if not block:break
                n+=len(block)
                if n>manifest["size"]:raise ValueError("Artifact size mismatch.")
                h.update(block)
                if out:out.write(block)
            if n!=manifest["size"] or h.hexdigest()!=manifest["sha256"]:raise ValueError("Artifact integrity failure.")
            if out:out.flush();os.fsync(out.fileno())

def atomic_state(root,d):
    fd,tmp=tempfile.mkstemp(prefix=".state-",dir=root)
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(d,f,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,root/"state.json")
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def current_locked(root,public_key,st):
    if st is None:raise ValueError("Nothing installed.")
    folder=artifact_dir(root,st["version"],st["sha256"]);directory(folder)
    data=read(folder/"release.json",MAX_META);sig=read(folder/"release.sig",64);key=read(public_key,4096)
    m,fingerprint=verified_manifest(data,sig,key)
    if (m["version"],m["sha256"],fingerprint,digest(data))!=(st["version"],st["sha256"],st["key_sha256"],st["manifest_sha256"]):raise ValueError("Installed metadata differs from state.")
    exe=folder/"Rage-Translator.exe";verify_bytes(exe,m);return exe

def verify_current(root,public_key):
    root=Path(root)
    with lock(root):return current_locked(root,public_key,state(root))

def install(root,manifest,signature,exe,public_key):
    root=Path(root)
    data=read(manifest,MAX_META);sig=read(signature,64);key=read(public_key,4096)
    m,fingerprint=verified_manifest(data,sig,key)
    with lock(root,create=True):
        old=state(root)
        if old:
            if old["key_sha256"]!=fingerprint:raise ValueError("Trust key changed; independent recovery required.")
            if m["version"]<=old["version"]:raise ValueError("Replay or downgrade rejected.")
            current_locked(root,public_key,old)
        target=artifact_dir(root,m["version"],m["sha256"])
        if target.exists() or target.is_symlink():raise ValueError("Version already staged; recovery required.")
        with tempfile.TemporaryDirectory(prefix=".stage-",dir=root) as tmp:
            snapshot=Path(tmp)/"release";snapshot.mkdir()
            verify_bytes(exe,m,snapshot/"Rage-Translator.exe")
            (snapshot/"release.json").write_bytes(data);(snapshot/"release.sig").write_bytes(sig)
            # The active pointer is changed last. No old artifact is deleted.
            os.rename(snapshot,target)
            atomic_state(root,dict(version=m["version"],sha256=m["sha256"],key_sha256=fingerprint,manifest_sha256=digest(data)))
    return m["version"]

def launch_current(root,public_key,host=None,launcher=None):
    """Explicitly start a verified installed executable; no silent fallback.
    Starting a process is not proof that its UI rendered or native tests passed.
    """
    if (host or platform.system())!="Windows" or platform.machine().lower() not in ("amd64","x86_64"):
        raise ValueError("Windows x64 launch requires a native Windows x64 host.")
    root=Path(root)
    def start(exe):
        return subprocess.Popen([str(exe)],cwd=exe.parent,shell=False).pid
    with lock(root):
        exe=current_locked(root,public_key,state(root)).resolve()
        return (launcher or start)(exe)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True,type=Path);p.add_argument("--trusted-key",required=True,type=Path)
    sub=p.add_subparsers(dest="action",required=True)
    i=sub.add_parser("stage");i.add_argument("manifest",type=Path);i.add_argument("signature",type=Path);i.add_argument("exe",type=Path)
    sub.add_parser("verify");sub.add_parser("launch")
    a=p.parse_args()
    try:
        if a.action=="stage":print(json.dumps({"staged_version":install(a.root,a.manifest,a.signature,a.exe,a.trusted_key),"launched":False}))
        elif a.action=="verify":verify_current(a.root,a.trusted_key);print(json.dumps({"integrity_verified":True,"launched":False}))
        else:launch_current(a.root,a.trusted_key);print(json.dumps({"integrity_verified":True,"process_started":True,"ui_verified":False}))
        return 0
    except (OSError,ValueError,subprocess.SubprocessError) as e:
        print("Release blocked:",e);return 1
if __name__=="__main__":raise SystemExit(main())
