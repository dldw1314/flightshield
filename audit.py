"""Read-only verification of saved StudioNet case receipts and balances."""
from studio import net,c,Path,json,Web3
from collections import Counter
from datetime import datetime,timezone

addr=net['address']
audit=dict(address=addr,receipts=[],policies={})
def verify(row):
    tx=c.get_transaction(row['hash'])
    votes=tx['consensus_data']['votes']
    assert tx['lifecycle']['state']=='finalized' and tx['lifecycle']['outcome']=='accepted'
    assert tx['txExecutionResultName']=='FINISHED_WITH_RETURN' and not tx['leader_only']
    assert votes==row['votes'] and Counter(votes.values())['agree']>len(votes)//2
    audit['receipts'].append(dict(method=row['method'],hash=row['hash'],counts=dict(Counter(votes.values())),state=tx['lifecycle'],execution=tx['txExecutionResultName']))
    print(row['method'],audit['receipts'][-1]['counts'],flush=True)
    return tx

assert verify(net['deploy'])['data']['contract_address'].lower()==addr.lower()
for name in ('full','split','zero'):
    d=json.loads(Path(name+'.json').read_text())
    assert d['passed'] and d['address']==addr
    verify(d['cover'])
    verify(d['settle'])
    p=c.read_contract(address=addr,function_name='policy',args=[d['key']])
    assert p==d['final']['policy'] and p['state']=='SETTLED' and p['locked']=='0'
    assert p['mode']=='REPLAY' and p['last']==p['initial'] and p['last'][0]=='LANDED'
    assert d['cover']['sender'].lower()==p['sponsor'] and p['recipient']==d['recipient'].lower()
    assert len({p['sponsor'],p['recipient'],d['settle']['sender'].lower()})==3
    locked=d['locked']
    assert locked['contract']-d['start']['contract']==10**16
    assert int(p['paid'])+int(p['returned'])==10**16
    for party,field in [('recipient','paid'),('sponsor','returned')]:
        bal=c.get_balance(Web3.to_checksum_address(p[party]))
        assert bal==d['final'][party] and bal-locked[party]==int(p[field])
    audit['policies'][name]=p
audit['contract_balance']=c.get_balance(Web3.to_checksum_address(addr))
assert audit['contract_balance']==0
audit['checked']=datetime.now(timezone.utc).isoformat()
Path('audit.json').write_text(json.dumps(audit,indent=2))
