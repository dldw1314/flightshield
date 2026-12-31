import deployment from './FlightPool.json'
import {createClient,isSuccessful} from 'genlayer-js'
import {studionet} from 'genlayer-js/chains'
import {switchToStudio,assertStudioSigner} from './wallet.mjs'
const rpc=createClient({chain:studionet})
const $=id=>document.getElementById(id),box=$('box'),body=$('body'),store='flightpool'
let account='',active,page='Demo',busy=false
function show(t,h){$('caption').textContent=t;body.innerHTML=h;if(!box.open)box.showModal()}
const wallets=new Map(),sessionKey=store+'-wallet'
let current,epoch=0,chooser=false,nextAction
const valid=a=>/^0x[a-f0-9]{40}$/i.test(a)
function disconnect(){
 filter=0;scanned='';$('funds').textContent='';$('recover').hidden=true;$('entries').replaceChildren();
 epoch++;chooser=false;nextAction=null
 current?.removeListener?.('accountsChanged',changed)
 current?.removeListener?.('disconnect',disconnect)
 current=null;account='';$('status').textContent='';$('lookupStatus').textContent='';localStorage.removeItem(sessionKey)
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
 draw();walletBalance();if(next)next()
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
const address=deployment.address,explorer='https://explorer-studio.genlayer.com/'
const routes=[['SFO','San Francisco'],['SEA','Seattle'],['LAX','Los Angeles'],['DEN','Denver'],['LAS','Las Vegas'],['PHX','Phoenix']]
const tiers=[[0,0],[15,5],[30,10],[60,25],[120,50],[180,75],[240,100]]
const gen=n=>Number(n)/1e18
const fmt=p=>p/10000+' GEN'
$('slider').oninput=()=>{
 const m=+$('slider').value,p=tiers.filter(([d])=>m>=d).at(-1)[1]
 $('delay').textContent=m===240?'4h+':m+' min'
 $('estimate').textContent=fmt(p)
 $('pct').textContent=p+'% payout'
}
$('slider').oninput()
for(const [i,t] of ['15m','30m','1h','2h','3h','4h+','Canceled'].entries()){
 const b=document.createElement('button')
 b.textContent=t
 b.onclick=()=>{$('slider').value=tiers[Math.min(6,i+1)][0];$('slider').oninput();if(i===6)$('delay').textContent=t}
 $('quick').append(b)
}
$('rates').innerHTML=tiers.map(([m,p],i)=>'<div class="row" style="--rate:'+p+'%"><b>'+(i===6?'240+ min or canceled':m+'–'+(tiers[i+1][0]-1)+' min')+'</b><span>'+p+'% · '+fmt(p)+'</span></div>').join('')
let tab=0,version=0,available=false
const day=()=>Math.floor(Date.now()/86400000)
const prefix=()=>store+address+account
const saved=()=>JSON.parse(localStorage.getItem(prefix())||'{}')
const tx=h=>/^0x[0-9a-f]{64}$/i.test(h)?' <a target="_blank" rel="noopener" href="'+explorer+'transactions/'+h+'">Transaction ↗</a>':''
function note(text,h=''){clearTimeout(toast);toast=setTimeout(()=>$('status').textContent='',6500);$('status').textContent=text;$('status').insertAdjacentHTML('beforeend',tx(h))}
async function read(functionName,args=[]){
 const v=await rpc.readContract({address,functionName,args})
 return typeof v==='string'?JSON.parse(v):v
}
async function balance(){
 if(!address){$('pool').textContent='Pool pending deployment · Purchases paused';$('contract').hidden=true;return}
 $('contract').href=explorer+'address/'+address
 try{
 const p=await read('pool'),free=BigInt(p.funds)-BigInt(p.reserved)
 available=free>=10n**16n
 $('pool').innerHTML=metric('Total balance',gen(p.funds)+' GEN')+metric('Reserved',gen(p.reserved)+' GEN')+metric('Available',gen(free)+' GEN')
 }catch{available=false;$('pool').textContent='Pool unavailable · Retry shortly'}
 cards()
}
function cards(){
 const records=account?saved():{}
 $('cards').innerHTML=routes.map(([code,name],i)=>{
 const f=101+i,k=account+'-'+day()+'-'+f
 const rec=records[k],p=cache.get(k)
 const label=rec?.pending?'Confirming':p?outcome(p):rec?'View policy':available?'Available':'Paused'
 return '<article><div class="row"><small>FS'+f+' · DEMO</small><span class="pill '+label+'">'+label+'</span></div>'+route(i)+'<div class="row price">Premium <b>0.001 GEN</b></div><div class="row price">Max payout <b>0.01 GEN</b></div><button class="full '+(rec?'':'primary')+'" '+(!rec&&(busy||!available)?'disabled':'')+'>'+(rec?'See My Policies':available?'Buy protection':'Sales paused')+'</button></article>'
 }).join('')
 $('cards').querySelectorAll('button').forEach((b,i)=>b.onclick=()=>records[account+'-'+day()+'-'+(101+i)]?openPolicies():account?confirmBuy(i):choose(()=>confirmBuy(i)))
}
function openPolicies(){filter=0;tab=1;draw();window.scrollTo(0,0)}
function confirmBuy(i){
 const owner=account,f=String(101+i),d=String(day())
 show('Protect FS'+f+' · '+routes[i][0]+' → PDX','<p>Simulated flight · One random draw per purchase.</p><p>Pay <b>0.001 test GEN</b> plus network fees. Receive 0–0.01 test GEN at '+owner.slice(0,6)+'…'+owner.slice(-4)+'. No payout below 15 minutes. Your policy is public.</p><button class="primary full" id="confirm">Confirm in wallet</button>')
 $('confirm').onclick=()=>{box.close();if(account===owner)send('buy',[f,d],owner+'-'+d+'-'+f)}
}
async function send(method,args,key){
 if(busy||!account)return
 const owner=account,p=current,session=epoch,storage=prefix()
 busy=true;cards()
 try{
 note('Checking StudioNet and network fees…')
 await switchToStudio(p);await assertStudioSigner(p,owner)
 const client=createClient({chain:studionet,account:owner,provider:p})
 const {distribution,feeValue,messageAllocations}=await client.estimateTransactionFees()
 const call={address,functionName:method,args,value:method==='buy'?10n**15n:0n,fees:{distribution,feeValue,messageAllocations}}
 await client.simulateWriteContract(call);await assertStudioSigner(p,owner)
 if(epoch!==session||p!==current)throw Error('Wallet changed')
 note('Confirm in your wallet.')
 const h=await client.writeContract(call)
 const entries=JSON.parse(localStorage.getItem(storage)||'{}')
 entries[key]={...entries[key],pending:h,method}
 localStorage.setItem(storage,JSON.stringify(entries))
 if(account===owner){note('Submitted. Waiting for finality.',h);filter=0;tab=1;draw()}
 }catch(e){note(e.code===4001?'Canceled.':'Could not confirm. Check the daily limit, wallet balance and policy status. '+String(e.shortMessage||e.message).slice(0,110))}
 finally{busy=false;cards()}
}
const tracking=new Set()
async function track(k,row){
 const h=row.pending,storage=prefix()
 if(tracking.has(h))return
 tracking.add(h)
 try{
 const r=await rpc.waitForTransactionReceipt({hash:h,waitUntil:'finalized',interval:5000,retries:120})
 const all=JSON.parse(localStorage.getItem(storage)||'{}')
 if(all[k]?.pending!==h)return
 const ok=isSuccessful(r)&&r.lifecycle.outcome==='accepted'&&r.txExecutionResultName==='FINISHED_WITH_RETURN'
 delete all[k].pending
 if(ok)all[k][row.method]=h
 else if(row.method==='buy')delete all[k]
 localStorage.setItem(storage,JSON.stringify(all))
 if(storage===prefix()){$('lookupStatus').textContent='';note(ok?(row.method==='buy'?'Purchase confirmed. Check the policy below for the flight result.':'Settlement confirmed.'):'Execution failed.',h);draw();balance();walletBalance()}
 }catch{if(storage===prefix())note('Confirmation delayed. Refresh My Policies to retry.',h)}
 finally{tracking.delete(h)}
}
const cache=new Map(), schedules=['08:15–10:00','09:40–10:35','11:05–13:30','12:20–15:05','14:10–16:25','17:00–19:50']
let filter=0, toast, scanned=''
function route(i){
 const [code,city]=routes[i], [start,end]=schedules[i].split('–')
 return `<div class="route row"><b>${code}<span>${city}</span><time>${start}</time></b><i><em>✈</em></i><b>PDX<span>Portland</span><time>${end}</time></b></div>`
}
function metric(label,value){return '<div><span>'+label+'</span><b>'+value+'</b></div>'}
function outcome(p){
 if(p.state==='LOCKED')return p.due>Date.now()/1000?'Active':'Verifying'
 if(p.state==='REFUNDED')return 'Refunded'
 return Number(p.paid)?'Paid':p.minutes===0?'On time':'Completed'
}
function arrival(p){
 return p.state==='LOCKED'?'Pending':p.state==='REFUNDED'?'Unverified':p.minutes===-1?'Canceled':p.minutes===0?'On time':p.minutes+' min delay'
}
const stamp=t=>new Date(t*1000).toLocaleString('en-US',{month:'short',day:'numeric',year:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'UTC'})+' UTC'
function details(p,row){
 const open=p.state==='LOCKED',refund=p.state==='REFUNDED'
 const percent=p.minutes===-1?100:tiers.filter(([d])=>p.minutes>=d).at(-1)?.[1]
 const proof=refund?'Unsettled for 48 hours. Premium refunded.':open?'Waiting for the settlement transaction.':arrival(p)+' · '+percent+'% × 0.01 = '+gen(p.paid)+' test GEN'
 show('FS'+p.flight+' · '+outcome(p),route(+p.flight-101)+
 '<p>Illustrative flight times · Pacific time</p><hr>Purchased '+stamp(p.opened)+'<br>Premium · 0.001 test GEN<br>Draw · '+stamp(p.due)+(p.closed?'<br>Settled · '+stamp(p.closed):'')+
 '<h3>Settlement</h3><p>'+proof+'</p><a target="_blank" rel="noopener" href="https://api.drand.sh/public/'+p.round+'">Draw #'+p.round+' ↗</a> '+tx(row.buy).replace('Transaction','Purchase')+tx(row.settle).replace('Transaction','Settlement')+
 (open&&p.due<=Date.now()/1000?'<button class="primary full" id="manual">Settle now · network fee applies</button>':''))
 if($('manual'))$('manual').onclick=()=>{box.close();send('settle',[p.key],p.key)}
}
function render(){
 const entries=$('entries'),rows=Object.entries(saved()).reverse()
 const list=rows.map(([k])=>cache.get(k)).filter(Boolean)
 const total=state=>gen(list.reduce((a,p)=>a+(p.state===state?BigInt(p.paid):0n),0n))
 $('stats').innerHTML=metric('Total policies',list.length)+metric('Active',list.filter(p=>p.state==='LOCKED').length)+metric('Premiums paid',list.length/1000+' GEN')+metric('Total payout',total('SETTLED')+' GEN')
 const frag=document.createDocumentFragment()
 for(const [k,row] of rows){
  const p=cache.get(k),open=!p||p.state==='LOCKED'
  if(filter===1&&!open||filter===2&&open)continue
  const el=document.createElement('article')
  if(!p||row.pending){
   el.innerHTML=row.pending?'◷ Waiting for network confirmation… '+tx(row.pending):p===null?'Policy unavailable. Refresh to retry.':'Checking policy…'
  }else{
   const state=outcome(p)
   el.className='ticket'
   el.innerHTML=`<div><div class="row"><small>FS${p.flight} · SIMULATED</small><small>PT</small></div>${route(+p.flight-101)}</div><div><div class="row"><span class="pill ${state.replace(' ','')}">${state}</span><span ${open?'data-due="'+p.due+'"':''}>${open?'Awaiting settlement':stamp(p.opened)}</span></div>
   <div class="facts">${metric('Arrival',arrival(p))}${metric('Premium','0.001 GEN')}${metric(state==='Refunded'?'Refund':'Payout',open?'Pending':gen(p.paid)+' GEN')}<button>View details ↗</button></div></div>`
   el.querySelector('button').onclick=()=>details(p,row)
  }
  frag.append(el)
 }
 if(!frag.childNodes.length)frag.append('No matching policies. Choose a flight or look up an earlier purchase.')
 entries.replaceChildren(frag)
 tick()
}
function tick(){
 document.querySelectorAll('[data-due]').forEach(el=>{
 const t=Math.ceil(+el.dataset.due-Date.now()/1000)
 el.textContent=t>0?'Draw in '+t+'s':'Awaiting automatic settlement'
 if(t<=0&&el.previousElementSibling.textContent==='Active'){el.previousElementSibling.textContent='Verifying';el.previousElementSibling.className='pill Verifying'}
 })
}
setInterval(tick,1000)
$('restore').onclick=()=>{$('recover').hidden=!$('recover').hidden}
function select(i){
 filter=i
 $('filters').querySelectorAll('button').forEach((b,j)=>{b.setAttribute('aria-pressed',i===j);b.onclick=()=>{select(j);render()}})
}
async function policies(v){
 $('restore').hidden=$('stats').hidden=$('filters').hidden=!account
 if(!account){
 $('recover').hidden=true
 $('entries').innerHTML='<button id="connect">Connect Wallet</button>'
 $('connect').onclick=()=>choose();return
 }
 select(filter)
 render()
 const owner=account, key=prefix(), entries=saved(),today=day()
 const scan=scanned!==key+today
 const keys=new Set(Object.keys(entries))
 if(scan)for(const i of routes.keys())keys.add(owner+'-'+today+'-'+(101+i))
 let retry=false
 await Promise.all([...keys].map(async k=>{
 const row=entries[k]
 if(row?.pending){track(k,row);return}
 const old=cache.get(k)
 if(old&&old.state!=='LOCKED')return
 try{
 const p=await read('policy',[k])
 if(v!==version)return
 if(p.key!==k||p.recipient!==owner){if(row)cache.set(k,null);return}
 cache.set(k,p)
 if(!row){const all=saved();all[k]??={};localStorage.setItem(key,JSON.stringify(all))}
 if(old?.state==='LOCKED'&&p.state!=='LOCKED')note('FS'+p.flight+' · '+outcome(p)+' · '+gen(p.paid)+' test GEN')
 }catch{retry=true;if(!old&&row)cache.set(k,null)}
 }))
 if(v===version){if(!retry)scanned=key+today;render()}
}
async function walletBalance(){
 const owner=account
 if(!owner){$('funds').textContent='';return}
 try{
 const value=await rpc.getBalance({address:owner})
 if(account===owner)$('funds').textContent=gen(value).toFixed(4)+' GEN'
 }catch{if(account===owner)$('funds').textContent=''}
}
function draw(){
 const v=++version
 ;['home','mine','rules'].forEach((id,i)=>$(id).hidden=tab!==i)
 document.querySelectorAll('nav button').forEach((b,i)=>{b.setAttribute('aria-pressed',i===tab);b.onclick=()=>{tab=i;draw()}})
 cards();if(tab===1)policies(v)
}
for(const id of ['demo','live'])$(id).onclick=()=>{
 $('choices').hidden=id!=='demo';$('coming').hidden=id==='demo'
 for(const b of ['demo','live'])$(b).setAttribute('aria-pressed',id===b)
}
$('closeBox').onclick=()=>box.close()
$('refresh').onclick=()=>{scanned='';draw();balance();walletBalance()}
draw();balance()
setInterval(()=>{if(!document.hidden&&!busy){if(tab===1)draw();else cards()}},15000)
setInterval(()=>{balance();walletBalance()},60000)
$('date').value=new Date().toISOString().slice(0,10)
$('recover').onsubmit=async e=>{
 e.preventDefault()
 if(!account)return
 const who=account,dayId=Math.floor($('date').valueAsNumber/86400000)
 const keys=routes.map((_,i)=>who+'-'+dayId+'-'+(101+i))
 $('lookupStatus').textContent='Looking up…'
 const found=await Promise.allSettled(keys.map(k=>read('policy',[k])))
 if(account!==who)return
 const all=saved()
 let count=0
 found.forEach(({value:p},i)=>{
 if(p?.key===keys[i]&&p.recipient===who){all[p.key]??={};count++}
 })
 localStorage.setItem(prefix(),JSON.stringify(all))
 if(dayId!==Math.floor($('date').valueAsNumber/86400000))return
 $('lookupStatus').textContent=found.some(r=>r.status==='rejected')?'Lookup incomplete. Retry.':count?'Policies restored':keys.some(k=>all[k])?'Saved locally · checking network…':'No purchases found for this UTC date.'
 filter=0;draw()
}

$('date').onchange=()=>{$('lookupStatus').textContent=''}
