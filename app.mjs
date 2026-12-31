import {address as demoQueue} from './FlightShieldDemoQueue.json'
import {address as liveQueue} from './FlightShieldQueue.json'
const scheduled=k=>/^(demo2q|live2q)/.test(k.slice(43))
import {createClient,isSuccessful} from 'genlayer-js'
import {studionet} from 'genlayer-js/chains'
import {switchToStudio,assertStudioSigner} from './wallet.mjs'
import {address as demoAddress} from './demo-network.json'
import evidence from './demo-results.json'
import {address} from './network.json'
const rpc=createClient({chain:studionet})
const $=id=>document.getElementById(id),box=$('box'),body=$('body'),store='fs-v1'
let account='',active,page='Demo',cat='Trending',markets=[],busy=false
function show(t,h){$('caption').textContent=t;body.innerHTML=h;if(!box.open)box.showModal()}
const wallets=new Map(),sessionKey=store+'-wallet'
let current,epoch=0,chooser=false,nextAction
const valid=a=>/^0x[a-f0-9]{40}$/i.test(a)
function disconnect(){
 epoch++;chooser=false;nextAction=null
 current?.removeListener?.('accountsChanged',changed)
 current?.removeListener?.('disconnect',disconnect)
 current=null;account='';localStorage.removeItem(sessionKey)
 $('wallet').textContent='Connect Wallet';box.close();draw()
}
function changed(){disconnect()}
function attach(p,id,a){
 const next=nextAction
 disconnect()
 current=p;account=a.toLowerCase()
 localStorage.setItem(sessionKey,JSON.stringify({id,account}))
 p.on?.('accountsChanged',changed);p.on?.('disconnect',disconnect)
 $('wallet').textContent=account.slice(0,6)+'…'+account.slice(-4)
 draw();if(next)next()
}
async function register(p,id,name){
 if(!p?.request||!id||!name||wallets.has(id)||[...wallets.values()].some(w=>w.p===p||w.name.toLowerCase()===name.toLowerCase()))return
 wallets.set(id,{p,name})
 if(chooser)options()
 const e=epoch
 try{
 const saved=JSON.parse(localStorage.getItem(sessionKey))
 if(saved?.id!==id||account||chooser)return
 const [a]=await p.request({method:'eth_accounts'})
 if(e===epoch&&valid(a)&&a.toLowerCase()===saved.account)attach(p,id,a)
 }catch{}
}
function choose(next){
 epoch++;active=undefined;nextAction=next;chooser=true;scan()
 window.dispatchEvent(new Event('eip6963:requestProvider'))
 options()
}
function options(){
 show('Connect Wallet','<p>Connecting is free. Writes require wallet confirmation and test network fees.</p><p id=hint></p>')
 if(!wallets.size)$('hint').textContent='No wallet detected. Enable your browser wallet for this site and reload.'
 for(const [id,{p,name}] of wallets){
 const b=document.createElement('button');b.className='outline full';b.textContent=name;body.append(b)
 b.onclick=async()=>{
 const e=++epoch;b.disabled=true;b.textContent='Waiting for wallet…'
 try{
 const [a]=await p.request({method:'eth_requestAccounts'})
 if(!valid(a))throw Error()
 if(e===epoch&&chooser&&box.open)attach(p,id,a)
 }catch{if(e===epoch&&chooser&&box.open){$('hint').textContent='Connection canceled or unavailable. Try again.';b.disabled=false;b.textContent=name}}
 }
 }
}
$('wallet').onclick=()=>{
 if(!account)return choose()
 show('Connected wallet','<p style="overflow-wrap:anywhere">'+account+'</p><p>StudioNet · Public policies</p><button class="outline full" id=copy>Copy address</button><button class="primary full" id=off>Disconnect</button>')
 $('off').onclick=disconnect
 $('copy').onclick=async()=>{try{await navigator.clipboard.writeText(account);$('copy').textContent='Copied'}catch{$('copy').textContent='Select the address above'}}
}
box.onclose=()=>{if(!box.open){active=undefined;if(chooser){epoch++;chooser=false;nextAction=null}}}
window.addEventListener('eip6963:announceProvider',({detail:d})=>{if(typeof d?.info?.name==='string')register(d.provider,d.info.rdns,d.info.name.trim())})
window.dispatchEvent(new Event('eip6963:requestProvider'))
function scan(){for(const p of window.ethereum?.providers?.length?window.ethereum.providers:wallets.size?[]:[window.ethereum]){
 const n=p?.isRabby?'Rabby Wallet':p?.isOkxWallet?'OKX Wallet':p?.isMetaMask?'MetaMask':'Browser wallet'
 register(p,n,n)
}}
setTimeout(scan,180);window.addEventListener('ethereum#initialized',scan)
const api='https://data.gov.il/api/3/action/',rid='e83f763b-b7d7-479e-b172-ae981ddc6de5',explorer='https://explorer-studio.genlayer.com/transactions/'
const cap=10000000000000000n,now=()=>Math.floor(Date.now()/1000),stamp=s=>Date.parse(s+'+02:00')/1000
const safe=x=>String(x??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const keys=/^0x[a-f0-9]{40}-[a-z0-9]{1,24}$/,hashOk=h=>/^0x[0-9a-f]{64}$/i.test(h)
const txLink=(h,label)=>hashOk(h)?'<a target="_blank" rel="noopener" href="'+explorer+h+'">'+label+' ↗</a>':''
const savedKey='flightshield:'+address
let entries=JSON.parse(localStorage.getItem(savedKey)||'{}'),limit=9,asof=0,seq=0,auto=false
const save=()=>localStorage.setItem(savedKey,JSON.stringify(entries))
function message(t,h){$('status').innerHTML=safe(t)+' '+txLink(h,'Transaction')}
$('closeBox').onclick=()=>box.close()
function navigate(p){page=p;draw()}
for(const b of $('menu').children)b.onclick=()=>navigate(b.textContent)
function draw(){
 $('demos').hidden=page!=='Demo'
 document.querySelector('.rule').classList.toggle('history',page==='History')
 document.querySelector('.hero p').textContent=page==='Demo'?'Try a flight delay or cancellation. See how much a traveler gets and how much comes back to you.':page==='Live flights'?'Sponsor a traveler on a flight to Tel Aviv. GenLayer checks the reported arrival against the airport feed.':page==='History'?'Review real flight records from TLV and the US. Historical outcomes are labeled separately from simulations.':'Track deposits, settlement decisions and refunds on GenLayer StudioNet.'

 for(const b of $('menu').children)b.setAttribute('aria-pressed',b.textContent===page)
 $('samples').hidden=page!=='History';$('market').hidden=page!=='Live flights';$('book').hidden=!['My policies','Claims'].includes(page)
 if(!$('book').hidden)loadPolicies()
 else if(page==='Live flights')list()
}
function can(r){
 const s=r.CHSTOL
 return now()-asof<1200&&/^20\d\d-(11|12|01|02)-\d\dT\d\d:\d\d:00$/.test(s)&&stamp(s)>=now()+3900&&r.CHRMINE==='NOT FINAL'&&(!r.CHPTOL||r.CHPTOL===s)&&/^[A-Z0-9]{2}$/.test(r.CHOPER)&&/^[0-9]{1,4}$/.test(r.CHFLTN)&&/^[A-Z]{3}$/.test(r.CHLOC1)
}
async function data(path){
 const res=await fetch(api+path,{signal:AbortSignal.timeout(15000),cache:'no-store'})
 if(!res.ok)throw Error('Flight feed unavailable')
 const j=await res.json();if(!j.success)throw Error('Feed error');return j.result
}
async function refresh(){
 $('refresh').disabled=true;$('fresh').textContent='Loading airport feed…'
 try{
 const [m,d]=await Promise.all([data('resource_show?id='+rid),data('datastore_search?resource_id='+rid+'&filters=%7B%22CHAORD%22%3A%22A%22%7D&limit=3000')])
 if(d.resource_id!==rid||d.total!==d.records.length||m.id!==rid)throw Error()
 const date=Date.parse(m.last_modified+'Z')/1000
 if(!Number.isFinite(date)||date>now()+120)throw Error()
 asof=date;markets=d.records.filter(r=>r.CHAORD==='A'&&typeof r.CHSTOL==='string').sort((a,b)=>a.CHSTOL.localeCompare(b.CHSTOL))
 $('fresh').textContent='Airport feed · '+m.last_modified.slice(0,16).replace('T',' ')+' UTC'
 }catch{markets=[];asof=0;$('fresh').textContent='Feed unavailable. Try again or view Examples.'}
 finally{$('refresh').disabled=false;list()}
}
function route(f){return safe(f.CHOPER+f.CHFLTN+' · '+f.CHLOC1+' → TLV')}
function when(r){return safe(r.CHSTOL.slice(0,16).replace('T',' '))}
function list(){
 const q=$('search').value.toUpperCase().replaceAll(' ','')
 const found=markets.filter(r=>($('scope').value==='all'||can(r))&&(r.CHOPER+r.CHFLTN+' '+r.CHLOC1+' '+r.CHLOC1D).toUpperCase().includes(q))
 $('cards').replaceChildren();$('more').hidden=found.length<=limit
 if(!found.length)$('cards').textContent=$('refresh').disabled?'Fetching arrivals…':asof&&now()-asof>=1200?'Feed over 20 minutes old. Coverage paused.':'No matching flights. Try All arrivals or refresh.'
 for(const r of found.slice(0,limit)){
 const open=can(r),card=document.createElement('article')
 card.className='card'
 card.innerHTML='<div class="row"><b>'+safe(r.CHOPER+r.CHFLTN)+'</b><span class="tag '+(open?'':'muted')+'">'+(open?'Available':safe(r.CHRMINE))+'</span></div><h2>'+safe(r.CHLOC1)+' → TLV</h2><p>'+safe(r.CHLOC1D)+' · '+when(r)+'</p><button '+(open?'class="primary"':'disabled')+'>'+(open?'Sponsor · 0.01 test GEN':'Coverage unavailable')+'</button>'
 card.querySelector('button').onclick=()=>account?offer(r):choose(()=>offer(r))
 $('cards').append(card)
 }
}
$('search').oninput=$('scope').onchange=()=>{limit=9;list()}
$('refresh').onclick=refresh;$('more').onclick=()=>{limit+=9;list()}
function offer(r){
 if(!can(r))return message('This flight is no longer available.')
 show('Sponsor coverage','<h3>'+route(r)+'</h3><p>Scheduled arrival '+when(r)+' TLV local time.</p><p>You lock 0.01 test GEN for a different wallet. The recipient gets 0–100% based on arrival delay. The remainder returns to you. Public record · network fee applies.</p><label>Recipient wallet<input id="recipient" placeholder="0x…" autocomplete="off"></label><p id="warning"></p>'+(auto?'<label><input id="auto" type="checkbox" checked> Request local automatic settlement</label>':'<p>Automatic checks start after scheduled arrival. Use manual settlement if delayed. After 12 hours, settlement refunds the sponsor.</p>')+'<button class="primary" id="confirm">Review in wallet</button>')
 $('confirm').onclick=()=>{
 const a=$('recipient').value.trim().toLowerCase()
 if(!valid(a)||a===account||/^0x0+$/.test(a)||[demoQueue,liveQueue,demoAddress].some(x=>a===x.toLowerCase())||a===address.toLowerCase())return $('warning').textContent='Enter a different valid recipient address.'
 if(!can(r))return $('warning').textContent='Refresh and choose another flight.'
 const nonce='live2q'+crypto.randomUUID().replaceAll('-','').slice(0,16)
 send('cover',[nonce,a,r.CHOPER,r.CHFLTN,r.CHSTOL,r.CHLOC1,'LIVE'],account+'-'+nonce,$('auto')?.checked)
 }
}
const liveKey='0xe1ba10ddfab99204eb2288c7c0fdafa64269e324-live046'
const tracking=new Set()
async function getPolicy(key){
 const data=await rpc.readContract({address:destination(key),functionName:'policy',args:[key]})
 const p=typeof data==='string'?JSON.parse(data):data
 if(p?.key!==key||!p.flight)throw Error('No matching policy.')
 return p
}
async function requestAuto(key){
 const r=await fetch('/watch',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key})})
 if(!r.ok)throw Error('Keeper not registered. Please settle manually.')
 entries[key].registered=true;save();message('Local keeper requested. Keep this computer running and check its status under My policies.')
}
async function track(key,h){
 if(tracking.has(h))return
 tracking.add(h)
 try{
 const receipt=await rpc.waitForTransactionReceipt({hash:h,waitUntil:'finalized',interval:5000,retries:120})
 if(receipt.lifecycle?.state!=='finalized')throw Error('Pending')
 const entry=entries[key]
 if(entry.pending!==h)return
 if(!isSuccessful(receipt)||receipt.lifecycle.outcome!=='accepted'||receipt.txExecutionResultName!=='FINISHED_WITH_RETURN'){
 delete entry.pending;entry.failed=h;save();message('Transaction did not execute successfully.',h);draw();return
 }
 const p=await getPolicy(key)
 delete entry.pending;entry[entry.method]=h;save()
 message(p.state==='LOCKED'&&entry.method==='settle'?'No final airport result yet. Check again later.':p.state==='LOCKED'&&!entry.auto?'Deposit finalized. Automatic settlement is scheduled. You can close this tab.':'Finalized · '+p.state,h)
 if(entry.auto&&!entry.registered&&p.state==='LOCKED')try{await requestAuto(key)}catch(e){message(e.message,h)}
 draw()
 }catch{message('Receipt or policy not available yet. Refresh policies to retry.',h)}
 finally{tracking.delete(h)}
}
async function send(method,args,key,automate=false){
 if(busy)return message('Finish your current wallet request first.')
 if(entries[key]?.pending)return message('Already submitted.',entries[key].pending)
 busy=true;box.close()
 const owner=account,p=current,session=epoch
 $('status').scrollIntoView({block:'center'})
 try{
 message('Checking StudioNet and estimating network fees…')
 await switchToStudio(p);await assertStudioSigner(p,owner)
 const client=createClient({chain:studionet,account:owner,provider:p})
 const {distribution,feeValue,messageAllocations}=await client.estimateTransactionFees()
 const call={address:destination(key),functionName:method,args,value:method==='cover'?cap:0n,fees:{distribution,feeValue,messageAllocations}}
 await client.simulateWriteContract(call);await assertStudioSigner(p,owner)
 if(epoch!==session||p!==current)throw Error('Wallet changed')
 message('Confirm the transaction in your wallet.')
 const h=await client.writeContract(call)
 entries[key]={...entries[key],pending:h,method,auto:automate||entries[key]?.auto};save()
 message(automate?'Keep this tab open until finality and local keeper registration.':'Submitted. Waiting for finality…',h);navigate('My policies');track(key,h)
 }catch(e){message(e.code===4001?'Request canceled.':'Could not confirm submission. Check your wallet, test GEN and flight status before retrying. '+String(e.shortMessage||e.message).slice(0,145))}
 finally{busy=false}
}
async function job(key){
 if(!auto)return {}
 try{const r=await fetch('/job/'+key,{cache:'no-store'});if(r.ok)return await r.json()}catch{}
 return {}
}
function updateTimer(b){
 const seconds=Math.max(0,Number(b.dataset.due)-now())
 b.disabled=seconds>0||busy
 b.textContent=seconds>0?'Available in '+(seconds>3600?Math.floor(seconds/3600)+'h ':'')+Math.floor(seconds/60)%60+'m '+seconds%60+'s':b.dataset.caption
}
setInterval(()=>document.querySelectorAll('[data-due]').forEach(updateTimer),1000)
async function loadPolicies(){
 const turn=++seq,root=$('policies')
 $('heading').textContent=page
 root.textContent='Reading StudioNet…'
 const mine=Object.keys(entries).filter(k=>keys.test(k)&&(!account||k.startsWith(account+'-')||entries[k].imported))

 const list=await Promise.all(mine.map(async key=>{
 const e=entries[key]||{}
 if(e.pending)track(key,e.pending)
 const card=document.createElement('article')
 try{
 const [p,j]=await Promise.all([getPolicy(key),job(key)])
 const f=p.flight,locked=p.state==='LOCKED',sim=p.mode==='DEMO',due=sim?p.due:stamp(f.CHSTOL)
 if(page==='Claims'&&locked)return
 const demo=key===liveKey,btn=now()>=p.expiry?'Request refund':'Check & settle'
 const verdict=locked?'0.01 test GEN locked':'Recipient '+Number(p.paid)/1e18+' · Sponsor '+Number(p.returned)/1e18+' test GEN'
 card.innerHTML='<div class="row"><b>'+(sim?'FS'+safe(f.CHFLTN)+' · Simulated':route(f))+'</b><span class="tag">'+safe(p.state)+'</span></div><small>'+safe(p.mode)+(demo?' · PUBLIC TEST CASE':'')+' · '+(sim?'Demo contract':when(f)+' TLV')+'</small><h3>'+verdict+'</h3><p>Recipient '+safe(p.recipient)+'</p><small>'+key+'</small><p>'+safe(p.last?.[0]||p.initial[0])+(p.minutes!=null?' · '+p.minutes+' min delay':'')+' · '+(locked?sim?'Settlement opens '+new Date(due*1000).toISOString().slice(11,19)+' UTC':'Refund available from '+new Date(p.expiry*1000).toISOString().slice(0,16)+' UTC':j.verified?'Balance changes verified':'Contract amounts · Check transfers in Explorer')+'</p><p>'+safe(j.state?'Local keeper · '+j.state.replace(' ? ',' · '):locked?(scheduled(key)?'Automatic checks scheduled · manual fallback available':'Legacy policy · manual settlement required'):'')+'</p><div class="links">'+txLink(e.cover||j.cover||(demo?'0x4139e734294d3f9d6f1a3205e197ee607ffb7bf59e4da39761e943bf472fe242':''),'Deposit')+txLink(e.settle||j.settle,'Settlement')+txLink(e.pending,'Pending')+txLink(e.failed,'Failed')+'</div>'
 const progress=document.createElement('div')
 progress.className='steps'
 const stage=e.pending?1:locked?1:2
 ;['Funded',e.pending?'Confirming':locked?'Awaiting settlement':'Checked',p.state==='EXPIRED'?'Refunded':'Settled'].forEach((label,i)=>{
 const item=document.createElement('span');item.textContent=label;item.className=i<=stage?'done':'';progress.append(item)})
 card.querySelector('h3').before(progress)
 const add=(name,fn)=>{const b=document.createElement('button');b.textContent=name;b.onclick=fn;card.querySelector('.links').append(b);return b}
 add('Copy key',async()=>{await navigator.clipboard.writeText(key);message('Policy key copied.')})
 if(locked&&!e.pending){
 if(!scheduled(key)&&auto&&(!j.state||j.state.startsWith('stopped'))&&!demo&&account===p.sponsor&&['LIVE','DEMO'].includes(p.mode))add('Enable auto settlement',async()=>{try{await requestAuto(key);loadPolicies()}catch(e){message(e.message)}})
 const action=add(btn,()=>{const start=()=>send('settle',[key],key);account?start():choose(start)})
 action.className='primary'
 if(j.state==='submitting'||busy)action.disabled=true
 else{action.dataset.due=due;action.dataset.caption=btn;updateTimer(action)}
 }
 }catch{card.innerHTML='<p>'+key+'</p>'+(e.pending?'Pending '+txLink(e.pending,'Check transaction'):e.failed?txLink(e.failed,'Failed transaction'):'Policy unavailable. Check the key or retry.')}
 return card
 }))
 if(turn!==seq)return
 root.replaceChildren(...list.filter(Boolean));if(!root.children.length)root.textContent=page==='Claims'?'No settled claims yet.':'No saved policies. Choose a demo flight or import a key.'
}
$('lookup').onsubmit=async e=>{
 e.preventDefault()
 const k=$('key').value.trim().toLowerCase()
 if(!keys.test(k))return message('Enter the full policy key.')
 try{await getPolicy(k);entries[k]={...entries[k],imported:true};save();$('key').value='';navigate('My policies')}catch{message('Could not find that policy on StudioNet.')}
}
$('reload').onclick=loadPolicies
function destination(key){return scheduled(key)?(key.slice(43).startsWith('demo')?demoQueue:liveQueue):key.slice(43).startsWith('demo')?demoAddress:address}
const scenarios=[['On time',0],['45 min late',0],['90 min late',20],['150 min late',50],['300 min late',100],['Canceled',100]]
$('demoContract').href='https://explorer-studio.genlayer.com/address/'+demoQueue
function startDemo(id,title,pct){
 const amount=(pct/10000).toFixed(3)
 show('Demo · FS'+id,'<h3>'+title+' · '+pct+'% payout</h3><p>Fixed simulation. Your wallet locks 0.01 test GEN. The recipient gets '+amount+' test GEN and you get '+((100-pct)/10000).toFixed(3)+' back. Network fees apply.</p><label>Recipient · another test wallet<input id="recipient" placeholder="0x…" autocomplete="off"></label><p id="warning"></p>'+(auto?'<label><input type="checkbox" id="auto" checked> Enable local automatic settlement</label>':'<p>GitHub Actions checks new policies about every 5 minutes. Runs can be delayed. Manual settlement remains available.</p>')+'<p>Public addresses and simulated outcome. No actual flight or insurance.</p><button class="primary" id="confirm">Review in wallet</button>')
 $('confirm').onclick=()=>{
 const a=$('recipient').value.trim().toLowerCase()
 if(!valid(a)||[account,address.toLowerCase(),demoAddress.toLowerCase(),liveQueue.toLowerCase(),demoQueue.toLowerCase()].includes(a)||/^0x0+$/.test(a))return $('warning').textContent='Use a different valid wallet address.'
 const nonce='demo2q'+crypto.randomUUID().replaceAll('-','').slice(0,16)
 send('cover',[nonce,a,id],account+'-'+nonce,$('auto')?.checked)
 }
}
scenarios.forEach(([title,pct],i)=>{
 const id=String(101+i),proof=evidence[id],card=document.createElement('article')
 card.className='card scenario'
 card.innerHTML='<div class="row"><b>FS'+id+'</b><span class="tag '+(pct?'':'muted')+'">'+pct+'% payout</span></div><h2>'+title+'</h2><p>Recipient <b>'+(pct/10000).toFixed(3)+'</b> · Refund <b>'+((100-pct)/10000).toFixed(3)+'</b> test GEN</p><button class="primary">Try FS'+id+'</button>'+(proof?'<div class="links">'+txLink(proof.cover,'Deposit')+txLink(proof.settle,'Settlement')+'</div>':'')
 card.querySelector('button').onclick=()=>account?startDemo(id,title,pct):choose(()=>startDemo(id,title,pct))
 $('scenarios').append(card)
})
$('keeperHint').textContent='No wallet needed to inspect Deposit and Settlement links. Test tokens only.'
draw();refresh()
for(const [key,e] of Object.entries(entries))if(e.pending)track(key,e.pending)
setInterval(()=>{if(!document.hidden){if(page==='Live flights')list();else if(!$('book').hidden)loadPolicies()}},60000)
setInterval(()=>{if(!document.hidden&&page==='Live flights')refresh()},300000)
