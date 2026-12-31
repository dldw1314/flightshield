"""Local testnet keeper. Only submits for a specified LIVE policy."""
import time,json,sys
from datetime import datetime, timezone
from pathlib import Path
import studio as s
from tlv import query,assess

def timestamp(x):
    return int(datetime.fromisoformat(x).replace(tzinfo=timezone.utc).timestamp())-7200

def watch(path,key,mode='LIVE'):
    addr=s.net['address']
    s.file=path
    log=s.net=json.loads(path.read_text()) if path.exists() else dict(address=addr,key=key,attempts=[])
    assert log['key']==key and log['address']==addr
    def read():
        return s.c.read_contract(address=addr,function_name='policy',args=[key])
    p=read()
    assert p['key']==key and p['mode']==mode
    f=p['flight']
    flight=tuple(f[k] for k in ('CHOPER','CHFLTN','CHSTOL','CHLOC1'))
    due=timestamp(flight[2])
    def mark(state):
        log.update(watcher=state,heartbeat=int(time.time()))
        s.save()
    while True:
        if log['attempts'] and 'hash' in log['attempts'][-1] and 'execution' not in log['attempts'][-1]:
            s.submit(log['attempts'][-1],'settle',[key])
            p=read()
        if p['state']!='LOCKED':
            log['closed']=p
            mark('closed')
            return
        now=int(time.time())
        if now<due+10:
            mark('waiting')
            time.sleep(min(120,due+10-now))
            continue
        p=read()
        if p['state']!='LOCKED':continue
        if now<p['expiry']:
            try:
                rows,meta=query(flight)
                result=assess(rows,flight)
                log['feed']=dict(observed=now,request=meta,rows=rows,result=result)
            except Exception as exc:
                result='UNAVAILABLE'
                log['feed']=dict(observed=now,error=type(exc).__name__)
            print('feed',result,flush=True)
            if type(result)!=int and result!='CANCELED':
                mark('awaiting final data')
                time.sleep(min(180,max(10,p['expiry']-now)))
                continue
        if len(log['attempts'])>=4:
            mark('manual review')
            raise RuntimeError('Attempt limit')
        if not log['attempts'] or log['attempts'][-1].get('hash'):
            log['attempts'].append({})
        mark('submitting')
        s.submit(log['attempts'][-1],'settle',[key])
        p=read()
        if p['state']=='LOCKED':time.sleep(180)

if __name__=='__main__':
    import re
    key=sys.argv.pop(1)
    assert re.fullmatch('0x[a-f0-9]{40}-[a-z0-9]{1,24}',key)
    watch(Path('job-'+key+'.json'),key)
