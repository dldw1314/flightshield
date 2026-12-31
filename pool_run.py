import studio as t
from pathlib import Path
import json,time
t.code=Path('FlightPool.py').read_bytes()
t.file=Path('FlightPool.json')
digest=t.hashlib.sha256(t.code).hexdigest()
n=t.net=json.loads(t.file.read_text()) if t.file.exists() else dict(sha256=digest)
assert n['sha256']==digest
t.submit(n.setdefault('deploy',{}),'deploy',[])
def read(method,*args):
 return t.c.read_contract(address=n['address'],function_name=method,args=list(args))
t.submit(n.setdefault('fund',{}),'fund',[],5*10**17)
print(read('pool'))
t.submit(n.setdefault('purchase',{}),'buy',['104',str(int(time.time())//86400)],10**15)
row=n['purchase']
key=row['sender'].lower()+'-'+row['args'][1]+'-104'
p=read('policy',key)
print(p)
time.sleep(max(0,p['due']+6-time.time()))
if p['state']=='LOCKED' or 'settlement' in n:
 t.submit(n.setdefault('settlement',{}),'settle',[key])
p=read('policy',key)
print(p,read('pool'))
assert p['state']=='SETTLED'
n['result']=p
t.save()
