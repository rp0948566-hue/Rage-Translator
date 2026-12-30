"""Build and smoke-test a native Windows x64 Rust development executable.
No downloaded compilers, dependencies, voice or AI helpers are installed by this script.
"""
import argparse
import concurrent.futures
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import queue
import re
import shutil
import struct
import sys
import subprocess
import tempfile
import threading

TARGET="x86_64-pc-windows-msvc"

def valid_pe_header(data):
    if len(data)<64 or data[:2]!=b"MZ":return False
    i=struct.unpack_from("<I",data,60)[0]
    if i<64 or i+24>len(data) or data[i:i+4]!=b"PE\0\0":return False
    machine,sections,_,_,_,optional,flags=struct.unpack_from("<HHIIIHH",data,i+4)
    return (machine==0x8664 and 0<sections<=96 and 0x70<=optional<=1024 and i+24+optional<=len(data)
            and flags&2!=0 and flags&0x2000==0 and struct.unpack_from("<H",data,i+24)[0]==0x20b)

def parse_banner(line):
    m=re.match(r"^Rage Translator 0\.2-dev\s+•\s+http://127\.0\.0\.1:(\d{1,5})/",line)
    if not m or not 0<int(m[1])<=65535:raise RuntimeError("Fresh candidate did not announce a loopback endpoint.")
    return int(m[1])

def promote(source,out,verify):
    # Copy before verification; the exact tested snapshot is what gets promoted.
    # A same-user adversary with write access is outside this local staging boundary.
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rt-exe-",dir=out.parent) as tmp:
        snapshot=Path(tmp)/"Rage-Translator.exe"
        shutil.copyfile(source,snapshot)
        with snapshot.open("rb") as f:
            if not valid_pe_header(f.read(65536)):
                raise RuntimeError("Expected a Windows x64 PE executable.")
        fingerprint=digest(snapshot)
        if not verify(snapshot):
            raise RuntimeError("Windows native checks failed; previous executable retained.")
        if digest(snapshot)!=fingerprint:
            raise RuntimeError("Tested executable changed; previous executable retained.")
        os.replace(snapshot,out)

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def smoke(exe):
    proc=subprocess.Popen([str(exe),"--no-open"],cwd=exe.parent,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          encoding="utf-8",errors="replace")
    lines=queue.Queue(maxsize=1)
    threading.Thread(target=lambda:lines.put(proc.stdout.readline()),daemon=True).start()
    try:
        port=parse_banner(lines.get(timeout=15));origin=f"http://127.0.0.1:{port}"
        def request(path,body=None,key=None,site=origin):
            conn=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
            try:
                headers={} if body is None else {"Origin":site,"X-RT":key or ""}
                conn.request("GET" if body is None else "POST",path,body,headers)
                r=conn.getresponse();return r.status,r.read()
            finally:conn.close()
        status,html=request("/")
        if status!=200 or b'data-ai="no"' not in html or b'data-voice="no"' not in html:return False
        m=re.search(rb'data-key="([0-9a-f]{48})"',html)
        if not m:return False
        key=m[1].decode()
        if request("/draft",b"Plain\0test\0","invalid")[0]!=403:return False
        if request("/draft",b"Plain\0test\0",key,"https://example.com")[0]!=403:return False
        def one(i):
            status,raw=request("/draft",f"Plain\0This damn panel jumps when the image loads. Keep {i} px.\0".encode(),key)
            return status==200 and json.loads(raw)["body"]==f"This panel jumps when the image loads. Keep {i} px."
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            if not all(pool.map(one,range(500))):return False
        status,raw=request("/session/new",b"",key)
        if status!=200:return False
        sid=json.loads(raw)
        if not isinstance(sid,str) or not re.fullmatch("[0-9a-f]{48}",sid):return False
        status,raw=request("/session/draft",(sid+"\0"+"1\0Plain\0This damn panel jumps when the image loads. Keep 12 px.\0").encode(),key)
        if status!=200 or json.loads(raw)["revision"]!=1:return False
        if request("/session/polish",(sid+"\0"+"999").encode(),key)[0]==200:return False
        return True
    except (OSError,queue.Empty,RuntimeError,ValueError,KeyError,http.client.HTTPException):return False
    finally:
        proc.kill();proc.wait(timeout=10)
        proc.stdout.close()

def verify_native(exe):
    if not smoke(exe):return False
    for name in ("transport_qualification.py","performance_qualification.py"):
        harness=Path(__file__).resolve().parents[1]/"tests"/name
        r=subprocess.run([sys.executable,str(harness),"--exe",str(exe)],check=False,timeout=120)
        if r.returncode!=0:return False
    return True

def build(root,host=None):
    if (host or platform.system())!="Windows":raise RuntimeError("Native Windows host required for build and execution verification.")
    if platform.machine().lower() not in ("amd64","x86_64"):raise RuntimeError("This build targets Windows x64 only.")
    cargo=shutil.which("cargo")
    if not cargo or not shutil.which("rustc"):raise RuntimeError("Install the official Rust MSVC toolchain and Visual Studio C++ Build Tools first.")
    root=root.resolve()
    with tempfile.TemporaryDirectory(prefix="rage-win-build-") as temp:
        stage=Path(temp)/"src";stage.mkdir()
        for name in ("src","ui","tests"):
            shutil.copytree(root/name,stage/name,ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(root/"Cargo.toml",stage/"Cargo.toml")
        env=os.environ.copy()
        # Deliberately avoid using repository or global target build outputs.
        env["CARGO_TARGET_DIR"]=str(stage/"target")
        env["CARGO_TERM_COLOR"]="never"
        for args in (["test","--offline","--target",TARGET],["build","--offline","--release","--target",TARGET]):
            subprocess.run([cargo,*args],cwd=stage,env=env,check=True,timeout=900)
        source=stage/"target"/TARGET/"release"/"rage-translator.exe"
        out=root/"windows-release"/"Rage-Translator.exe"
        promote(source,out,verify_native)
    print("Windows developer preview:",out)
    print("SHA-256:",digest(out))
    print("Native Rust tests and authenticated HTTP smoke checks passed. Voice/AI helpers disabled; not a production release.")
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launch",action="store_true")
    args=parser.parse_args()
    try:
        out=build(Path(__file__).resolve().parents[1])
        if args.launch:subprocess.Popen([str(out)],cwd=out.parent)
        return 0
    except (RuntimeError,OSError,subprocess.SubprocessError) as e:
        print("Windows build blocked:",e)
        return 1

if __name__=="__main__":raise SystemExit(main())
