import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("qualify", Path(__file__).resolve().parents[1] / "release/qualify.py")
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)

class QualificationTests(unittest.TestCase):
    def test_pass(self):
        with tempfile.TemporaryDirectory() as d:
            record = q.run_check("ok", [sys.executable, "-c", "print('secret')"], Path(d), 2)
            self.assertEqual(record["status"], "pass")
            self.assertNotIn("secret", json.dumps(record))

    def test_failure_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(q.run_check("bad", [sys.executable, "-c", "raise SystemExit(7)"], Path(d), 2)["exit_code"], 7)
            self.assertEqual(q.run_check("missing", ["/no-such-executable"], Path(d), 2)["status"], "blocked")

    def test_timeout_kills_group(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            code = "import subprocess,time,sys;subprocess.Popen([sys.executable,'-c',\"import time,pathlib;time.sleep(.6);pathlib.Path('orphan').touch()\"]);time.sleep(10)"
            self.assertEqual(q.run_check("timeout",[sys.executable,"-c",code],root,.1)["status"],"timeout")
            import time
            time.sleep(.8)
            self.assertFalse((root/"orphan").exists())

    def test_report_never_certifies_partial_or_duplicate(self):
        self.assertFalse(q.release_ready([]))
        required = [dict(id=x,status="pass") for x in q.REQUIRED_IDS]
        self.assertTrue(q.release_ready(required))
        self.assertFalse(q.release_ready(required[:-1]))
        self.assertFalse(q.release_ready(required+[required[0]]))
        self.assertFalse(q.release_ready([*required[:-1],dict(id=required[-1]["id"],status="blocked")]))
        self.assertFalse(q.release_ready([*required[:-1],dict(id="invented",status="pass")]))

    def test_atomic_report_and_digest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"report.json"
            q.atomic_json(p,{"pass":False})
            self.assertEqual(json.loads(p.read_text()),{"pass":False})
            source=root/"source";source.mkdir();(source/"a").write_bytes(b"x")
            a=q.tree_digest(source)
            (source/"a").write_bytes(b"y")
            self.assertNotEqual(a,q.tree_digest(source))
            (source/"link").symlink_to(source/"a")
            with self.assertRaises(ValueError):q.tree_digest(source)

    def test_wrong_binary_cannot_be_qualified(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"bin").mkdir();(root/"bin/rage-translator").write_bytes(b"old")
            result=q.qualify(root, runner=lambda id,*a:dict(id=id,status="fail" if id=="native_build" else "pass"))
            self.assertEqual(next(r for r in result["checks"] if r["id"]=="native_build")["status"],"fail")
            self.assertIsNone(result["new_binary_sha256"])
            self.assertFalse(result["release_ready"])

if __name__=="__main__":unittest.main()
