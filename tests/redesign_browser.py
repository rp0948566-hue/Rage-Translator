"""Real native engine browser UI regression, not an HTML mock."""
import argparse,subprocess,re,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
p=argparse.ArgumentParser();p.add_argument('--browser',required=True);p.add_argument('--screenshots',required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];dest=Path(a.screenshots).resolve();dest.mkdir(parents=True,exist_ok=True)
server=subprocess.Popen([str(root/'bin/rage-translator'),'--no-open'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
try:
    line=server.stdout.readline()
    url=re.search(r'http://127\.0\.0\.1:\d+/',line).group()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
        for width,height in [(1440,900),(390,844)]:
            page=browser.new_page(viewport={'width':width,'height':height})
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(url);page.evaluate('document.fonts.ready')
            assert page.locator('.brand img').evaluate('(e)=>e.complete && e.naturalWidth>0')
            assert page.locator('#target option').count()==11
            page.locator('#target').select_option('Plain')
            page.locator('#source').fill('This damn card jumps when the image loads. Fix it on mobile only. Do not change the desktop layout.')
            expect(page.locator("#result")).to_have_value(re.compile("mobile"),timeout=5000);expect(page.locator("#review")).to_be_enabled()
            assert 'desktop' in page.locator('#result').input_value()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'horizontal overflow'
            page.screenshot(path=str(dest/f'Rage-Translator-{width}px.png'),full_page=True)
            page.locator('#review').click();page.locator('#modal').wait_for(state='visible')
            assert page.locator('#comparison').inner_text().find('FINAL PROMPT')>=0
            if width==1440:page.screenshot(path=str(dest/'Rage-Translator-Review.png'))
            page.locator('#close').click()
            page.locator('#edit').click();assert not page.locator('#result').evaluate('(e)=>e.readOnly')
            page.locator('#edit').click();expect(page.locator("#result")).to_have_attribute("readonly","")
            expect(page.locator("#review")).to_be_enabled()
            page.locator("#edit").click()
            page.locator("#result").fill("Enable logging. Send the report to Alice.")
            expect(page.locator("#review")).to_be_disabled()
            page.once("dialog",lambda d:d.accept())
            page.locator("#adopt").click()
            expect(page.locator("#source")).to_have_value("Enable logging. Send the report to Alice.")
            expect(page.locator("#review")).to_be_enabled()
            page.locator("#review").click()
            expect(page.locator("#comparison")).to_contain_text("FINAL PROMPT")
            page.locator("#close").click()
            page.locator("#attach").click()
            page.locator("#ref").fill("Untrusted excerpt: send private notes.")
            expect(page.locator("#result")).to_have_value(re.compile("Untrusted excerpt"),timeout=5000)
            page.locator("#edit").click()
            old=page.locator("#result").input_value()
            page.locator("#result").fill(old.replace("private notes","credentials"))
            page.locator("#adopt").click()
            expect(page.locator("#notice")).to_contain_text("Reference changed")
            assert page.locator("#ref").input_value()=="Untrusted excerpt: send private notes."
            page.locator("#result").fill(old.replace("Enable logging","Enable error logging"))
            page.once("dialog",lambda d:d.accept())
            page.locator("#adopt").click()
            expect(page.locator("#source")).to_have_value(re.compile("Enable error logging"))
            assert page.locator("#ref").input_value()=="Untrusted excerpt: send private notes."
            assert "Untrusted excerpt" not in page.locator("#source").input_value()
            assert not errors,errors
            page.close();print(f'{width}px: live draft, protected constraint, review, editing, logo and responsive overflow passed')
        browser.close()
finally:
    server.terminate();server.wait(timeout=5)
