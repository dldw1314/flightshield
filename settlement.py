"""Discover pending StudioNet policies. No stored signer or user-controlled endpoints."""
import json,sys,time,os
from datetime import datetime,timezone
from pathlib import Path

def pending(read):
    cursor=0
    while True:
        result=json.loads(read('page',str(cursor)))
        yield from result['rows']
        nxt=int(result['before'])
        if nxt==0:return
        if nxt<0 or cursor and nxt>=cursor:raise ValueError('Bad cursor')
        cursor=nxt

def eligible(p,now):
    if not p or p['state']!='LOCKED':return False
    if p['mode']=='DEMO':return now>=p['due']+5
    if p['mode']!='LIVE':return False
    due=int(datetime.fromisoformat(p['flight']['CHSTOL']).replace(tzinfo=timezone.utc).timestamp())-7200
    return now>=p['expiry'] or now>=max(due+5,p.get('checked',0)+900)

def verify_transfers(p,r):
    expected=sorted((p[k],int(p[v])) for k,v in [('recipient','paid'),('sponsor','returned')] if int(p[v]))
    if sorted((m['recipient'].lower(),int(m['value'])) for m in (r.get('messages') or []))!=expected:raise RuntimeError('Transfer mismatch')

def main(send):
    from genlayer_py import create_account,create_client
    from genlayer_py.chains import studionet
    account=create_account()
    c=create_client(chain=studionet,account=account)
    funded=False
    failures=0
    for name in ['FlightPool']:
        address=json.loads(Path(name+'.json').read_text())['address']
        def read(method,arg):
            return c.read_contract(address=address,function_name=method,args=[arg])
        try:
            rows=[p for p in pending(read) if eligible(p,int(time.time()))]
            print(name,len(rows),'due')
        except Exception as exc:
            print(name,type(exc).__name__,str(exc)[:160])
            failures+=1
            continue
        for p in sorted(rows,key=lambda x:x['opened'])[:3]:
            key=p['key']
            print('Checking',key)
            if not send:continue
            try:
                if not funded:
                    c.fund_account(account.address,10**18)
                    funded=True
                if not eligible(read('policy',key),int(time.time())):continue
                est=c.estimate_transaction_fees()
                fees={k:est[k] for k in ('distribution','feeValue','messageAllocations') if k in est}
                call=dict(address=address,function_name='settle',args=[key],fees=fees)
                sim=c.simulate_write_contract(**call)
                if sim['execution_result']!='SUCCESS':raise RuntimeError('Preflight failed')
                h=c.write_contract(**call)
                print(key,h)
                r=c.wait_for_transaction_receipt(h,wait_until='finalized',interval=6000,retries=120)
                if (r['lifecycle']['state'],r['lifecycle']['outcome'],r['txExecutionResultName'])!=('finalized','accepted','FINISHED_WITH_RETURN'):
                    raise RuntimeError('Execution failed')
                p=read('policy',key)
                if p['state']!='LOCKED':
                    verify_transfers(p,r)
                print(key,p['state'],p.get('paid'),p.get('returned'))
                if os.getenv('GITHUB_STEP_SUMMARY'):
                    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
                        print(key,p['state'],f'[Transaction](https://explorer-studio.genlayer.com/transactions/{h})\n',file=f)
            except Exception as exc:
                print(key,type(exc).__name__,str(exc)[:160])
                failures+=1
    return bool(failures)
if __name__=='__main__':sys.exit(main(sys.argv[1:]==['--submit']))
