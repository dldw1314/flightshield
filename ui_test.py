from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome",headless=True)
    for w in (1366,375):
        p=b.new_page(viewport=dict(width=w,height=950))
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(Path('index.html').resolve().as_uri())
        p.set_default_timeout(2000)
        p.locator('#menu button').last.click()
        for tab in ['local','chain']:
            if p.locator('#'+tab).is_disabled():continue
            p.locator('#'+tab).click()
            verdicts=[]
            for button in p.locator('nav button').all():
                button.click()
                verdicts.append(p.locator('#verdict').inner_text())
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            print(w,tab,verdicts)
            if tab=='local':assert len(verdicts)==6
            else:
                assert len(verdicts)==3 and verdicts[0].startswith('Paid 0.01 ') and verdicts[1].startswith('Paid 0.002 ') and verdicts[2].startswith('No payout')
                assert p.locator('.links a').count()==3
        assert not errors,errors
        p.locator('nav button').first.click()
        p.screenshot(path='view'+str(w)+'.png',full_page=True)
    b.close()

