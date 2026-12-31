"""Independent read-only audit of a LIVE or automated replay settlement."""
import sys,json
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
from studio import net,c,Web3
name=sys.argv[1]
assert name in ('live','auto-replay')
d=json.loads(Path(name+'.json').read_text())
assert d['address']==net['address'] and d['passed']
key=d['key']
p=c.read_contract(address=d['address'],function_name='policy',args=[key])
assert p==d['closed']==d['final']['policy'] and p['state']=='SETTLED'
assert p['mode']==('LIVE' if name=='live' else 'REPLAY')
assert p['initial']==d['locked']['policy']['initial']
def ts(s):return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())-7200
due=ts(p['flight']['CHSTOL'])
if name=='live':assert due-p['opened']>=3600 and p['initial'][0]=='NOT FINAL'
assert p['checked']>=due and len(d['attempts'])>=1
out=dict(address=d['address'],key=key,mode=p['mode'],leadSeconds=due-p['opened'],last=p['last'],transactions=[],deltas={})
for r in [d['cover'],*d['attempts']]:
 tx=c.get_transaction(r['hash'])
 votes=tx['consensus_data']['votes']
 assert tx['lifecycle']['state']=='finalized' and tx['lifecycle']['outcome']=='accepted' and tx['txExecutionResultName']=='FINISHED_WITH_RETURN'
 assert not tx['leader_only'] and votes==r['votes'] and Counter(votes.values())['agree']>len(votes)//2
 out['transactions'].append(dict(method=r['method'],hash=r['hash'],counts=dict(Counter(votes.values()))))
assert len({p['sponsor'],p['recipient'],d['attempts'][-1]['sender'].lower()})==3
for role,amount in [('recipient','paid'),('sponsor','returned')]:
 bal=c.get_balance(Web3.to_checksum_address(p[role]))
 delta=bal-d['locked'][role]
 assert delta==int(p[amount]) and bal==d['final'][role]
 out['deltas'][role]=str(delta)
assert int(p['paid'])+int(p['returned'])==10**16 and p['locked']=='0'
out['contractBalanceAtCheck']=str(c.get_balance(Web3.to_checksum_address(d['address'])))
out['checked']=datetime.now(timezone.utc).isoformat()
Path(name+'-audit.json').write_text(json.dumps(out,indent=2))
print(out)
