import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location("transport",Path(__file__).resolve().parents[1]/"tests/transport_qualification.py")
t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
class GateTests(unittest.TestCase):
    def test_denial_not_timeout_or_success(self):
        for status in (400,403,413,422,"closed"):
            self.assertTrue(t.denied(status))
        for status in (200,201,302,500,503,"timeout","invalid"):
            self.assertFalse(t.denied(status))
    def test_parse_response(self):
        self.assertEqual(t.status_of(b"HTTP/1.1 403 Forbidden\r\n\r\n"),403)
        self.assertEqual(t.status_of(b""),"closed")
        self.assertEqual(t.status_of(b"random HTTP/1.1 200 OK"),"invalid")
    def test_only_loopback_host(self):
        self.assertEqual(t.port_from_banner("Rage Translator 0.2-dev  •  http://127.0.0.1:1234/"),1234)
        for bad in ("http://127.0.0.2:1234/","http://example.com:1234/","http://127.0.0.1:65536/",""):
            with self.assertRaises(ValueError):t.port_from_banner(bad)
    def test_fixture_count_and_unique_ids(self):
        cases=t.malformed_cases("127.0.0.1:1234","a"*48)
        self.assertGreaterEqual(len(cases),12)
        self.assertEqual(len(cases),len(set(id for id,_ in cases)))
        self.assertTrue(all(isinstance(raw,bytes) for _,raw in cases))
if __name__=="__main__":unittest.main()
