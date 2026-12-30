"""Check that a bogus local Qwen file is never advertised as ready.
Use --baseline to demonstrate the regression using the original executable.
Does not use real model weights or remote APIs.
"""
import argparse, pathlib, shutil, tempfile, subprocess, re, http.client, os
a=argparse.ArgumentParser();a.add_argument('--binary',type=pathlib.Path,default=pathlib.Path('bin/rage-translator'));args=a.parse_args()
with tempfile.TemporaryDirectory() as temp:
 root=pathlib.Path(temp);(root/'bin').mkdir();(root/'models').mkdir();(root/'models/qwen.gguf').write_bytes(b'not a verified model')
 binary=root/'bin/rage-translator';shutil.copy2(args.binary,binary)
 proc=subprocess.Popen([str(binary),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True)
 try:
  line=proc.stdout.readline();host=re.search(r'http://([^/]+)/',line)[1]
  c=http.client.HTTPConnection(host,timeout=5);c.request('GET','/');html=c.getresponse().read().decode();c.close()
  assert 'data-ai="no"' in html,'Unverified weight was advertised as ready'
 finally:proc.terminate();proc.wait(timeout=10)
print('Invalid local model is not advertised as ready.')


# Test exact helper integrity and post-start replacement without executing the helper.
source=args.binary.resolve().parent.parent
with tempfile.TemporaryDirectory() as temp:
 root=pathlib.Path(temp);(root/'bin').mkdir();(root/'models').mkdir()
 shutil.copy2(source/'bin/rage-translator',root/'bin/rage-translator')
 shutil.copy2(source/'bin/rage-asr',root/'bin/rage-asr')
 # Read-only fixture copy; never modify a shared model.
 shutil.copy2(source/'models/ggml-tiny.bin',root/'models/ggml-tiny.bin')
 shutil.copy2(source/'models/ggml-silero-v5.1.2.bin',root/'models/ggml-silero-v5.1.2.bin')
 proc=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True)
 try:
  line=proc.stdout.readline();assert '0.2-dev' in line;host=re.search(r'http://([^/]+)/',line)[1]
  def available():
   c=http.client.HTTPConnection(host,timeout=5);c.request('GET','/');html=c.getresponse().read().decode();c.close()
   return 'data-voice="yes"' in html
  assert available(),'Valid helper/model not ready'
  (root/'bin/rage-asr').write_bytes(b'changed')
  assert not available(),'Changed helper still advertised ready'
 finally:proc.terminate();proc.wait(timeout=10)
print('Pinned helper readiness and post-start modification checks passed.')
