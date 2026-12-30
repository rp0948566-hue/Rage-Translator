"""Visual test of static UI assets only, not an engine/browser integration test."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];ui=ROOT/'ui'
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  name={'/':'index.html','/sans':'DMSans400.woff','/bold':'DMSans700.woff','/title':'SpaceGrotesk700.woff','/style.css':'style.css','/app.js':'app.js','/pcm.js':'pcm.js'}.get(self.path)
  if not name:self.send_error(404);return
  p=ui/name;data=p.read_bytes()
  mime={'html':'text/html','css':'text/css','js':'text/javascript','woff':'font/woff'}[name.split('.')[-1]]
  if name=='index.html':data=data.replace(b'TOKEN_HERE',b'static-preview').replace(b'AI_HERE',b'no')
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_POST(self):
  # Only the session initialization is mocked; no draft, review or engine claim.
  body=b'"static-preview"';self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
server=ThreadingHTTPServer(('127.0.0.1',0),H);Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  for width,height in [(1280,800),(390,844)]:
   page=browser.new_page(viewport={'width':width,'height':height})
   page.goto(f'http://127.0.0.1:{server.server_port}/');page.evaluate('document.fonts.ready')
   assert page.locator('body').evaluate('(e)=>getComputedStyle(e).backgroundColor')=='rgb(24, 24, 24)'
   assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),f'horizontal overflow at {width}'
   page.screenshot(path=str(ROOT/'docs'/f'theme-static-{width}.png'),full_page=True)
   print(f'{width}px static theme: #181818, no horizontal overflow')
  browser.close()
finally:server.shutdown();server.server_close()
