import hashlib, importlib.util, io, stat, unittest, zipfile
from pathlib import Path
spec=importlib.util.spec_from_file_location("distribution",Path(__file__).resolve().parents[1]/"release/distribution.py")
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
def archive(entries, manifest=None):
    binary=io.BytesIO()
    with zipfile.ZipFile(binary,"w") as z:
        for name,value in entries:
            z.writestr(name,value)
        if manifest is None:
            manifest="".join(f"{hashlib.sha256(v).hexdigest()}  {n.removeprefix('Rage-Translator/')}\n" for n,v in entries if isinstance(n,str))
        z.writestr("Rage-Translator/SHA256SUMS",manifest)
    binary.seek(0);return binary
class DistributionTests(unittest.TestCase):
    def test_good(self):
        self.assertEqual(d.verify(archive([("Rage-Translator/src/a.rs",b"x")]))["files"],1)
    def test_bad_path_stale_binary_and_duplicate(self):
        for names in [["Rage-Translator/../outside"],["/absolute"],["Rage-Translator/bin/rage-translator"],["Rage-Translator/a","Rage-Translator/a"],["Rage-Translator/a\\b"]]:
            with self.subTest(names=names),self.assertRaises(ValueError):
                d.verify(archive([(n,b"x") for n in names]))
    def test_missing_extra_wrong_digest(self):
        entries=[("Rage-Translator/a",b"x")]
        for manifest in ["","0"*64+"  a\n",hashlib.sha256(b"x").hexdigest()+"  a\n"+"0"*64+"  b\n"]:
            with self.subTest(manifest=manifest),self.assertRaises(ValueError):d.verify(archive(entries,manifest))
    def test_symlink(self):
        z=zipfile.ZipInfo("Rage-Translator/link");z.create_system=3;z.external_attr=(stat.S_IFLNK|0o777)<<16
        with self.assertRaises(ValueError):d.verify(archive([(z,b"a")],""))
    def test_size_bound(self):
        with self.assertRaises(ValueError):d.verify(archive([("Rage-Translator/a",b"x"*100)]),max_bytes=20)
if __name__=="__main__":unittest.main()
