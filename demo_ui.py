import json
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 for w in [1366,375]:
    p=b.new_page(viewport=dict(width=w,height=890))
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(__import__('os').getenv('FS_URL','http://127.0.0.1:8764/'))
    assert p.locator('#demos').is_visible()
    assert p.locator('#scenarios article').count()==6
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.screenshot(path='demo'+str(w)+'.png',full_page=True)
    for i in range(6):
        card=p.locator('.scenario').nth(i)
        assert 'FS'+str(101+i) in card.inner_text()
        assert ['0.000','0.000','0.002','0.005','0.010','0.010'][i] in card.locator('p b').first.inner_text()
        card.locator('button').click()
        assert p.locator('#box').is_visible()
        p.locator('#closeBox').click()
    d=json.load(open('demo-results.json'))
    if d:
        assert p.locator('.scenario a').count()==12
        p.get_by_text('My policies',exact=True).first.click()
        p.locator('#key').fill(d['106']['key'])
        p.locator('#lookup button').click()
        p.locator('#policies article').filter(has_text='FS106').first.wait_for()
        p.get_by_text('Claims',exact=True).first.click()
        p.locator('#policies article').filter(has_text='CANCELED').first.wait_for()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    print(w,'passed',len(d))
 b.close()
