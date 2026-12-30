import importlib.util, unittest, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('preflight',ROOT/'release/preflight.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Preflight(unittest.TestCase):
 def test_version(self):
  self.assertEqual(m.version_tuple('rustc 1.85.0 (abc)'),(1,85,0))
  self.assertEqual(m.version_tuple('v20.15.1'),(20,15,1))
  self.assertIsNone(m.version_tuple('tool unavailable'))
 def test_missing_fails(self):
  values={tool:None for tool in m.REQUIRED}
  report=m.assess(values);self.assertFalse(report['ready']);self.assertEqual(len(report['missing']),len(m.REQUIRED))
 def test_old_rust_fails(self):
  vals={tool:'present 9.0.0' for tool in m.REQUIRED};vals['rustc']='rustc 1.64.0'
  r=m.assess(vals);self.assertFalse(r['ready']);self.assertIn('rustc',r['incompatible'])
 def test_supported(self):
  vals={'rustc':'rustc 1.85.0','cargo':'cargo 1.85.0','node':'v20.0.0','python3':'Python 3.12.1','openssl':'OpenSSL 3.5.0','sha256sum':'sha256sum 9.5.0','gcc':'gcc 14.2.0'}
  r=m.assess(vals);self.assertTrue(r['ready']);self.assertEqual(r['missing'],[])
 def test_no_guessing_version(self):
  vals={tool:'present 9.0.0' for tool in m.REQUIRED};vals['rustc']='installed'
  self.assertIn('rustc',m.assess(vals)['incompatible'])
if __name__=='__main__':unittest.main()
