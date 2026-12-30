import re,sys,unittest
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"release"))
from pack import PROFILES
class Options(HTMLParser):
    def __init__(self):super().__init__();self.active=False;self.option=False;self.values=[]
    def handle_starttag(self,tag,attrs):
        if tag=="select" and dict(attrs).get("id")=="target":self.active=True
        if tag=="option" and self.active:self.option=True
    def handle_endtag(self,tag):
        if tag=="option":self.option=False
        if tag=="select":self.active=False
    def handle_data(self,data):
        if self.option:self.values.append(data)
class Profiles(unittest.TestCase):
    def test_registry_parity(self):
        raw=(ROOT/"src/formats.rs").read_text()
        ids=re.findall(r'Profile\s*\{\s*id:\s*"([^"]+)"',raw)
        ui=Options();ui.feed((ROOT/"ui/index.html").read_text())
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(ids),set(ui.values));self.assertEqual(set(ids),PROFILES)
        self.assertGreaterEqual(len(ids),11)
    def test_known_platforms(self):
        self.assertTrue({"Plain","General","ChatGPT","Claude","Gemini","Cursor","Claude Code","Codex","GitHub Copilot","Windsurf","Perplexity"}<=PROFILES)
if __name__=="__main__":unittest.main()
