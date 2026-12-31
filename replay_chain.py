import studio as s
from pathlib import Path
import json,sys,time
from web3 import Web3
cases={'full':('IZ','596','2026-12-30T03:00:00','HAN',302,100),
       'split':('WZ','015','2026-12-29T22:35:00','ZIA',98,20),
       'zero':('LY','2372','2026-12-30T15:40:00','BER',9,0)}
name=sys.argv.pop(1)
carrier,num,scheduled,origin,minutes,pct=cases[name]
addr=s.net['address']
s.file=Path(name+'.json')
if s.file.exists():
    s.net=json.loads(s.file.read_text())
    assert s.net['address']==addr
else:s.net=dict(address=addr,recipient=s.create_account().address)
log=s.net
cap=10**16
def balance(x):return s.c.get_balance(Web3.to_checksum_address(x))
def snapshot():
    return dict(contract=balance(addr),recipient=balance(log['recipient']),sponsor=balance(log['cover']['sender']),policy=s.c.read_contract(address=addr,function_name='policy',args=[log['key']]))
if 'start' not in log:
    log['start']=dict(contract=balance(addr),recipient=balance(log['recipient']))
    s.save()
s.submit(log.setdefault('cover',{}),'cover',[name,log['recipient'],carrier,num,scheduled,origin,'REPLAY'],cap)
log['key']=log['cover']['sender'].lower()+'-'+name
if 'locked' not in log:
    log['locked']=snapshot()
    s.save()
b=log['locked']
print('locked',b['contract'],b['policy'].get('initial'))
assert int(b['policy']['locked'])==cap and b['contract']==log['start']['contract']+cap
if 'hash' not in log.get('settle',{}):
    s.a=s.create_account()
    s.c=s.create_client(chain=s.studionet,account=s.a)
    s.submit.funded=False
s.submit(log.setdefault('settle',{}),'settle',[log['key']])
for i in range(12):
    z=snapshot()
    log['final']=z
    s.save()
    if z['contract']==b['contract']-cap and z['recipient']-b['recipient']==cap*pct//100 and z['sponsor']-b['sponsor']==cap*(100-pct)//100:break
    print('waiting',z['contract'],z['recipient']-b['recipient'],z['sponsor']-b['sponsor'])
    time.sleep(5)
else:raise RuntimeError('Inspect balances')
p=z['policy']
assert p['minutes']==minutes and p['state']=='SETTLED' and int(p['paid'])==cap*pct//100 and int(p['locked'])==0
log['passed']=True
s.save()
print('PASS',name,p['minutes'],p['paid'],p['returned'])
