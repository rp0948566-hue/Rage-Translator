import hashlib,json,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"release"))
import update
def fixture_pe():
    data=bytearray(512);data[:2]=b"MZ";struct.pack_into("<I",data,60,128)
    data[128:132]=b"PE\0\0";struct.pack_into("<HHIIIHH",data,132,0x8664,1,0,0,0,240,2)
    struct.pack_into("<H",data,152,0x20b);return bytes(data)
class Updates(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.r=Path(self.temp.name);self.root=self.r/"install"
        self.private=self.r/"private.pem";self.public=self.r/"public.pem"
        subprocess.run(["openssl","genpkey","-algorithm","ED25519","-out",str(self.private)],check=True,capture_output=True)
        subprocess.run(["openssl","pkey","-in",str(self.private),"-pubout","-out",str(self.public)],check=True,capture_output=True)
        self.exe=self.r/"app.exe";self.exe.write_bytes(fixture_pe())
        self.manifest=self.r/"release.json";self.signature=self.r/"release.sig";self.sign(1)
    def tearDown(self):self.temp.cleanup()
    def sign(self,v,**changes):
        b=self.exe.read_bytes()
        d=dict(schema=1,product="rage-translator",platform="windows-x64",version=v,size=len(b),sha256=hashlib.sha256(b).hexdigest())
        d.update(changes)
        self.manifest.write_text(json.dumps(d,sort_keys=True))
        subprocess.run(["openssl","pkeyutl","-sign","-inkey",str(self.private),"-rawin","-in",str(self.manifest),"-out",str(self.signature)],check=True,capture_output=True)
    def install(self):return update.install(self.root,self.manifest,self.signature,self.exe,self.public)
    def test_install_and_reverify(self):
        self.assertEqual(self.install(),1)
        self.assertEqual(update.verify_current(self.root,self.public).read_bytes(),fixture_pe())
    def test_replay_rejected(self):
        self.install()
        with self.assertRaises(ValueError):self.install()
        self.sign(2);self.install();self.sign(1)
        with self.assertRaises(ValueError):self.install()
        self.assertEqual(json.loads((self.root/"state.json").read_text())["version"],2)
    def test_tampered_binary_no_commit(self):
        self.install();self.sign(2);self.exe.write_bytes(b"tampered")
        with self.assertRaises(ValueError):self.install()
        self.assertEqual(json.loads((self.root/"state.json").read_text())["version"],1)
        self.assertEqual(update.verify_current(self.root,self.public).read_bytes(),fixture_pe())
    def test_tampered_manifest_and_invalid_schema(self):
        self.manifest.write_bytes(self.manifest.read_bytes()+b" ")
        with self.assertRaises(ValueError):self.install()
        self.sign(1,version_override=1)
        with self.assertRaises(ValueError):self.install()
    def test_current_corruption_detected_not_deleted(self):
        self.install();p=update.verify_current(self.root,self.public);p.write_bytes(b"tampered")
        with self.assertRaises(ValueError):update.verify_current(self.root,self.public)
        self.assertEqual(p.read_bytes(),b"tampered")
    def test_lock_fails_closed(self):
        self.root.mkdir();(self.root/".update-lock").mkdir()
        with self.assertRaises(ValueError):self.install()
        self.assertFalse((self.root/"state.json").exists())
    def test_bad_platform_or_not_exe(self):
        self.sign(1,platform="linux-x64")
        with self.assertRaises(ValueError):self.install()
        self.exe.write_bytes(b"ELF");self.sign(1)
        with self.assertRaises(ValueError):self.install()
    def test_same_version_different_key_refused(self):
        self.install()
        subprocess.run(["openssl","genpkey","-algorithm","ED25519","-out",str(self.private)],check=True,capture_output=True)
        subprocess.run(["openssl","pkey","-in",str(self.private),"-pubout","-out",str(self.public)],check=True,capture_output=True);self.sign(2)
        with self.assertRaises(ValueError):self.install()
    def test_failed_pointer_commit_preserves_old_version(self):
        self.install();self.sign(2)
        with patch.object(update,"atomic_state",side_effect=OSError("simulated write failure")):
            with self.assertRaises(OSError):self.install()
        self.assertEqual(json.loads((self.root/"state.json").read_text())["version"],1)
        self.assertEqual(update.verify_current(self.root,self.public).read_bytes(),fixture_pe())
    def test_active_manifest_tamper_refused(self):
        self.install();p=update.verify_current(self.root,self.public).parent/"release.json"
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(ValueError):update.verify_current(self.root,self.public)
    def test_launch_is_explicit_and_verified(self):
        self.install();called=[]
        def fake(path):called.append(path);return 123
        self.assertEqual(update.launch_current(self.root,self.public,host="Windows",launcher=fake),123)
        self.assertEqual(len(called),1)
        called[0].write_bytes(b"modified")
        with self.assertRaises(ValueError):update.launch_current(self.root,self.public,host="Windows",launcher=fake)
        self.assertEqual(len(called),1)
    def test_launch_on_wrong_host_refused(self):
        self.install()
        with self.assertRaises(ValueError):update.launch_current(self.root,self.public,host="Linux",launcher=lambda _:self.fail("Unexpected spawn"))
    def test_missing_state_with_existing_artifacts_refused(self):
        self.install();(self.root/"state.json").unlink()
        self.sign(2)
        with self.assertRaises(ValueError):self.install()
if __name__=="__main__":unittest.main()
