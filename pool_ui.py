from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page(viewport={'width':1440,'height':940})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.add_init_script("""window.ethereum={isMetaMask:true,request:async ({method})=>['0x'+'a'.repeat(40)]}""")
 p.set_default_timeout(16000)
 p.goto(sys.argv[1] if len(sys.argv)>1 else Path('index.html').resolve().as_uri())
 p.wait_for_function("document.querySelector('#pool').textContent.includes('available')")
 print(p.locator('#pool').inner_text(),errors)
 assert p.locator('#cards article').count()==6
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 for d,v in [(0,0),(15,5),(30,10),(60,25),(120,50),(180,75),(240,100)]:
  p.locator('#slider').evaluate('(el,n)=>{el.value=n;el.oninput()}',d)
  assert p.locator('#pct').inner_text()==str(v)+'% payout'
 p.locator('#live').click()
 assert p.locator('#coming').is_visible()
 p.locator('#demo').click()
 p.locator('#cards button').first.click()
 p.get_by_text('MetaMask',exact=True).click()
 p.locator('#confirm').wait_for()
 p.locator('#closeBox').click()
 p.locator('#wallet').click()
 p.locator('#off').click()
 p.locator('nav button').nth(1).click()
 assert p.locator('#connect').is_visible()
 p.locator('nav button').last.click()
 assert p.locator('#rates .row').count()==7
 assert not errors,errors
 print('Desktop OK')
