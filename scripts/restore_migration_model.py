#!/usr/bin/env python3
"""Restore the original Whisper model from the byte-exact committed pieces."""
from hashlib import sha256
from pathlib import Path
import os
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "models" / "ggml-tiny.bin"
EXPECTED = "be07e048e1e599ad46341c8d2a135645097a538221678b7acdd1b1919c6e1b21"
SIZE = 77691713

def digest(path):
    with path.open("rb") as stream:
        h = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()

def main():
    if TARGET.exists():
        if TARGET.stat().st_size == SIZE and digest(TARGET) == EXPECTED:
            print("Model already verified.")
        else:
            raise SystemExit("Existing model differs. Move it aside before restoring.")
    else:
        parts = [ROOT / "model-parts" / f"ggml-tiny.bin.part{i:03}" for i in range(26)]
        if any(not p.is_file() for p in parts):
            raise SystemExit("Missing committed model part; clone the complete repository.")
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=TARGET.parent, delete=False) as out:
                tmp = Path(out.name)
                for part in parts:
                    with part.open("rb") as src:
                        shutil.copyfileobj(src, out)
            if tmp.stat().st_size != SIZE or digest(tmp) != EXPECTED:
                raise SystemExit("Model size or SHA-256 mismatch; no model installed.")
            os.replace(tmp, TARGET)
            print("Model restored and verified.")
        finally:
            if tmp is not None and tmp.exists():
                tmp.unlink()
    failures = []
    manifest = ROOT / "SHA256SUMS"
    count = 0
    for line in manifest.read_text(encoding="utf-8").splitlines():
        expected, rel = line.split("  ", 1)
        path = ROOT / rel
        count += 1
        if not path.is_file() or digest(path) != expected:
            failures.append(rel)
    if failures:
        raise SystemExit("Checkpoint manifest mismatch: " + ", ".join(failures))
    print(f"All {count} original SHA-256 entries match.")

if __name__ == "__main__":
    main()
