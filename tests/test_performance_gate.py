import importlib.util,math,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("performance",Path(__file__).resolve().parents[1]/"tests/performance_qualification.py")
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
class BenchmarkGate(unittest.TestCase):
    def test_nearest_rank(self):
        self.assertEqual(p.percentile([1,2,3,4,5],.95),5)
        self.assertEqual(p.percentile([1,2,3,4],.5),2)
        self.assertEqual(p.percentile([], .95),None)
    def test_invalid_latency(self):
        for x in [-1,float("nan"),float("inf")]:
            with self.assertRaises(ValueError):p.percentile([x],.95)
    def test_gate_accepts_only_complete_good_candidate(self):
        rows=[("ok",1.0)]*100
        self.assertTrue(p.summarize(rows,100,25,150)["passed"])
        for wrong in (rows[:-1],[("wrong",1)]+rows[1:],[("timeout",1)]+rows[1:],[("ok",50)]*100):
            self.assertFalse(p.summarize(wrong,100,25,150)["passed"])
        self.assertFalse(p.summarize([],100,25,150)["passed"])
    def test_p99_tail_and_no_raw_text(self):
        rows=[("ok",1.0)]*98+[("ok",200)]*2
        r=p.summarize(rows,100,25,150)
        self.assertFalse(r["passed"]);self.assertEqual(r["p99_ms"],200)
        self.assertNotIn("samples",r)
    def test_strict_scenarios(self):
        reports=[dict(id=i,passed=True) for i,_,_,_,_ in p.SCENARIOS]+[dict(id="session8",passed=True)]
        self.assertTrue(p.gate(True,reports))
        self.assertFalse(p.gate(False,reports))
        self.assertFalse(p.gate(True,reports[:-1]));self.assertFalse(p.gate(True,reports+[reports[0]]))
if __name__=="__main__":unittest.main()
