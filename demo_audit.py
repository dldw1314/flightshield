import json
from pathlib import Path
from collections import Counter
import demo_studio as s
from web3 import Web3
from concurrent.futures import ThreadPoolExecutor
def check(row,c):
    tx=c.get_transaction(row['hash'])
    v=tx['consensus_data']['votes']
    assert tx['lifecycle']['state']=='finalized' and tx['lifecycle']['outcome']=='accepted' and tx['txExecutionResultName']=='FINISHED_WITH_RETURN'
    assert not tx['leader_only'] and row['votes']==v and Counter(v.values())['agree']>len(v)//2
    return dict(Counter(v.values()))
def verify(n):
    c=s.create_client(chain=s.studionet,account=s.create_account())
    d=json.loads(Path('fs'+str(n)+'.json').read_text())
    assert d['address']==s.net['address']
    cover=d['cover']
    settle=d['attempts'][0]
    votes=[check(t,c) for t in [cover,settle]]
    p=c.read_contract(address=d['address'],function_name='policy',args=[d['key']])
    assert p==d['final']['policy'] and p['flight']['CHFLTN']==str(n) and p['mode']=='DEMO'
    assert p['sponsor']==cover['sender'].lower() and p['recipient']==d['recipient'].lower()
    assert len({p['sponsor'],p['recipient'],settle['sender'].lower()})==3
    assert p['state']=='SETTLED' and p['locked']=='0' and int(p['paid'])==[0,0,20,50,100,100][n-101]*10**14 and int(p['paid'])+int(p['returned'])==10**16
    assert int(c.get_transaction(cover['hash'])['fees']['userValue'])==10**16
    messages=c.get_transaction(settle['hash'])['messages']
    assert sorted((m['recipient'].lower(),int(m['value'])) for m in messages)==sorted((p[r],int(p[f])) for r,f in [('recipient','paid'),('sponsor','returned')] if int(p[f]))
    extra={}
    for role,field in [('sponsor','returned'),('recipient','paid')]:
        bal=c.get_balance(Web3.to_checksum_address(p[role]))
        delta=bal-d['locked'][role]-int(p[field])
        assert delta==0 or (role=='sponsor' and 0<delta<=int(c.get_transaction(cover['hash'])['fees']['deposit']))
        extra[role]=str(delta)
    print(n,votes,p['paid'],p['returned'],flush=True)
    return dict(cover=cover['hash'],settle=settle['hash'],key=d['key'],additionalBalanceDelta=extra,transfers=messages,votes=votes,paid=p['paid'],returned=p['returned'])
if __name__=='__main__':
    print('deployment',check(s.net['deploy'],s.c))
    with ThreadPoolExecutor(3) as pool:
        reports=dict(zip(range(101,107),pool.map(verify,range(101,107))))
    assert s.c.get_balance(Web3.to_checksum_address(s.net['address']))==0
    Path('demo-results.json').write_text(json.dumps(reports,indent=2))

