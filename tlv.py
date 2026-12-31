"""Read-only TLV arrival probe. Local clock differences only, never settle funds."""
import json, collections
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request,urlopen
ROOT='https://data.gov.il/api/3/action/'
RID='e83f763b-b7d7-479e-b172-ae981ddc6de5'
FIELDS=('CHOPER','CHFLTN','CHSTOL','CHLOC1')
def get(path):
    url=ROOT+path
    with urlopen(Request(url,headers={'Origin':'https://dldw1314.github.io'}),timeout=15) as r:
        data=json.load(r)
        if data['success'] is not True:raise ValueError('API failure')
        return data['result'],dict(url=url,date=r.headers.get('Date'),cors=r.headers.get('Access-Control-Allow-Origin'))
def query(key=None):
    filters=dict(CHAORD='A')
    if key:filters.update(dict(zip(FIELDS,key,strict=True)))
    data,meta=get('datastore_search?resource_id='+RID+'&'+urlencode(dict(filters=json.dumps(filters,separators=(',',':')),limit=4 if key else 3000)))
    if data['resource_id']!=RID or data['total']!=len(data['records']):raise ValueError('Incomplete response')
    return data['records'],meta
def assess(rows,key):
    if len(rows)!=1:return 'REVIEW'
    r=rows[0]
    if r.get('CHAORD')!='A' or tuple(r.get(k) for k in FIELDS)!=key:return 'REVIEW'
    status=r.get('CHRMINE')
    if status=='CANCELED':return 'CANCELED'
    if status in ('DELAYED','LANDING','NOT FINAL','FINAL'):return 'PENDING'
    if status!='LANDED':return 'REVIEW'
    try:
        a,b=[datetime.strptime(r[f],'%Y-%m-%dT%H:%M:%S') for f in ('CHSTOL','CHPTOL')]
    except (ValueError,TypeError,KeyError):return 'REVIEW'
    if a.second or b.second or a.month in (3,10) or b.month in (3,10):return 'REVIEW'
    seconds=(b-a).total_seconds()
    return int(seconds//60) if -21600<=seconds<=86400 else 'REVIEW'
if __name__=='__main__':
    meta,_=get('resource_show?id='+RID)
    rows,info=query()
    counts=collections.Counter(r['CHRMINE'] for r in rows)
    print(len(rows),counts,meta['last_modified'],flush=True)
    report=dict(fetched=datetime.now(timezone.utc).isoformat(),modified=meta['last_modified'],counts=counts,request=info,checks=[])
    for key in [('IZ','596','2026-12-30T03:00:00','HAN'),('WZ','015','2026-12-29T22:35:00','ZIA'),('H4','235','2026-12-30T13:00:00','OTP'),('A4','3025','2026-12-30T17:40:00','KRR'),('IZ','596','2026-12-30T03:01:00','HAN')]:
        subset,req=query(key)
        result=assess(subset,key)
        print(key,len(subset),result,req['cors'],flush=True)
        report['checks'].append(dict(key=key,rows=subset,request=req,result=result))
    Path('tlv-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'.json').write_text(json.dumps(report,indent=2))
