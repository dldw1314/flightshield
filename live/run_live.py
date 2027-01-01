"""Isolated StudioNet pilot. Never use user credentials or mainnet; no real insurance."""
import argparse,hashlib,json,time,sys
from datetime import datetime,timezone
from pathlib import Path
from collections import Counter
from urllib.parse import urlencode
from urllib.request import Request,urlopen

BASE=Path(__file__).resolve().parent
RID='e83f763b-b7d7-479e-b172-ae981ddc6de5'
API='https://data.gov.il/api/3/action/datastore_search?'
DEPLOY=BASE/'deployment.json'
EVIDENCE=BASE/'live-evidence.json'
CODE=BASE/'LiveFlightPool.py'
FUND=5*10**16
PREMIUM=10**15

def save(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False))
    tmp.replace(path)
def load(path,default=None):
    return json.loads(path.read_text()) if path.exists() else (default if default is not None else {})
def candidates():
    from re import fullmatch
    url=API+urlencode(dict(resource_id=RID,filters=json.dumps({'CHAORD':'A'}),limit=3000))
    with urlopen(Request(url,headers={'Accept':'application/json'}),timeout=20) as res:
        v=json.load(res)
    a=v['result']
    if not v['success'] or a['resource_id']!=RID or a['total']!=len(a['records']):
        raise RuntimeError('Incomplete data')
    now=int(time.time())
    rows=a['records']; matches=[]
    counts=Counter(tuple(r.get(k) for k in ('CHOPER','CHFLTN','CHSTOL','CHLOC1')) for r in rows)
    for r in rows:
        carrier,number,scheduled,origin=(r.get(k,'') for k in ('CHOPER','CHFLTN','CHSTOL','CHLOC1'))
        if r.get('CHRMINE')!='NOT FINAL' or r.get('CHPTOL') not in (None,'',scheduled):continue
        if not all(isinstance(x,str) for x in (carrier,number,scheduled,origin)):continue
        if not fullmatch('[A-Z0-9]{2}',carrier) or not fullmatch('[0-9]{1,4}',number) or not fullmatch('[A-Z]{3}',origin) or origin=='TLV':continue
        if counts[(carrier,number,scheduled,origin)]!=1:continue
        try:d=datetime.fromisoformat(scheduled)
        except ValueError:continue
        if d.month not in (11,12,1,2) or d.second or d.tzinfo:continue
        due=int(d.replace(tzinfo=timezone.utc).timestamp())-7200
        if 90*60<=due-now<=12*3600:matches.append((due,carrier,number,scheduled,origin))
    return sorted(matches)
def sdk():
    from genlayer_py import create_account,create_client
    from genlayer_py.chains import studionet
    account=create_account()
    return account,create_client(chain=studionet,account=account)
def jsonready(v):return json.loads(json.dumps(v,default=str))
def fees(c):
    est=c.estimate_transaction_fees()
    return {k:est[k] for k in ('distribution','feeValue','messageAllocations') if k in est}
def receipt(c,h):
    r=c.wait_for_transaction_receipt(h,wait_until='finalized',interval=5000,retries=140)
    if (r['lifecycle']['state'],r['lifecycle']['outcome'],r['txExecutionResultName'])!=('finalized','accepted','FINISHED_WITH_RETURN'):
        raise RuntimeError('Transaction did not finalize successfully: '+str(h))
    return jsonready(dict(lifecycle=r['lifecycle'],execution=r['txExecutionResultName'],data=r.get('data'),messages=r.get('messages'),votes=(r.get('consensus_data') or {}).get('votes')))
def write(c,addr,method,args,value=0):
    call=dict(address=addr,function_name=method,args=args,value=value,fees=fees(c))
    sim=c.simulate_write_contract(**call)
    if sim.get('execution_result')!='SUCCESS':raise RuntimeError('Preflight rejected '+method+': '+str(sim)[:500])
    return c.write_contract(**call)
def launch():
    digest=hashlib.sha256(CODE.read_bytes()).hexdigest()
    log=load(EVIDENCE)
    if log.get('key'):print('Policy already purchased',log['key']);return
    account,c=sdk()
    c.fund_account(account.address,10**18)
    dep=load(DEPLOY)
    if dep and dep.get('sha256')!=digest:raise RuntimeError('Deployment code differs')
    if not dep:
        h=c.deploy_contract(code=CODE.read_bytes(),args=[],fees=fees(c))
        dep=dict(sha256=digest,tx=h,network='StudioNet',created_utc=datetime.now(timezone.utc).isoformat())
        save(DEPLOY,dep);print('Deploy submitted:',h,flush=True)
    if not dep.get('address'):
        r=receipt(c,dep['tx']);dep.update(address=r['data']['contract_address'],receipt=r);save(DEPLOY,dep)
    addr=dep['address'];print('Live pilot address:',addr,flush=True)
    def read(method,args=[]):return c.read_contract(address=addr,function_name=method,args=args)
    pool=read('pool')
    if int(pool['funds'])<FUND:
        if not log.get('fund_tx'):
            h=write(c,addr,'fund',[],FUND);log['fund_tx']=h;save(EVIDENCE,log);print('Test pool funding:',h,flush=True)
        log['fund_receipt']=receipt(c,log['fund_tx']);save(EVIDENCE,log)
    if not log.get('purchase_tx'):
        options=candidates()
        if not options:raise RuntimeError('No eligible unique upcoming flights')
        due,carrier,number,scheduled,origin=options[0]
        args=[carrier,number,scheduled,origin]
        key=account.address.lower()+'-'+carrier+'-'+number+'-'+scheduled+'-'+origin
        log.update(flight=args,due=due,key_candidate=key,buyer=account.address,pre_purchase=read('pool'),contract=addr)
        h=write(c,addr,'buy_live',args,PREMIUM)
        log['purchase_tx']=h;save(EVIDENCE,log);print('Live purchase:',h,args,flush=True)
    log['purchase_receipt']=receipt(c,log['purchase_tx']);log['key']=log['key_candidate']
    p=read('policy',[log['key']]);assert p['state']=='LOCKED' and p['mode']=='LIVE' and p['recipient'].lower()==log['buyer'].lower()
    log['locked']=p;log['post_purchase']=read('pool')
    assert int(log['post_purchase']['reserved'])-int(log['pre_purchase']['reserved'])==10**16
    assert int(log['post_purchase']['funds'])-int(log['pre_purchase']['funds'])==PREMIUM
    save(EVIDENCE,log)
    print(json.dumps(dict(contract=addr,key=log['key'],due_utc=datetime.fromtimestamp(p['due'],timezone.utc).isoformat(),flight=p['flight'],pool=log['post_purchase'],purchase=log['purchase_tx']),indent=2),flush=True)
def fetch_exact(f):
    q=urlencode(dict(resource_id=RID,filters=json.dumps(f,separators=(",",":")),limit=4))
    with urlopen(Request(API+q,headers={'Accept':'application/json'}),timeout=20) as res:
        d=json.load(res)
    a=d["result"]
    if d["success"] is not True or a["resource_id"]!=RID or a["total"]!=1 or len(a["records"])!=1:
        return None
    row=a["records"][0]
    return row if all(row.get(k)==v for k,v in f.items()) else None
def final_airport_result(p,now):
    if now>=p["expiry"]:return True
    row=fetch_exact(p["flight"])
    if row is None:return False
    status=row.get("CHRMINE")
    if status=="CANCELED":
        return True
    if status!="LANDED":return False
    try:
        t=datetime.fromisoformat(row["CHPTOL"])
        if t.second or t.month not in (11,12,1,2) or t.tzinfo:return False
        at=int(t.replace(tzinfo=timezone.utc).timestamp())-7200
        return at<=now and -21600<=at-p["due"]<=86400
    except (TypeError,KeyError,ValueError):
        return False
def check(send=False):
    dep=load(DEPLOY); log=load(EVIDENCE)
    assert dep.get("network")=="StudioNet" and dep["sha256"]==hashlib.sha256(CODE.read_bytes()).hexdigest()
    account,c=sdk();addr=dep["address"];key=log["key"];assert log["contract"]==addr
    def read(method,args=[]):return c.read_contract(address=addr,function_name=method,args=args)
    p=read("policy",[key])
    assert p["key"]==key and p["mode"]=="LIVE" and p["recipient"].lower()==log["buyer"].lower()
    print("Policy:",json.dumps(p),flush=True)
    attempts=log.setdefault("settlement_attempts",[])
    def verify_attempt(att):
        att["receipt"]=receipt(c,att["tx"])
        out=read("policy",[key]);att["policy"]=out;att["after"]=read("pool")
        if out["state"]!="LOCKED":
            amount=int(out["paid"])+int(out["returned"])
            transfers=[(m["recipient"].lower(),int(m["value"])) for m in (att["receipt"]["messages"] or [])]
            assert transfers==([(out["recipient"],amount)] if amount else []),transfers
            if int(att["before"]["count"])==int(att["after"]["count"]):
                assert int(att["before"]["reserved"])-int(att["after"]["reserved"])==10**16
                assert int(att["before"]["funds"])-int(att["after"]["funds"])==amount
            log["final"]=out;log["final_pool"]=att["after"];log["verified_settlement_tx"]=att["tx"]
        save(EVIDENCE,log);print("Result",att["tx"],out["state"],out.get("minutes"),out["paid"],out["returned"],flush=True);return out
    if attempts and not attempts[-1].get("receipt"):
        # Do not create a duplicate transaction after an ambiguous/slow receipt.
        return verify_attempt(attempts[-1])
    if p["state"]!="LOCKED":
        log["final"]=p;log["final_pool"]=read("pool");save(EVIDENCE,log);return p
    now=int(time.time())
    if now<p["due"] or (now<p["expiry"] and now<p.get("checked",0)+900):
        print("Not eligible yet",flush=True);return p
    if not send:return p
    if not final_airport_result(p,now):
        print("No usable final airport result, no transaction sent",flush=True);return p
    # An independent, new ephemeral testnet signer pays only faucet test fees.
    c.fund_account(account.address,10**18)
    current=read("policy",[key])
    if current["state"]!="LOCKED":return current
    before=read("pool")
    h=write(c,addr,"settle",[key]);att=dict(tx=h,settler=account.address,before=before)
    attempts.append(att);save(EVIDENCE,log)
    return verify_attempt(att)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('command',choices=['start','check','settle']); args=a.parse_args()
    if args.command=='start':launch()
    else:check(args.command=='settle')
