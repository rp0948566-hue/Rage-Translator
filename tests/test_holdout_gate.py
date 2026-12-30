import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"trainer"))
from qualify_local import gate

class HoldoutGateTests(unittest.TestCase):
    def test_only_full_candidate_pass(self):
        self.assertTrue(gate("Rage Translator 0.2-dev",8,8))
        self.assertFalse(gate("Rage Translator 0.1",8,8))
        self.assertFalse(gate("Rage Translator 0.2-dev",7,8))
        self.assertFalse(gate("Rage Translator 0.2-dev",0,0))
        self.assertFalse(gate("Rage Translator 0.2-dev fake",8,8))
if __name__=="__main__":unittest.main()
