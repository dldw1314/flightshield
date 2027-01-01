import deployment from './deployment.json'
import {createClient,isSuccessful} from 'genlayer-js'
import {studionet} from 'genlayer-js/chains'
import {switchToStudio,assertStudioSigner} from '../wallet.mjs'
const rpc=createClient({chain:studionet}),address=deployment.address
const API='https://data.gov.il/api/3/action/datastore_search',RID='e83f763b-b7d7-479e-b172-ae981ddc6de5',explorer='https://explorer-studio.genlayer.com/'
const $=id=>document.getElementById(id),dlg=$('dialog'),body=$('dialogBody')
const fields=['CHOPER','CHFLTN','CHSTOL','CHLOC1']
let flights=[],provider=null,account='',available=false,busy=false,version=0,providers=new Map(),flightFresh=false,loadedAt=0,pageLimit=12,owned=new Set()
function el(tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e}
function action(text,fn,cls='primary full'){const b=el('button',text,cls);b.onclick=fn;return b}
function message(s){$('status').textContent=s}
function show(title,...nodes){$('caption').textContent=title;body.replaceChildren(...nodes);if(!dlg.open)dlg.showModal()}
const gen=n=>Number(n)/1e18
const tlabel=s=>s.replace('T',' ').slice(0,16)+' (TLV)'
const id=r=>fields.map(k=>r[k]).join('-')
const key=(a,r)=>a+'-'+id(r)
const now=()=>Math.floor(Date.now()/1000)
function utc(s){
 if(!/^20\d\d-(11|12|01|02)-\d\dT\d\d:\d\d:00$/.test(s))return 0
 const d=new Date(s+'+02:00')
 if(!Number.isFinite(d.valueOf()))return 0
 return d.valueOf()/1000
}
function safe(r){return /^[A-Z0-9]{2}$/.test(r.CHOPER)&&/^[0-9]{1,4}$/.test(r.CHFLTN)&&/^[A-Z]{3}$/.test(r.CHLOC1)&&r.CHLOC1!=='TLV'&&utc(r.CHSTOL)>0}
function eligible(r){return flightFresh&&Date.now()-loadedAt<120000&&safe(r)&&r.CHAORD==='A'&&r.CHRMINE==='NOT FINAL'&&(!r.CHPTOL||r.CHPTOL===r.CHSTOL)&&utc(r.CHSTOL)>=now()+3600&&utc(r.CHSTOL)<=now()+172800}
function link(label,url){const a=el('a',label);a.href=url;a.target='_blank';a.rel='noopener';return a}
async function read(method,args=[]){if(!address)throw Error('Pool not deployed');const v=await rpc.readContract({address,functionName:method,args});return typeof v==='string'?JSON.parse(v):v}
async function load(){
 flightFresh=false;drawFlights();$('sourceState').textContent='Fetching official arrivals…'
 try{
  const q=new URLSearchParams({resource_id:RID,filters:JSON.stringify({CHAORD:'A'}),limit:'3000'})
  const r=await fetch(API+'?'+q,{cache:'no-store',signal:AbortSignal.timeout(20000)})
  if(!r.ok)throw Error('Data provider unavailable')
  const payload=await r.json(),data=payload.result
  if(payload.success!==true||data.resource_id!==RID||data.total!==data.records.length)throw Error('Incomplete flight board')
  const counts=new Map()
  for(const x of data.records)if(safe(x)){const k=id(x);counts.set(k,(counts.get(k)||0)+1)}
  const retrieved=data.records.filter(x=>safe(x)&&counts.get(id(x))===1&&x.CHAORD==='A'&&utc(x.CHSTOL)>=now()+3600&&utc(x.CHSTOL)<=now()+172800&&x.CHRMINE==='NOT FINAL'&&(!x.CHPTOL||x.CHPTOL===x.CHSTOL))
  flights=retrieved.sort((a,b)=>utc(a.CHSTOL)-utc(b.CHSTOL));loadedAt=Date.now();flightFresh=true
  $('sourceState').textContent=flights.length+' eligible upcoming flights · fetched '+new Date().toISOString().slice(11,19)+' UTC'
 }catch(e){$('sourceState').textContent='Official feed unavailable. Purchases paused; retry shortly.'}
 drawFlights()
}
async function pool(){
 try{const p=await read('pool');const free=BigInt(p.funds)-BigInt(p.reserved);available=free>=10n**16n;$('poolStatus').textContent='Live pool: '+gen(free).toFixed(4)+' test GEN available · '+gen(p.funds).toFixed(4)+' total · '+gen(p.reserved).toFixed(4)+' reserved · '+p.count+' policies';$('contract').href=explorer+'address/'+address}
 catch{available=false;$('poolStatus').textContent='Live pool unavailable · purchases paused';$('contract').removeAttribute('href')}
 drawFlights()
}
function drawFlights(){
 const card=$('flightCards'),q=$('search').value.trim().toUpperCase(),frag=document.createDocumentFragment()
 const matches=flights.filter(x=>!q||id(x).toUpperCase().includes(q)||[x.CHOPER,x.CHFLTN,x.CHLOC1].join(' ').toUpperCase().includes(q))
 $('visibleFlights').textContent=matches.length?'Showing '+Math.min(pageLimit,matches.length)+' of '+matches.length+' eligible flights':''; $('moreFlights').hidden=matches.length<=pageLimit
 for(const r of matches.slice(0,pageLimit)){
  const a=el('article');a.append(el('small','REAL ARRIVAL · NOT FINAL'),el('div',r.CHOPER+' '+r.CHFLTN,'flight-title'))
  const route=el('div',null,'flight-route');route.append(el('b',r.CHLOC1),el('span','✈'),el('b','TLV'));a.append(route,el('div','Scheduled '+tlabel(r.CHSTOL),'data-line'),el('div','0.001 test GEN · up to 0.01 test GEN','data-line'))
  const already=account&&owned.has(key(account,r));const b=action(already?'View existing policy':!address||!available?'Purchases paused':!eligible(r)?'Refresh required':busy?'Waiting…':'Buy test protection',()=>already?view(true):confirm(r));b.disabled=!already&&(!address||!available||!eligible(r)||busy);a.append(b);frag.append(a)
 }
 if(!frag.childNodes.length)frag.append(el('article',flightFresh?'No eligible flights match this filter.':'Waiting for a fresh, verified flight list.','empty'))
 card.replaceChildren(frag)
}
function register(p,id,label){if(p?.request&&!providers.has(id))providers.set(id,{p,label})}
window.addEventListener('eip6963:announceProvider',({detail:d})=>{if(d?.provider?.request)register(d.provider,String(d.info?.uuid||d.info?.rdns),String(d.info?.name||'Browser wallet'))})
window.dispatchEvent(new Event('eip6963:requestProvider'))
function scan(){for(const [i,p] of (window.ethereum?.providers?.length?window.ethereum.providers:[window.ethereum]).entries()){if(p?.request&&![...providers.values()].some(x=>x.p===p))register(p,'injected-'+i,p.isMetaMask?'MetaMask':p.isOkxWallet?'OKX Wallet':'Browser wallet')}}
async function walletBalance(){const who=account;if(!who){$('liveWalletBalance').textContent='';return}try{const value=await rpc.getBalance({address:who});if(account===who)$('liveWalletBalance').textContent=gen(value).toFixed(4)+' GEN'}catch{if(account===who)$('liveWalletBalance').textContent=''}}
function disconnect(){provider?.removeListener?.('accountsChanged',disconnect);provider?.removeListener?.('disconnect',disconnect);provider=null;account='';owned.clear();version++;$('wallet').textContent='Connect wallet';$('liveWalletBalance').textContent='';$('policyCards').replaceChildren();drawFlights()}
function choose(next){
 scan();const nodes=[el('p','Connect a wallet for StudioNet test tokens only. Every write requires wallet confirmation.')];for(const {p,label} of providers.values())nodes.push(action(label,async()=>{try{const [a]=await p.request({method:'eth_requestAccounts'});if(!/^0x[0-9a-f]{40}$/i.test(a))throw Error('No wallet account');disconnect();provider=p;account=a.toLowerCase();p.on?.('accountsChanged',disconnect);p.on?.('disconnect',disconnect);$('wallet').textContent=account.slice(0,6)+'…'+account.slice(-4);dlg.close();policies();walletBalance();if(next)next()}catch(e){message('Wallet connection canceled or unavailable.')}} ,'outline full'))
 if(!providers.size)nodes.push(el('p','No browser wallet detected.'))
 show('Connect wallet',...nodes)
}
$('wallet').onclick=()=>account?show('Connected wallet',el('p',account),action('Disconnect',()=>{disconnect();dlg.close()})):choose()
function confirm(r){
 if(!account)return choose(()=>confirm(r))
 if(!eligible(r)||!available||busy){message('Flight availability changed. Refresh before purchasing.');return}
 show('Test protection: '+r.CHOPER+' '+r.CHFLTN,el('p',r.CHLOC1+' → TLV · '+tlabel(r.CHSTOL)),el('p','0.001 test GEN plus network fees. No real insurance or money. Final arrival or cancellation comes from the airport record and is independently checked by GenLayer.'),action('Confirm in wallet',()=>{dlg.close();submit('buy_live',fields.map(k=>r[k]),10n**15n)}))
}
async function submit(method,args,value=0n){
 if(!account||!provider||busy||!address)return
 const who=account,p=provider,v=version;busy=true;drawFlights()
 try{await switchToStudio(p);await assertStudioSigner(p,who)
  const c=createClient({chain:studionet,account:who,provider:p});const est=await c.estimateTransactionFees()
  const fees={distribution:est.distribution,feeValue:est.feeValue,messageAllocations:est.messageAllocations}
  const call={address,functionName:method,args,value,fees};const simulated=await c.simulateWriteContract(call)
  if(simulated?.execution_result&&simulated.execution_result!=='SUCCESS')throw Error('Preflight rejected')
  await assertStudioSigner(p,who);if(v!==version||p!==provider)throw Error('Wallet changed')
  const h=await c.writeContract(call);$('status').replaceChildren(el('span','Submitted. Waiting for finality. '),link('Transaction ↗',explorer+'transactions/'+h));const receipt=await rpc.waitForTransactionReceipt({hash:h,waitUntil:'finalized',interval:5000,retries:120})
  if(!isSuccessful(receipt)||receipt.lifecycle.outcome!=='accepted'||receipt.txExecutionResultName!=='FINISHED_WITH_RETURN')throw Error('Transaction not accepted')
  $('status').replaceChildren(el('span','Transaction finalized. '),link('View receipt ↗',explorer+'transactions/'+h));if(v===version){view(true);await pool();await walletBalance()}
 }catch(e){message('Transaction not confirmed: '+String(e.shortMessage||e.message).slice(0,140))}
 finally{busy=false;drawFlights()}
}
async function policies(){
 const container=$('policyCards')
 if(!account){container.replaceChildren(el('article','Connect your StudioNet wallet to view policies.','empty'));return}
 const who=account,v=version;try{
 let before='0',rows=[]
 for(let i=0;i<20;i++){const p=await read('owner_page',[who,before]);rows.push(...p.rows);if(p.before==='0')break;before=p.before}
 if(who!==account||v!==version)return
 owned=new Set(rows.map(p=>p.key));drawFlights()
 const frag=document.createDocumentFragment()
 for(const p of rows){
  const a=el('article'),f=p.flight;const state=p.state==='LOCKED'?(p.due>now()?'Active':'Awaiting final result'):p.state==='REFUNDED'?'Refunded':Number(p.paid)>0?'Paid':'Settled without payout'
  a.append(el('small','LIVE TEST POLICY'),el('div',f.CHOPER+' '+f.CHFLTN,'flight-title'),el('p',f.CHLOC1+' → TLV · '+tlabel(f.CHSTOL)),el('b',state))
  const info=p.state==='SETTLED'?(p.minutes===-1?'Canceled':p.minutes+' min delay')+' · '+gen(p.paid)+' test GEN':p.state==='REFUNDED'?'Premium refund: '+gen(p.returned)+' test GEN':'Payout pending. No verified final result yet.'
  a.append(el('p',info,'data-line'),link('Airport evidence ↗',p.source))
  if(p.state==='LOCKED'&&now()>=p.due&& (now()>=p.expiry||now()>=Number(p.checked||0)+900))a.append(action('Check settlement · test fee applies',()=>show('Confirm settlement',el('p','GenLayer will check the actual airport record. This does not guarantee a payout.'),action('Confirm in wallet',()=>{dlg.close();submit('settle',[p.key])}))))
  frag.append(a)
 }
 if(!rows.length)frag.append(el('article','No live policies for this address.','empty'));container.replaceChildren(frag)
 }catch{if(who===account)container.replaceChildren(el('article','Could not read policy history. Retry shortly.','empty'))}
}
function view(mine){$('home').hidden=mine;$('mine').hidden=!mine;$('homeNav').setAttribute('aria-pressed',!mine);$('mineNav').setAttribute('aria-pressed',mine);if(mine)policies()}
$('homeNav').onclick=()=>view(false);$('mineNav').onclick=()=>view(true);$('close').onclick=()=>dlg.close();$('reload').onclick=()=>{load();pool()};$('refreshPolicies').onclick=policies;$('search').oninput=()=>{pageLimit=12;drawFlights()};$('moreFlights').onclick=()=>{pageLimit+=12;drawFlights()}
load();pool();setInterval(()=>{if(!document.hidden&&!busy){walletBalance();if($('mine').hidden){load();pool()}else policies()}},60000)
