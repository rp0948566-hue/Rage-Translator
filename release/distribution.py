"""Verify a source-only ZIP without extracting or executing anything.

Integrity manifest is not authentication; use a trusted external artifact digest
or signature for provenance. Production application packages are out of scope.
"""
import argparse
import hashlib
import json
import re
import stat
import sys
import zipfile

PREFIX="Rage-Translator/"
MANIFEST=PREFIX+"SHA256SUMS"
LINE=re.compile(r"([a-f0-9]{64})  ([^\r\n]+)")

def safe_name(name):
    if not name.startswith(PREFIX):raise ValueError("Wrong archive root")
    rel=name[len(PREFIX):]
    if not rel or any(x in ("",".","..") for x in rel.split("/")) or any(x in rel for x in ("\\",":","\x00")) or any(ord(c)<32 for c in rel):
        raise ValueError("Unsafe archive path")
    if rel in ("bin/rage-translator","bin/rage-translator.new","bin/rage-translator.exe","bin/rage-translator.exe.new") or any(x in ("__pycache__","target",".git","windows-release") for x in rel.split("/")):
        raise ValueError("Stale executable or build output in source checkpoint")
    return rel

def verify(source,max_bytes=512*1024*1024):
    with zipfile.ZipFile(source) as z:
        entries={}
        folded=set()
        total=0
        for i in z.infolist():
            # Source bundles intentionally contain only file entries, no explicit directories.
            rel=safe_name(i.filename)
            if i.orig_filename!=i.filename:raise ValueError("Truncated entry name")
            key=rel.casefold()
            if key in folded:raise ValueError("Duplicate archive path")
            folded.add(key)
            mode=i.external_attr>>16
            if i.is_dir() or (stat.S_IFMT(mode) not in (0,stat.S_IFREG)) or i.flag_bits&1:
                raise ValueError("Nonregular or encrypted entry")
            total+=i.file_size
            if total>max_bytes or len(entries)>=10000:raise ValueError("Archive exceeds verification limits")
            entries[rel]=i
        if "SHA256SUMS" not in entries or entries["SHA256SUMS"].file_size>2*1024*1024:
            raise ValueError("Missing or oversized manifest")
        expected={}
        for line in z.read(MANIFEST).decode("utf-8").splitlines():
            m=LINE.fullmatch(line)
            if not m:raise ValueError("Malformed manifest")
            digest,rel=m.groups()
            safe_name(PREFIX+rel)
            if rel in expected:raise ValueError("Duplicate manifest entry")
            expected[rel]=digest
        if not expected or set(expected)!=set(entries)-{"SHA256SUMS"}:
            raise ValueError("Manifest coverage mismatch")
        # Reject parent-file collision before any subsequent caller extracts.
        for rel in entries:
            parts=rel.split("/")
            if any("/".join(parts[:i]) in entries for i in range(1,len(parts))):
                raise ValueError("Path parent is a regular file")
        for rel,digest in expected.items():
            h=hashlib.sha256()
            with z.open(entries[rel]) as f:
                for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
            if h.hexdigest()!=digest:raise ValueError("Digest mismatch")
        return {"files":len(expected),"uncompressed_bytes":total,"manifest_verified":True,"authenticated":False,"source_only":True}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive");a=p.parse_args()
    try:print(json.dumps(verify(a.archive),indent=2))
    except (ValueError,OSError,zipfile.BadZipFile,UnicodeError,RuntimeError) as e:
        print("Distribution rejected: "+str(e),file=sys.stderr);raise SystemExit(1)
