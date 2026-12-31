import json,sys,time,hashlib
from pathlib import Path
from genlayer_py import create_client,create_account
from genlayer_py.chains import studionet
from web3 import Web3

code=Path('FlightShieldDemo.py').read_bytes()
digest=hashlib.sha256(code).hexdigest()
file=Path('demo-network.json')
net=json.loads(file.read_text()) if file.exists() else dict(sha256=digest)
assert digest==net['sha256']
a=create_account()
c=create_client(chain=studionet,account=a)
def save():
    file.write_text(json.dumps(net,indent=2))
def submit(row,method,args,value=0):
    if not row.get('hash'):
        if sys.argv[1:]!=['--send']:raise RuntimeError('Read only')
        if not getattr(submit,'funded',False):
            c.fund_account(a.address,10**18)
            submit.funded=True
        f=c.estimate_transaction_fees()
        fees={k:f[k] for k in ('distribution','feeValue','messageAllocations') if k in f}
        if method=='deploy':
            h=c.deploy_contract(code=code,args=[],fees=fees)
        else:
            call=dict(address=net['address'],function_name=method,args=args,value=value,fees=fees)
            sim=c.simulate_write_contract(**call)
            if sim['execution_result']!='SUCCESS':raise RuntimeError(str(sim)[:600])
            h=c.write_contract(**call)
        row.update(hash=h,method=method,args=args,sender=a.address,value=str(value))
        save()
        print(method,h)
    if 'execution' not in row:
        r=c.wait_for_transaction_receipt(row['hash'],wait_until='finalized',interval=5000,retries=140)
        row.update(lifecycle=r['lifecycle'],execution=r['txExecutionResultName'],votes=(r['consensus_data'] or {}).get('votes'))
        if method=='deploy' and row['execution']=='FINISHED_WITH_RETURN':
            net['address']=r['data']['contract_address']
        save()
        print(row['lifecycle'],row['execution'],list((row['votes'] or {}).values()))
    assert row['execution']=='FINISHED_WITH_RETURN' and row['lifecycle']['state']=='finalized' and row['lifecycle']['outcome']=='accepted'
if __name__=='__main__':
    submit(net.setdefault('deploy',{}),'deploy',[])
    print(net['address'])


