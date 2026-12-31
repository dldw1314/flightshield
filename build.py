import csv,io,json,zipfile
from pathlib import Path

URL="https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2025_1.zip"
fields="FlightDate Reporting_Airline Flight_Number_Reporting_Airline Origin Dest CRSDepTime CRSArrTime ArrTime ArrDelay Cancelled Diverted".split()
def minute(s):
    if len(s)!=4 or not s.isdigit() or int(s)>2400 or int(s[2:])>=60: raise ValueError
    return int(s[:2])*60+int(s[2:])
def decide(r):
    if r['Cancelled']=='1.00' and r['Diverted']=='0.00' and not r['ArrTime'] and not r['ArrDelay']:return 'Full'
    if r['Cancelled']!='0.00' or r['Diverted']!='0.00':return 'Review'
    try:
        d=int(r['ArrDelay'].removesuffix('.00'))
        if (minute(r['ArrTime'])-minute(r['CRSArrTime'])-d)%1440:return 'Review'
    except (ValueError,KeyError):return 'Review'
    return 'Full' if d>=240 else 'Half' if d>=120 else 'Fifth' if d>=60 else 'None'
def build():
    cases={}
    with zipfile.ZipFile('sample.zip') as z:
        rows=csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]),encoding='latin1'))
        for i,row in enumerate(rows,2):
            r={k:row[k] for k in fields}
            d=r['ArrDelay']
            if r['Cancelled']=='1.00':tag='Cancelled'
            elif r['Diverted']=='1.00':tag='Diverted'
            elif d=='119.00':tag='Just below'
            elif d=='120.00':tag='Exact cutoff'
            elif d and float(d)>120 and r['ArrTime']<r['CRSArrTime']:tag='After midnight'
            elif d and float(d)<0:tag='Early arrival'
            else:continue
            cases.setdefault(tag,dict(**r,line=i,status=decide(r)))
            if len(cases)==6:break
    assert len(cases)==6
    print([(k,v['line'],v['ArrDelay'],v['status']) for k,v in cases.items()])
    Path('cases.json').write_text(json.dumps(cases,indent=2))
    render()

def render():
    cases=json.loads(Path('cases.json').read_text())
    address=json.loads(Path('FlightShieldQueue.json').read_text())['address']
    proofs=[]
    for name in ('auto-replay','split','zero'):
        path=Path(name+'.json')
        if not path.exists():continue
        d=json.loads(path.read_text())
        if not d.get('passed'):continue
        assert d['address']==json.loads(Path('network.json').read_text())['address']
        p=d['final']['policy']
        f=p['flight']
        a,b=f['CHSTOL'],p['last'][1]
        proofs.append(dict(flight=f['CHOPER']+' '+f['CHFLTN'],date=a[:10],scheduled=a[11:16],actual=b[11:16],
                           next=b[:10]>a[:10],minutes=p['minutes'],title=str(p['minutes'])+' min delay',
                           origin=f['CHLOC1'],to='TLV',paid=int(p['paid'])/10**18,deposit=d['cover']['hash'],tx=(d['attempts'][-1] if 'attempts' in d else d['settle'])['hash'],automatic='attempts' in d))
    page=Path('template.html').read_text(encoding='utf-8-sig').replace('CONTRACT_HERE',address).replace('SOURCE_URL',URL)
    for k,v in [('DATA_HERE',cases),('PROOF_HERE',proofs)]:
        page=page.replace(k,json.dumps(v).replace('<',chr(92)+'u003c'))
    Path('archived-report.html').write_text(page,encoding='utf8')
if __name__=='__main__':build()

