"""Browser microphone capture test using a generated non-private fixture.
Chrome virtual microphone, not physical microphone/target-hardware evidence."""
import argparse,subprocess,tempfile,re,os,time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
p=argparse.ArgumentParser();p.add_argument('--browser',required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'voice.wav'
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','flite=text=Keep the database unchanged and verify the result. Allow only two retries when the request times out.:voice=slt','-ar','48000','-ac','1',str(path)],check=True)
    proc=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,text=True,env=dict(os.environ,RAGE_ASR_MODEL='tiny'))
    try:
        url=re.search(r'http://127\.0\.0\.1:\d+/',proc.stdout.readline()).group()
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream',f'--use-file-for-fake-audio-capture={path}'])
            page=b.new_page(permissions=['microphone']);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(url);page.locator('#source').fill('Original context.');expect(page.locator('#review')).to_be_enabled()
            page.locator('#lang').select_option('en');page.locator('#record').click()
            expect(page.locator('#record')).to_contain_text('Stop',timeout=10000)
            expect(page.locator('#source')).to_have_value('Original context.')
            expect(page.locator('#review')).to_be_disabled()
            page.wait_for_timeout(6200)
            expect(page.locator('#source')).to_have_value('Original context.')
            page.locator('#record').click()
            expect(page.locator('#source')).to_have_value(re.compile('Original context.\n.+',re.DOTALL),timeout=40000)
            expect(page.locator('#review')).to_be_enabled()
            assert not errors,errors
            page.locator('#record').click();expect(page.locator('#record')).to_contain_text('Stop',timeout=10000)
            original=page.locator('#source').input_value();page.locator('#discard').click()
            expect(page.locator('#source')).to_have_value(original);expect(page.locator('#record')).to_contain_text('Record')
            b.close();print('Browser virtual mic: captured audio, provisional source locked, sealed final transcript, explicit discard preserved source.')
    finally:proc.terminate();proc.wait(timeout=10)
