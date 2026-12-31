from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page(viewport={'width':1440,'height':940})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.add_init_script("""window.ethereum={isMetaMask:true,request:async ({method})=>['0x70d5e5054cc5b9493f16764128d51d05c69bc1d1']}""")
 p.set_default_timeout(16000)
 p.goto(sys.argv[1] if len(sys.argv)>1 else Path('index.html').resolve().as_uri())
 p.wait_for_function("document.querySelector('#pool').textContent.includes('Available')")
 print(p.locator('#pool').inner_text(),errors)
 assert p.locator('#cards article').count()==6
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 for d,v in [(0,0),(15,5),(30,10),(60,25),(120,50),(180,75),(240,100)]:
  p.locator('#slider').evaluate('(el,n)=>{el.value=n;el.oninput()}',d)
  assert p.locator('#pct').inner_text()==str(v)+'% payout'
 p.get_by_text('Canceled',exact=True).first.click()
 assert '0.01 GEN' in p.locator('#estimate').inner_text()
 p.screenshot(path='home.png')
 p.locator('#live').click()
 assert p.locator('#coming').is_visible()
 p.locator('#demo').click()
 p.locator('#cards button').first.click()
 p.get_by_text('MetaMask',exact=True).click()
 p.locator('#confirm').wait_for()
 p.locator('#closeBox').click()
 p.locator('nav button').nth(1).click()
 p.locator('#restore').click()
 p.locator('#date').fill('2026-12-31')
 p.locator('#recover button').click()
 p.locator('#entries article').filter(has_text='20 min delay').wait_for()
 print(p.locator('#entries article').first.inner_text().encode('ascii','replace'))
 p.locator('nav button').first.click()
 if p.get_by_text('See My Policies',exact=True).count():p.get_by_text('See My Policies',exact=True).first.click()
 else:p.locator('nav button').nth(1).click()
 p.locator('#entries article').filter(has_text='20 min delay').wait_for()
 assert p.locator('#stats').inner_text().find('0.0005 GEN')>=0
 p.locator('#entries article button').first.click()
 assert '5% ' in p.locator('#body').inner_text()
 p.locator('#closeBox').click()
 p.locator('#filters button').nth(1).click()
 assert p.locator('#entries article').count()==0
 p.locator('#filters button').last.click()
 assert p.locator('#entries article').count()==1
 print('balance:',p.locator('#funds').inner_text())
 p.screenshot(path='desk.png')
 p.locator('#wallet').click()
 p.locator('#off').click()
 p.locator('nav button').nth(1).click()
 assert p.locator('#connect').is_visible()
 p.locator('nav button').last.click()
 assert p.locator('#rates .row').count()==7
 assert not errors,errors
 print('Desktop OK')
