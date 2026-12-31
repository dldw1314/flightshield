"""One StudioNet REPLAY run, resumable from recorded hashes."""
import studio as s
import sys,json,time
from pathlib import Path
from web3 import Web3
from datetime import datetime,timezone
from tlv import query
addr=s.net['address']
s.file=Path('auto-replay.json')
log=s.net=json.loads(s.file.read_text()) if s.file.exists() else dict(address=addr,recipient=s.create_account().address,flight=['IZ','596','2026-12-30T03:00:00','HAN'],attempts=[])
assert log['address']==addr
cap=10**16
def balance(x):return s.c.get_balance(Web3.to_checksum_address(x))
def policy():return s.c.read_contract(address=addr,function_name='policy',args=[log['key']])
def snapshot():
    return dict(contract=balance(addr),recipient=balance(log['recipient']),sponsor=balance(log['cover']['sender']),policy=policy())
if 'start' not in log:
    log['start']=dict(contract=balance(addr),recipient=balance(log['recipient']))
    s.save()
s.submit(log.setdefault('cover',{}),'cover',['autoreplay',log['recipient'],*log['flight'],'REPLAY'],cap)
log['key']=log['cover']['sender'].lower()+'-autoreplay'
if 'locked' not in log:
    log['locked']=snapshot()
    s.save()
b=log['locked']
p=b['policy']
due=int(datetime.fromisoformat(log['flight'][2]).replace(tzinfo=timezone.utc).timestamp())-7200
assert int(p['locked'])==cap and p['mode']=='REPLAY' and p['opened']>=due and p['initial'][0]=='LANDED'
assert b['contract']==log['start']['contract']+cap
print('LOCKED',log['key'],due-p['opened'],flush=True)
from keeper import watch
s.a=s.create_account()
s.c=s.create_client(chain=s.studionet,account=s.a)
s.submit.funded=False
watch(s.file,log['key'],'REPLAY')
log=s.net
for i in range(35):
    z=snapshot()
    log['final']=z
    s.save()
    p=z['policy']
    paid=int(p['paid'])
    if z['recipient']-b['recipient']==paid and z['sponsor']-b['sponsor']==cap-paid:break
    time.sleep(7)
else:raise RuntimeError('Inspect balances')
assert log['attempts'] and p['state']=='SETTLED' and paid+int(p['returned'])==cap
assert p['last'][0] in ('CANCELED','LANDED')
if p['last'][0]=='LANDED':
    dt=int(datetime.fromisoformat(p['last'][1]).replace(tzinfo=timezone.utc).timestamp())-7200
    minutes=(dt-due)//60
    assert minutes==p['minutes']
    assert paid==cap*(100 if minutes>=240 else 50 if minutes>=120 else 20 if minutes>=60 else 0)//100
else:assert paid==cap
log['passed']=True
s.save()
print('REPLAY verified',p['last'],paid,p['returned'])
