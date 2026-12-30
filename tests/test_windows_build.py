import importlib.util
from pathlib import Path
import struct, tempfile, unittest
spec=importlib.util.spec_from_file_location("windows_build",Path(__file__).resolve().parents[1]/"release/windows_build.py")
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
def pe(machine=0x8664,characteristics=2,magic=0x20b):
    data=bytearray(512);data[:2]=b"MZ";struct.pack_into("<I",data,60,128)
    data[128:132]=b"PE\0\0";struct.pack_into("<HHIIIHH",data,132,machine,1,0,0,0,240,characteristics)
    struct.pack_into("<H",data,152,magic);return bytes(data)
class WindowsBuildTests(unittest.TestCase):
    def test_pe_architecture(self):
        self.assertTrue(w.valid_pe_header(pe()))
        for data in (b"\x7fELF",pe(0x14c),pe(characteristics=0x2002),pe(magic=0x10b),pe()[:160]):
            self.assertFalse(w.valid_pe_header(data))
    def test_refuse_non_windows_before_build(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(RuntimeError):w.build(Path(temp),host="Linux")
            self.assertFalse((Path(temp)/"windows-release").exists())
    def test_fail_closed_promotion(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);out=root/"out.exe";out.write_bytes(b"old")
            new=root/"new.exe";new.write_bytes(pe())
            with self.assertRaises(RuntimeError):w.promote(new,out,lambda _:False)
            self.assertEqual(out.read_bytes(),b"old")
            w.promote(new,out,lambda _:True);self.assertEqual(out.read_bytes(),pe())
    def test_mutation_during_verification_denied(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);out=root/"out.exe";out.write_bytes(b"old")
            new=root/"new.exe";new.write_bytes(pe())
            def mutate(path):
                path.write_bytes(pe()+b"modified")
                return True
            with self.assertRaises(RuntimeError):w.promote(new,out,mutate)
            self.assertEqual(out.read_bytes(),b"old")
    def test_source_mutation_does_not_change_tested_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);out=root/"out.exe";new=root/"new.exe";new.write_bytes(pe())
            def mutate_source(path):
                self.assertNotEqual(path,new)
                self.assertEqual(path.read_bytes(),pe())
                new.write_bytes(pe()+b"changed source")
                return True
            w.promote(new,out,mutate_source)
            self.assertEqual(out.read_bytes(),pe())
    def test_invalid_binary_not_promoted(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);out=root/"out.exe";new=root/"new.exe";new.write_bytes(b"\x7fELF")
            with self.assertRaises(RuntimeError):w.promote(new,out,lambda _:True)
            self.assertFalse(out.exists())
    def test_strict_startup_banner(self):
        self.assertEqual(w.parse_banner("Rage Translator 0.2-dev  •  http://127.0.0.1:1234/   •   Ctrl+C to quit"),1234)
        for banner in ("Rage Translator 0.1  •  http://127.0.0.1:1234/","Rage Translator 0.2-dev  •  http://0.0.0.0:1234/","Rage Translator 0.2-dev  •  http://127.0.0.1:99999/"):
            with self.assertRaises(RuntimeError):w.parse_banner(banner)
if __name__=="__main__":unittest.main()
