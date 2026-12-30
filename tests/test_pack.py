import importlib.util, tempfile, unittest, subprocess, pathlib, json, hashlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pack',ROOT/'release/pack.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
class Packs(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name)
        self.key=self.root/'private.pem';self.pub=self.root/'public.pem'
        subprocess.run(['openssl','genpkey','-algorithm','ED25519','-out',str(self.key)],check=True,capture_output=True)
        subprocess.run(['openssl','pkey','-in',str(self.key),'-pubout','-out',str(self.pub)],check=True,capture_output=True)
        self.payload=self.root/'pack.json';self.sig=self.root/'pack.sig'
        self.data={'schema':1,'version':2,'profiles':{'General':'Preserve source intent and constraints.'}}
        self.sign()
    def tearDown(self):self.tmp.cleanup()
    def sign(self):
        self.payload.write_text(json.dumps(self.data,sort_keys=True,separators=(',',':')))
        subprocess.run(['openssl','pkeyutl','-sign','-inkey',str(self.key),'-rawin','-in',str(self.payload),'-out',str(self.sig)],check=True,capture_output=True)
    def test_valid(self):self.assertEqual(p.verify(self.payload,self.sig,self.pub,minimum=1),self.data)
    def test_tamper(self):
        self.payload.write_text(self.payload.read_text()+' ')
        self.assertIsNone(p.verify(self.payload,self.sig,self.pub,minimum=1))
    def test_rollback(self):self.assertIsNone(p.verify(self.payload,self.sig,self.pub,minimum=3))
    def test_invalid_schema_even_signed(self):
        self.data['profiles']['Unknown']='test';self.sign();self.assertIsNone(p.verify(self.payload,self.sig,self.pub,minimum=1))
    def test_invalid_version(self):
        self.data['version']=True;self.sign();self.assertIsNone(p.verify(self.payload,self.sig,self.pub,minimum=1))
    def test_wrong_key(self):
        other=self.root/'other.pem';pub=self.root/'other.pub';subprocess.run(['openssl','genpkey','-algorithm','ED25519','-out',str(other)],check=True,capture_output=True);subprocess.run(['openssl','pkey','-in',str(other),'-pubout','-out',str(pub)],check=True,capture_output=True)
        self.assertIsNone(p.verify(self.payload,self.sig,pub,minimum=1))
    def test_oversize(self):
        self.data['profiles']['General']='x'*70000;self.sign();self.assertIsNone(p.verify(self.payload,self.sig,self.pub,minimum=1))
if __name__=='__main__':unittest.main()
