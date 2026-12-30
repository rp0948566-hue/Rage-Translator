"""Unprivileged transactional Linux development install/rollback/uninstall.
Authenticity relies on an independently trusted expected archive SHA-256.
No network, no sudo, no shell startup changes, no auto-execution on install.
"""
import argparse,fcntl,hashlib,json,os,re,shutil,stat,subprocess,tempfile,zipfile
from pathlib import Path
MAX=600*1024*1024
DIGEST=re.compile(r'[a-f0-9]{64}')
REQUIRED={'bin/rage-translator','bin/rage-asr','bin/rage-blood-guard','models/ggml-tiny.bin','models/ggml-silero-v5.1.2.bin','run.sh','SHA256SUMS'}
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def name(path):
    if not path or any(x in ('','.','..') for x in path.split('/')) or any(c in path for c in ('\\',':','\0')) or any(ord(c)<32 for c in path):raise ValueError('unsafe package path')
    return path
def manifest(path):
    if path.stat().st_size>2*1024*1024:raise ValueError("manifest too large")
    out={}
    for line in path.read_text().splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})  (?:\./)?(.+)',line)
        if not m:raise ValueError('invalid manifest')
        digest,rel=m.groups();name(rel)
        if rel in out or rel=='SHA256SUMS':raise ValueError('duplicate manifest')
        out[rel]=digest
    return out
def verify_tree(tree):
    files={}
    for p in tree.rglob('*'):
        if p.is_symlink():raise ValueError('symlink in installed tree')
        if p.is_dir():continue
        if not p.is_file():raise ValueError('nonregular installed entry')
        files[p.relative_to(tree).as_posix()]=p
    if not REQUIRED<=files.keys():raise ValueError('incomplete package')
    expected=manifest(files.pop('SHA256SUMS'))
    if expected.keys()!=files.keys():raise ValueError('manifest coverage mismatch')
    for rel,p in files.items():
        if sha(p)!=expected[rel]:raise ValueError('installed digest mismatch')
def unpack(archive,stage):
    with zipfile.ZipFile(archive) as z:
        seen=set();total=0
        for i in z.infolist():
            if i.orig_filename!=i.filename:raise ValueError('truncated zip filename')
            rel=name(i.filename.rstrip('/'))
            mode=i.external_attr>>16
            if rel.casefold() in seen or len(seen)>=10000 or i.flag_bits&1:raise ValueError('duplicate or unsupported zip entry')
            seen.add(rel.casefold())
            if i.is_dir():
                if stat.S_IFMT(mode) not in (0,stat.S_IFDIR):raise ValueError('non-directory entry')
                (stage/rel).mkdir(parents=True,exist_ok=True);continue
            if stat.S_IFMT(mode) not in (0,stat.S_IFREG):raise ValueError('nonregular package entry')
            total+=i.file_size
            if total>MAX:raise ValueError('package too large')
            dst=stage/rel;dst.parent.mkdir(parents=True,exist_ok=True)
            with z.open(i) as src,dst.open('xb') as out:shutil.copyfileobj(src,out,1024*1024)
            dst.chmod(0o700 if rel.startswith('bin/') or rel.endswith('.sh') else 0o600)
    verify_tree(stage)
def initialize(root):
    if root.is_symlink():raise ValueError('install root is a symlink')
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    marker=root/'.rage-install-v1'
    if not marker.exists():
        if any(root.iterdir()):raise ValueError('refusing nonempty unmanaged directory')
        marker.write_text('rage-local-development-v1\n')
    if marker.is_symlink() or marker.read_text()!='rage-local-development-v1\n':raise ValueError('incorrect install marker')
    versions=root/'versions'
    if versions.is_symlink():raise ValueError('versions directory is a symlink')
    versions.mkdir(exist_ok=True,mode=0o700)
    records=root/'manifests'
    if records.is_symlink():raise ValueError('manifest records directory is a symlink')
    records.mkdir(exist_ok=True,mode=0o700)
    lock=root/'.lock'
    fd=os.open(lock,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    return os.fdopen(fd,'r+')
def current(root):
    p=root/'current'
    if not p.is_symlink():
        if p.exists():raise ValueError('current is not a managed symlink')
        return None
    n=os.readlink(p)
    if not n.startswith('versions/') or not DIGEST.fullmatch(n[9:]):raise ValueError('invalid current link')
    return n[9:]
def record_path(root,digest):
    if not DIGEST.fullmatch(digest):raise ValueError('invalid version')
    return root/'manifests'/digest
def verify_trusted(root,digest):
    d=root/'versions'/digest
    r=record_path(root,digest)
    if d.is_symlink() or not d.is_dir() or r.is_symlink() or not r.is_file():raise ValueError('untrusted version; reinstall from a verified archive')
    expected=r.read_text()
    if not DIGEST.fullmatch(expected) or sha(d/'SHA256SUMS')!=expected:raise ValueError('trusted manifest mismatch')
    verify_tree(d)
def activate(root,digest):
    d=root/'versions'/digest
    if d.is_symlink() or not d.is_dir():raise ValueError('version unavailable')
    verify_trusted(root,digest)
    current(root)  # refuse an unrelated file
    link=root/f'.current-{os.getpid()}'
    try:
        link.symlink_to('versions/'+digest)
        os.replace(link,root/'current')
    finally:
        if link.is_symlink():link.unlink()
def install(root,archive,expected,activate_now=True):
    if not DIGEST.fullmatch(expected) or sha(archive)!=expected:raise ValueError('archive digest mismatch')
    d=root/'versions'/expected
    if d.is_symlink():raise ValueError('version symlink')
    r=record_path(root,expected)
    if r.is_symlink():raise ValueError('manifest record symlink')
    if d.exists() and r.exists():
        verify_trusted(root,expected)
    else:
        stage=Path(tempfile.mkdtemp(prefix='.stage-',dir=root/'versions'))
        try:
            unpack(archive,stage)
            if sha(archive)!=expected:raise ValueError('archive changed during install')
            manifest_hash=sha(stage/'SHA256SUMS')
            if d.exists():
                verify_tree(d)
                if sha(d/'SHA256SUMS')!=manifest_hash:raise ValueError('existing version differs from verified archive')
            else:
                os.rename(stage,d)
            # A missing record is recovered only from a verified original archive.
            if r.exists():
                if r.read_text()!=manifest_hash:raise ValueError('conflicting manifest record')
            else:
                with r.open('x') as f:
                    os.fchmod(f.fileno(),0o600)
                    f.write(manifest_hash)
                    f.flush();os.fsync(f.fileno())
        finally:
            if stage.exists():shutil.rmtree(stage)
    if activate_now:activate(root,expected)
def uninstall(root):
    old=current(root)
    # Validate every managed tree before changing the active pointer.
    versions=[d for d in (root/'versions').iterdir() if DIGEST.fullmatch(d.name) and d.is_dir() and not d.is_symlink()]
    for d in versions:verify_trusted(root,d.name)
    if old is not None and old not in {d.name for d in versions}:raise ValueError("active version is untrusted")
    if old is not None:(root/'current').unlink()
    for d in versions:
        shutil.rmtree(d)
        record_path(root,d.name).unlink()
# Signed release policy: explicit publisher trust, immutable verified statement,
# monotonic floor. Development installs cannot bypass this mode. This is a
# software trust boundary, not protection against an attacker controlling the
# same OS account, the installer itself or the publisher private key.
def bounded(path,max_bytes):
    with path.open('rb') as f:data=f.read(max_bytes+1)
    if not data or len(data)>max_bytes:raise ValueError('invalid signed metadata size')
    return data
def unique_fields(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('duplicate signed JSON field')
        out[k]=v
    return out
def verify_statement(statement,signature,public_key):
    data=bounded(statement,4096);sig=bounded(signature,64);key=bounded(public_key,4096)
    if len(sig)!=64:raise ValueError('invalid Ed25519 signature size')
    with tempfile.TemporaryDirectory(prefix='rage-native-signature-') as td:
        d=Path(td)
        for name_,value in [('message',data),('signature',sig),('key',key)]:
            (d/name_).write_bytes(value)
        # Reject non-Ed25519 keys explicitly, even if another scheme happened to
        # accept a raw 64-byte signature. DER SPKI for Ed25519 is fixed length.
        der=subprocess.run(['/usr/bin/openssl','pkey','-pubin','-in',str(d/'key'),'-outform','DER'],capture_output=True,timeout=5,check=True).stdout
        if len(der)!=44 or not der.startswith(bytes.fromhex('302a300506032b6570032100')):raise ValueError('not an Ed25519 public key')
        result=subprocess.run(['/usr/bin/openssl','pkeyutl','-verify','-pubin','-inkey',str(d/'key'),'-rawin','-in',str(d/'message'),'-sigfile',str(d/'signature')],capture_output=True,timeout=5)
        if result.returncode:raise ValueError('invalid publisher signature')
    obj=json.loads(data.decode('utf-8'),object_pairs_hook=unique_fields)
    if not isinstance(obj,dict) or set(obj)!={'schema','product','platform','sequence','sha256'}:raise ValueError('invalid release statement fields')
    if type(obj['schema']) is not int or obj['schema']!=1 or obj['product']!='rage-translator' or obj['platform']!='linux-x86_64':raise ValueError('wrong product, platform or schema')
    if type(obj['sequence']) is not int or not 1<=obj['sequence']<=2**53-1 or not isinstance(obj['sha256'],str) or not DIGEST.fullmatch(obj['sha256']):raise ValueError('invalid release sequence or digest')
    return dict(sequence=obj['sequence'],sha256=obj['sha256'],key_sha256=hashlib.sha256(der).hexdigest())
def signed_policy(root):
    path=root/'signed-policy.json'
    if path.is_symlink():raise ValueError('signed policy symlink')
    if not path.exists():return None
    obj=json.loads(bounded(path,4096).decode('utf-8'),object_pairs_hook=unique_fields)
    if not isinstance(obj,dict) or set(obj)!={'sequence','sha256','key_sha256'}:raise ValueError('invalid signed policy')
    if type(obj['sequence']) is not int or not 1<=obj['sequence']<=2**53-1 or any(not isinstance(obj[k],str) or not DIGEST.fullmatch(obj[k]) for k in ('sha256','key_sha256')):raise ValueError('invalid signed policy values')
    return obj
def commit_policy(root,policy):
    fd,tmp=tempfile.mkstemp(prefix='.signed-policy-',dir=root)
    try:
        with os.fdopen(fd,'w') as f:
            json.dump(policy,f,sort_keys=True);f.flush();os.fsync(f.fileno())
        os.replace(tmp,root/'signed-policy.json')
        d=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(d)
        finally:os.close(d)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def install_signed(root,archive,statement,signature,key,minimum):
    if type(minimum) is not int or not 1<=minimum<=2**53-1:raise ValueError('invalid externally trusted minimum sequence')
    proposed=verify_statement(statement,signature,key)
    old=signed_policy(root)
    if proposed['sequence']<minimum:raise ValueError('release below trusted minimum')
    if old:
        if proposed['key_sha256']!=old['key_sha256']:raise ValueError('publisher key changed')
        if proposed['sequence']<old['sequence']:raise ValueError('release rollback rejected')
        if proposed['sequence']==old['sequence'] and proposed['sha256']!=old['sha256']:raise ValueError('release sequence equivocation')
    else:
        # A crash on first install can leave only the exact signed candidate
        # staged; revalidate it against the original signed archive.
        if current(root) is not None or any(d.name!=proposed['sha256'] for d in (root/'versions').iterdir()) or any(d.name!=proposed['sha256'] for d in (root/'manifests').iterdir()):
            raise ValueError('signed mode requires an empty install root or exact interrupted candidate')
    current(root)
    with tempfile.TemporaryDirectory(prefix='rage-signed-archive-') as td:
        snapshot=Path(td)/'release.zip'
        size=0;digest=hashlib.sha256()
        with archive.open('rb') as src,snapshot.open('xb') as dst:
            for block in iter(lambda:src.read(1024*1024),b''):
                size+=len(block)
                if size>MAX:raise ValueError('signed archive exceeds size cap')
                digest.update(block);dst.write(block)
        if digest.hexdigest()!=proposed['sha256']:raise ValueError('signed archive digest mismatch')
        # Bind any recovered preexisting staged tree to the signed archive
        # manifest, not merely to a local record.
        with zipfile.ZipFile(snapshot) as z:
            entry=z.getinfo('SHA256SUMS')
            if entry.file_size>2*1024*1024:raise ValueError('signed manifest too large')
            manifest_hash=hashlib.sha256(z.read(entry)).hexdigest()
        d=root/'versions'/proposed['sha256']
        if d.exists() and (d.is_symlink() or sha(d/'SHA256SUMS')!=manifest_hash):raise ValueError('staged manifest differs from signed archive')
        install(root,snapshot,proposed['sha256'],activate_now=False)
        if sha(d/'SHA256SUMS')!=manifest_hash:raise ValueError('installed manifest differs from signed archive')
    # Persist floor before activation; retry of the same signed release
    # recovers if interruption occurs between the two atomic replacements.
    commit_policy(root,proposed)
    activate(root,proposed['sha256'])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path.home()/'.local/share/rage-translator');sub=p.add_subparsers(dest='action',required=True)
    q=sub.add_parser('install');q.add_argument('archive',type=Path);q.add_argument('sha256')
    q=sub.add_parser('activate');q.add_argument('sha256')
    q=sub.add_parser('install-signed');q.add_argument('archive',type=Path);q.add_argument('statement',type=Path);q.add_argument('signature',type=Path);q.add_argument('public_key',type=Path);q.add_argument('--minimum',type=int,required=True)
    sub.add_parser('uninstall');sub.add_parser('status')
    a=p.parse_args();root=a.root.absolute()
    try:
        with initialize(root) as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            policy=signed_policy(root)
            if policy and a.action in ('install','activate'):raise ValueError('development installation/activation disabled in signed mode')
            if a.action=='install-signed':install_signed(root,a.archive,a.statement,a.signature,a.public_key,a.minimum)
            elif a.action=='install':install(root,a.archive,a.sha256)
            elif a.action=='activate':
                if not DIGEST.fullmatch(a.sha256):raise ValueError('invalid version')
                activate(root,a.sha256)
            elif a.action=='uninstall':uninstall(root)
            if a.action=='status' and policy and current(root) not in (None,policy['sha256']):raise ValueError('incomplete signed activation; retry signed installation')
            print('active:',current(root) or 'none')
    except (ValueError,OSError,KeyError,zipfile.BadZipFile,subprocess.SubprocessError) as e:p.exit(1,f'Install rejected: {e}\n')
if __name__=='__main__':main()
