from playwright.sync_api import sync_playwright
import json
from pathlib import Path
wallet=json.load(open('live.json'))['cover']['sender']
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page(viewport=dict(width=375,height=860))
 p.set_default_timeout(25000)
 p.on('pageerror',lambda e:print('error',e))
 p.add_init_script("""
 window.events=[]
 const acct='ADDRESS'
 const provider={request:async ({method,params})=>{
 window.events.push(method)
 if(method==='eth_accounts'||method==='eth_requestAccounts')return [acct]
 if(method==='eth_chainId')return '0x'+(61999).toString(16)
 if(method==='eth_sendTransaction'||method.startsWith('eth_sign')){window.sign=params;throw Object.assign(Error('Canceled'),{code:4001})}
 throw Error('Unimplemented '+method)
 }}
 addEventListener('eip6963:requestProvider',()=>{
 for(const name of ['Mock A','Mock B','Mock B'])dispatchEvent(new CustomEvent('eip6963:announceProvider',{detail:{info:{name,rdns:name},provider:{...provider}}}))
 })
 """.replace('ADDRESS',wallet))
 p.goto(__import__('os').getenv('FS_URL','http://127.0.0.1:8764/'))
 p.locator('#scenarios button:enabled').first.click()
 assert p.locator('#body button').count()==2
 p.get_by_text('Mock B',exact=True).click()
 p.locator('#recipient').fill(wallet)
 p.locator('#confirm').click()
 assert 'different' in p.locator('#warning').inner_text()
 p.locator('#recipient').fill(json.load(open('live.json'))['recipient'])
 p.locator('#confirm').click()
 p.wait_for_function("document.querySelector('#status').textContent.match(/canceled|Could not|unavailable/i)",timeout=45000)
 assert p.evaluate('events.includes("eth_sendTransaction")')
 print(p.locator('#status').inner_text(),p.evaluate('events'),str(p.evaluate('window.sign?.[0]?.value'))[:60])
 p.reload()
 p.wait_for_function("document.querySelector('#wallet').textContent.startsWith('0x')")
 p.locator('#wallet').click()
 p.locator('#off').click()
 assert p.locator('#wallet').inner_text()=='Connect Wallet'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.screenshot(path='mobile.png')
 print('wallet checks OK')
 b.close()
