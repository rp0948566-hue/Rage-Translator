"""Recompute/check SHA-256 for the tracked source snapshot (no build trees)."""
from pathlib import Path
import argparse
import hashlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "SHA256SUMS"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw = subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-files", "-z"], text=False
    )
    names = sorted(p.decode("utf-8") for p in raw.split(b"\0") if p)
    records = []
    for name in names:
        if name == "SHA256SUMS":
            continue
        path = ROOT / name
        if path.is_symlink() or not path.is_file() or "\n" in name or "\r" in name:
            raise ValueError(f"Unsupported tracked path: {name!r}")
        with path.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        records.append(f"{digest}  {name}\n")
    expected = "".join(records).encode("utf-8")
    if args.check:
        if MANIFEST.read_bytes() != expected:
            print("Tracked snapshot integrity mismatch.", file=sys.stderr)
            return 1
        print(f"Verified {len(records)} tracked files.")
    else:
        MANIFEST.write_bytes(expected)
        print(f"Recorded {len(records)} tracked files.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
