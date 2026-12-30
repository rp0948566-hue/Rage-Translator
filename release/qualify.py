"""Offline, bounded release qualification. Never packages or promotes an executable.

The report is local diagnostic evidence, not a signature or third-party attestation.
Production gates without an implemented verifier are explicitly blocked.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

INDEPENDENT = (
    ("signed_pack_checks", ("python3","tests/test_pack.py"), 30),
    ("toolchain_doctor_checks", ("python3","tests/test_preflight.py"), 30),
    ("audio_worklet_checks", ("node","tests/audio_worklet.js"), 30),
    ("trainer_evaluator_checks", ("python3","trainer/evaluate.py","--self-test"), 30),
    ("qualification_checks", ("python3","tests/test_qualify.py"), 30),
    ("holdout_gate_checks", ("python3","tests/test_holdout_gate.py"), 30),
    ("distribution_checks", ("python3","tests/test_distribution.py"), 30),
    ("windows_build_checks", ("python3","tests/test_windows_build.py"), 30),
    ("transport_harness_checks", ("python3","tests/test_transport_gate.py"), 30),
    ("signed_update_checks", ("python3","tests/test_updates.py"), 45),
    ("profile_registry_checks", ("python3","tests/test_profiles.py"), 30),
    ("performance_harness_checks", ("python3","tests/test_performance_gate.py"), 30),
    ("blood_reference_checks", ("python3","tests/blood_qualification.py"), 300),
)
EXTERNAL = {
    "semantic_quality": "73 local synthetic prompt regression assertions across two suites; independently blinded end-to-end semantic and adversarial evaluations still unavailable.",
    "streaming_voice": "Persistent model-loaded local worker, neural voice-activity abstention, rolling previews, capture-preserving contention retry and paired noise benchmark implemented; continuous incremental decoder, physical-acoustic and competing-speaker qualification still unavailable.",
    "target_gpu_latency": "Resident GPU inference, resource pressure and sustained target-laptop latency unverified.",
    "cross_platform_adapters": "Native Linux, Windows, macOS and editor adapter qualification incomplete.",
    "security_audit": "Signed Linux archive verification, publisher binding and monotonic rollback controls implemented; independent audit, production publisher key provisioning and platform hardening incomplete.",
    "training": "Rust advisory classifier now has reproducible training and frozen synthetic challenge checks; independent licensed real-world evaluation and generative model qualification remain unavailable.",
    "packaging": "Linux development and locally signed installer regressions pass; production publisher signing and native Windows/macOS installation remain unqualified.",
}
REQUIRED_IDS = tuple(i[0] for i in INDEPENDENT)+("toolchain_ready","native_build","coach_holdout","blood_runtime",*EXTERNAL)

def release_ready(records):
    ids=[r.get("id") for r in records]
    return len(ids)==len(set(ids)) and set(ids)==set(REQUIRED_IDS) and all(r.get("status")=="pass" for r in records)

def run_check(id, argv, cwd, timeout):
    start=time.monotonic()
    status="blocked"; code=None
    try:
        # Output is never retained in this report: no prompt text, tokens or logs.
        proc=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,start_new_session=True)
        try:
            code=proc.wait(timeout=timeout)
            status="pass" if code==0 else "fail"
        except subprocess.TimeoutExpired:
            status="timeout"
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            proc.wait()
        finally:
            # Also clean up helper processes if a test exits while a server lives.
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
    except OSError:
        pass
    return {"id":id,"status":status,"exit_code":code,"duration_ms":round((time.monotonic()-start)*1000)}

def ignore(directory,names):
    return {n for n in names if n in {"ggml-base.bin","ggml-small-q5_1.bin","qwen.gguf","qwen.gguf.part","__pycache__",".git",".claude","target","docs","rage-translator","rage-translator.new","rage-translator.exe","rage-translator.exe.new","SHA256SUMS","windows-release"} or n.startswith(".build-verify.")}

def source_files(root):
    for dirpath,dirs,files in os.walk(root,followlinks=False):
        skipped=ignore(dirpath,dirs+files)
        dirs[:]=sorted(d for d in dirs if d not in skipped)
        for name in sorted(dirs+[f for f in files if f not in skipped]):
            p=Path(dirpath)/name
            s=p.lstat()
            if not (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)):
                raise ValueError("Non-regular source entry: "+str(p.relative_to(root)))
            if stat.S_ISREG(s.st_mode):yield p

def file_digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def tree_digest(root):
    h=hashlib.sha256()
    for p in source_files(root):
        h.update(json.dumps([p.relative_to(root).as_posix(),stat.S_IMODE(p.stat().st_mode),file_digest(p)],ensure_ascii=True,separators=(",",":")).encode()+b"\n")
    return h.hexdigest()

def atomic_json(path,value):
    path=Path(path)
    fd,tmp=tempfile.mkstemp(prefix=".qualification-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(value,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def qualify(root,runner=run_check):
    root=Path(root).resolve()
    checks=[]
    before=tree_digest(root)
    binary=None
    with tempfile.TemporaryDirectory(prefix="rt-qualify-") as temp:
        stage=Path(temp)/"source"
        shutil.copytree(root,stage,ignore=ignore)
        if tree_digest(stage)!=before:raise ValueError("Staged source differs")
        for id,cmd,timeout in INDEPENDENT:
            checks.append(runner(id,cmd,stage,timeout))
        # No old main executable is copied. Native build must produce a fresh one.
        doctor=runner("toolchain_ready",("python3","release/preflight.py"),stage,40)
        checks.append(doctor)
        native=(runner("native_build",("bash","build.sh"),stage,900) if doctor["status"]=="pass" else {"id":"native_build","status":"blocked","reason":"Required toolchain not ready."})
        path=stage/"bin/rage-translator"
        if native["status"]=="pass" and (not path.is_file() or path.is_symlink()):
            native["status"]="fail"
            native["reason"]="No fresh regular executable produced."
        checks.append(native)
        if native["status"]=="pass":
            binary=file_digest(path)
            checks.append(runner("coach_holdout",("python3","trainer/qualify_local.py"),stage,90))
            record=runner("blood_runtime",("python3","tests/blood_runtime.py"),stage,90)
            record["scope"]="Linux native independent delivery authorization; Windows/global platform qualification separate"
            checks.append(record)
        else:
            checks.append({"id":"coach_holdout","status":"blocked","reason":"Fresh native build required."})
            checks.append({"id":"blood_runtime","status":"blocked","reason":"Fresh native build required."})
    checks.extend(dict(id=id,status="blocked",reason=reason) for id,reason in EXTERNAL.items())
    if tree_digest(root)!=before:raise ValueError("Source changed during qualification; rerun.")
    return {"schema":1,"source_sha256":before,"new_binary_sha256":binary,
            "binary_retained":False,"checks":checks,"release_ready":release_ready(checks),
            "scope":"Local diagnostic, not a signature or production attestation."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--report",type=Path,default=Path("qualification.json"))
    a=p.parse_args()
    # Reports must live outside the hashed source or in its excluded docs directory.
    root=a.root.resolve();out=a.report.resolve()
    if out.is_relative_to(root) and not out.is_relative_to(root/"docs"):
        p.error("Report must be outside source or in source/docs.")
    report=qualify(root)
    atomic_json(out,report)
    print(json.dumps(report,indent=2))
    return 0 if report["release_ready"] else 1

if __name__=="__main__":raise SystemExit(main())
