# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
from genlayer.types import Address, u256
from genlayer.storage import TreeMap
import json
import re
from datetime import datetime, timezone

RID="e83f763b-b7d7-479e-b172-ae981ddc6de5"
CAP=10**16

def require(ok):
    if not ok:
        raise gl.vm.UserError("Invalid flight, funding or policy state")

def local(s):
    require(re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:00",s))
    d=datetime.fromisoformat(s)
    # Conservative seasonal scope, no DST transition months.
    require(d.month in (11,12,1,2))
    return int(d.replace(tzinfo=timezone.utc).timestamp())-7200

def source(f):
    q=json.dumps(f,separators=(",",":")).replace("{","%7B").replace("}","%7D").replace('"',"%22").replace(":","%3A").replace(",","%2C")
    return "https://data.gov.il/api/3/action/datastore_search?resource_id="+RID+"&filters="+q+"&limit=4"

def observe(f):
    try:
        r=gl.nondet.web.get(source(f),headers={"Accept":"application/json"})
        if r.status!=200:
            return '["UNAVAILABLE",""]'
        d=json.loads(r.body.decode())
        a=d["result"]
        if d["success"] is not True or a["resource_id"]!=RID or a["total"]!=1 or len(a["records"])!=1:
            return '["NO_UNIQUE_MATCH",""]'
        row=a["records"][0]
        if any(row[k]!=v for k,v in f.items()):
            return '["MISMATCH",""]'
        status=row["CHRMINE"]
        if status not in ("LANDED","CANCELED","FINAL","NOT FINAL","LANDING","DELAYED"):
            return '["UNKNOWN",""]'
        t=row.get("CHPTOL") or ""
        if status=="LANDED" or t:
            local(t)
        return json.dumps([status,t])
    except Exception:
        return '["UNAVAILABLE",""]'

def read(f):
    return json.loads(gl.eq_principle.strict_eq(lambda: observe(f)))

def rate(minutes):
    return 100 if minutes>=240 else 50 if minutes>=120 else 20 if minutes>=60 else 0

class FlightShieldQueue(gl.contract.Contract):
    policies: TreeMap[str,str]
    ids: TreeMap[str,str]
    count: str

    def __init__(self):
        self.count="0"

    @gl.public.view
    def page(self,before:str)->str:
        n=min(int(before) or int(self.count),int(self.count))
        rows=[]
        for i in range(n,max(n-20,0),-1):
            p=json.loads(self.policies[self.ids[str(i)]])
            if p["state"]=="LOCKED":
                rows.append(p)
        return json.dumps(dict(before=str(max(n-20,0)),rows=rows))

    @gl.public.write.payable
    def cover(self,nonce:str,recipient:str,carrier:str,number:str,scheduled:str,origin:str,mode:str)->dict:
        sponsor=str(gl.message.sender_address).lower()
        key=sponsor+"-"+nonce
        require(key not in self.policies and re.fullmatch("live2[a-z0-9]{1,19}",nonce) and int(gl.message.value)==CAP)
        require(re.fullmatch("0x[0-9a-fA-F]{40}",recipient) and int(recipient,16)>0 and recipient.lower()!=sponsor)
        require(re.fullmatch("[A-Z0-9]{2}",carrier) and re.fullmatch("[0-9]{1,4}",number) and re.fullmatch("[A-Z]{3}",origin) and origin!="TLV")
        f=dict(CHAORD="A",CHOPER=carrier,CHFLTN=number,CHSTOL=scheduled,CHLOC1=origin)
        now=int(datetime.now(timezone.utc).timestamp())
        due=local(scheduled)
        require((mode=="LIVE" and due>=now+3600) or (mode=="REPLAY" and now>=due and now-due<86400))
        status,t=read(f)
        if mode=="LIVE":
            require(status=="NOT FINAL" and (not t or t==scheduled))
        else:
            require(status in ("LANDED","CANCELED"))
        p=dict(key=key,flight=f,mode=mode,sponsor=sponsor,recipient=recipient.lower(),opened=now,
               initial=[status,t],state="LOCKED",locked=str(CAP),expiry=max(now,due)+43200,source=source(f))
        self.count=str(int(self.count)+1)
        self.ids[self.count]=key
        self.policies[key]=json.dumps(p)
        return p

    @gl.public.write
    def settle(self,key:str)->dict:
        require(key in self.policies)
        p=json.loads(self.policies[key])
        require(p["state"]=="LOCKED")
        now=int(datetime.now(timezone.utc).timestamp())
        due=local(p["flight"]["CHSTOL"])
        require(now>=due)
        pct=0
        if now>=p["expiry"]:
            p["state"]="EXPIRED"
        else:
            s,t=read(p["flight"])
            p.update(last=[s,t],checked=now)
            if s=="CANCELED":
                pct=100
            elif s=="LANDED" and local(t)<=now and -21600<=local(t)-due<=86400:
                p["minutes"]=(local(t)-due)//60
                pct=rate(p["minutes"])
            else:
                self.policies[key]=json.dumps(p)
                return p
            p["state"]="SETTLED"
        paid=CAP*pct//100
        p.update(locked="0",paid=str(paid),returned=str(CAP-paid),closed=now)
        self.policies[key]=json.dumps(p)
        if paid:
            gl.chain.Account(Address(p["recipient"])).emit_transfer(u256(paid))
        if paid<CAP:
            gl.chain.Account(Address(p["sponsor"])).emit_transfer(u256(CAP-paid))
        return p

    @gl.public.view
    def policy(self,key:str)->dict:
        return json.loads(self.policies[key]) if key in self.policies else {}
