"""Permissionless StudioNet demo worker. Never targets the LIVE contract."""
from pathlib import Path
import sys,json,time,re
import demo_studio as s
from web3 import Web3
addr=s.net['address']
cap=10**16
def balance(x):
    return s.c.get_balance(Web3.to_checksum_address(x))
def read(key):
    return s.c.read_contract(address=addr,function_name='policy',args=[key])
def snap(p):
    return dict(policy=p,recipient=balance(p['recipient']),sponsor=balance(p['sponsor']))
def run(key):
    d=s.net
    p=read(key)
    assert p['mode']=='DEMO' and p['key']==key and d['address']==addr
    d['key']=key
    def mark(state):
        d.update(watcher=state,heartbeat=int(time.time()))
        s.save()
    if 'locked' not in d:
        assert p['state']=='LOCKED' and int(p['locked'])==cap
        d['locked']=snap(p)
        mark('waiting')
    print(key,'locked',flush=True)
    time.sleep(max(0,p['due']+3-time.time()))
    s.a=s.create_account()
    s.c=s.create_client(chain=s.studionet,account=s.a)
    s.submit.funded=False
    if not d['attempts']:d['attempts'].append({})
    mark('submitting')
    s.submit(d['attempts'][0],'settle',[key])
    p=read(key)
    assert p['state']=='SETTLED' and p['locked']=='0' and p['closed']>=p['due']
    num=int(p['flight']['CHFLTN'])-101
    expected=[0,45,90,150,300,None][num]
    assert p.get('minutes')==expected and p['last'][0]==('CANCELED' if num==5 else 'LANDED')
    paid=cap*[0,0,20,50,100,100][num]//100
    assert int(p['paid'])==paid and int(p['returned'])==cap-paid
    messages=s.c.get_transaction(d['attempts'][0]['hash'])['messages']
    expectedTransfers=sorted((p[k],v) for k,v in [('recipient',paid),('sponsor',cap-paid)] if v)
    assert sorted((m['recipient'].lower(),int(m['value'])) for m in messages)==expectedTransfers
    d['transfers']=messages
    mark('checking transfers')
    for i in range(32):
        z=snap(p)
        d['final']=z
        s.save()
        extra=z['sponsor']-d['locked']['sponsor']-(cap-paid)
        if z['recipient']-d['locked']['recipient']==paid and (extra==0 or (i>=4 and extra>0)):
            d['additionalSponsorDelta']=str(extra)
            d['passed']=True
            mark('closed')
            print('PASS',num+101,paid,cap-paid)
            return
        time.sleep(6)
    mark('check transfers in explorer')
    raise RuntimeError('Balance mismatch or delayed transfers')
if __name__=='__main__':
    arg=sys.argv.pop(1)
    fixture=arg in ['101','102','103','104','105','106']
    assert fixture or re.fullmatch('0x[a-f0-9]{40}-demo[a-z0-9]{1,20}',arg)
    s.file=Path(('fs' if fixture else 'job-')+arg+'.json')
    d=s.net=json.loads(s.file.read_text()) if s.file.exists() else dict(address=addr,attempts=[])
    assert d['address']==addr
    if fixture:
        if 'recipient' not in d:
            d['recipient']=s.create_account().address
            s.save()
        s.submit(d.setdefault('cover',{}),'cover',['demo'+arg,d['recipient'],arg],cap)
        arg=d['cover']['sender'].lower()+'-demo'+arg
    if not d.get('passed'):run(arg)
