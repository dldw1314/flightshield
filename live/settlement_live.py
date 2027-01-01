"""Permissionless Live pilot keeper. Dry-run by default, StudioNet only."""
import argparse,hashlib,json,time
from run_live import DEPLOY,CODE,load,sdk,write,receipt,final_airport_result

def pending(read):
    cursor='0'
    while True:
        page=json.loads(read('page',[cursor]))
        yield from page['rows']
        next_cursor=str(page['before'])
        if next_cursor=='0':return
        if int(next_cursor)<0 or cursor!='0' and int(next_cursor)>=int(cursor):
            raise RuntimeError('Invalid cursor')
        cursor=next_cursor

def eligible(p,now):
    return p.get('mode')=='LIVE' and p.get('state')=='LOCKED' and now>=int(p['due']) and (
        now>=int(p['expiry']) or now>=int(p.get('checked',0))+900)

def main(submit=False):
    dep=load(DEPLOY)
    assert dep['network']=='StudioNet' and dep['sha256']==hashlib.sha256(CODE.read_bytes()).hexdigest()
    account,c=sdk();addr=dep['address']
    def read(method,args):return c.read_contract(address=addr,function_name=method,args=args)
    now=int(time.time()); rows=sorted((p for p in pending(read) if eligible(p,now)),key=lambda p:p['due'])
    print(len(rows),'due live policies')
    funded=False;sent=0;failed=False
    for p in rows:
        if sent>=3:break
        key=p['key']
        try:
            if not final_airport_result(p,int(time.time())):print('Pending airport result',key);continue
            print('Ready',key)
            if not submit:continue
            if not funded:
                c.fund_account(account.address,10**18);funded=True
            current=read('policy',[key])
            if not eligible(current,int(time.time())):continue
            h=write(c,addr,'settle',[key]);sent+=1
            print('Submitted',h,flush=True)
            r=receipt(c,h);out=read('policy',[key])
            if out['state']!='LOCKED':
                amt=int(out['paid'])+int(out['returned'])
                msgs=[(m['recipient'].lower(),int(m['value'])) for m in (r['messages'] or [])]
                assert msgs==([(out['recipient'],amt)] if amt else [])
            print('Result',out['state'],out.get('minutes'),out['paid'],out['returned'],h,flush=True)
        except Exception as exc:
            print('Check failed',key,type(exc).__name__,str(exc)[:200],flush=True);failed=True
    return int(failed)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--submit',action='store_true');args=a.parse_args()
    raise SystemExit(main(args.submit))
