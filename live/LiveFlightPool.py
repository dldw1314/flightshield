# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
from genlayer.types import Address, u256
from genlayer.storage import TreeMap
import json
import re
from datetime import datetime, timezone

CAP = 10**16
PREMIUM = 10**15
RID = "e83f763b-b7d7-479e-b172-ae981ddc6de5"
SOURCE = "https://data.gov.il/api/3/action/datastore_search?resource_id=" + RID
PENDING = ("NOT FINAL", "FINAL", "LANDING", "DELAYED")

def require(ok):
    if not ok:
        raise gl.vm.UserError("Live policy unavailable")

def clock():
    return int(datetime.now(timezone.utc).timestamp())

def local(s):
    require(isinstance(s,str) and re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:00",s))
    d = datetime.fromisoformat(s)
    # Pilot only: TLV winter standard time. No DST transition assumptions.
    require(d.month in (11,12,1,2))
    return int(d.replace(tzinfo=timezone.utc).timestamp()) - 7200

def flight_key(carrier,number,scheduled,origin):
    require(re.fullmatch(r"[A-Z0-9]{2}",carrier) and re.fullmatch(r"[0-9]{1,4}",number)
            and re.fullmatch(r"[A-Z]{3}",origin) and origin!="TLV")
    local(scheduled)
    return dict(CHAORD="A",CHOPER=carrier,CHFLTN=number,CHSTOL=scheduled,CHLOC1=origin)

def source(f):
    q=json.dumps(f,separators=(",",":")).replace("{","%7B").replace("}","%7D").replace('"',"%22").replace(":","%3A").replace(",","%2C")
    return SOURCE+"&filters="+q+"&limit=4"

def normalize(f,payload):
    a=payload["result"]
    if payload["success"] is not True or a["resource_id"]!=RID or a["total"]!=1 or len(a["records"])!=1:
        return ["UNAVAILABLE",""]
    row=a["records"][0]
    if any(row.get(k)!=v for k,v in f.items()):
        return ["UNAVAILABLE",""]
    s=row.get("CHRMINE")
    if s=="CANCELED":
        return [s,""]
    if s in PENDING or s=="LANDED":
        t=row.get("CHPTOL") or ""
        if t:
            local(t)
        if s=="LANDED" and not t:
            return ["UNAVAILABLE",""]
        return [s,t]
    return ["UNAVAILABLE",""]

def observe(f):
    try:
        r=gl.nondet.web.get(source(f),headers={"Accept":"application/json"})
        if r.status!=200:
            return json.dumps(["UNAVAILABLE",""])
        return json.dumps(normalize(f,json.loads(r.body.decode())))
    except Exception:
        return json.dumps(["UNAVAILABLE",""])

def read_flight(f):
    return json.loads(gl.eq_principle.strict_eq(lambda:observe(f)))

def rate(delay):
    if delay==-1 or delay>=240:return 100
    for floor,pct in [(180,75),(120,50),(60,25),(30,10),(15,5)]:
        if delay>=floor:return pct
    return 0

class LiveFlightPool(gl.contract.Contract):
    policies:TreeMap[str,str]
    ids:TreeMap[str,str]
    daily:TreeMap[str,str]
    owner_count:TreeMap[str,str]
    owner_ids:TreeMap[str,str]
    count:str
    funds:str
    reserved:str

    def __init__(self):
        self.count="0"
        self.funds="0"
        self.reserved="0"

    @gl.public.write.payable
    def fund(self)->None:
        require(int(gl.message.value)>0)
        self.funds=str(int(self.funds)+int(gl.message.value))

    @gl.public.view
    def pool(self)->dict:
        return dict(funds=self.funds,reserved=self.reserved,count=self.count)

    @gl.public.write.payable
    def buy_live(self,carrier:str,number:str,scheduled:str,origin:str)->dict:
        now=clock()
        f=flight_key(carrier,number,scheduled,origin)
        due=local(scheduled)
        owner=str(gl.message.sender_address).lower()
        day=str(now//86400)
        prefix=owner+"-"+day
        # One purchase per actual flight identity per wallet; same UTC 3-policy cap as Demo.
        key=owner+"-"+carrier+"-"+number+"-"+scheduled+"-"+origin
        n=int(self.daily.get(prefix,"0"))
        require(now+3600<=due<=now+172800 and key not in self.policies and n<3)
        require(int(gl.message.value)==PREMIUM and int(self.funds)-int(self.reserved)>=CAP)
        s,t=read_flight(f)
        # Do not offer coverage when a delay/cancellation is already known.
        require(s=="NOT FINAL" and (not t or t==scheduled))
        self.daily[prefix]=str(n+1)
        self.funds=str(int(self.funds)+PREMIUM)
        self.reserved=str(int(self.reserved)+CAP)
        p=dict(key=key,mode="LIVE",flight=f,recipient=owner,sponsor=owner,opened=now,
               due=due,expiry=due+172800,state="LOCKED",paid="0",returned="0",
               initial=[s,t],source=source(f),checked=0)
        self.count=str(int(self.count)+1)
        self.ids[self.count]=key
        oi=str(int(self.owner_count.get(owner,"0"))+1)
        self.owner_count[owner]=oi
        self.owner_ids[owner+"-"+oi]=key
        self.policies[key]=json.dumps(p)
        return p

    @gl.public.write
    def settle(self,key:str)->dict:
        require(key in self.policies)
        p=json.loads(self.policies[key])
        now=clock()
        require(p["state"]=="LOCKED" and now>=p["due"])
        paid=0
        if now>=p["expiry"]:
            # Fail closed: no usable final result by the deadline means premium refund.
            p.update(state="REFUNDED",returned=str(PREMIUM),reason="No verified result by expiry")
            paid=PREMIUM
        else:
            require(now>=p.get("checked",0)+900)
            s,t=read_flight(p["flight"])
            p.update(last=[s,t],checked=now)
            delay=None
            if s=="CANCELED":
                delay=-1
            elif s=="LANDED":
                at=local(t)
                secs=at-p["due"]
                if at<=now and -21600<=secs<=86400:
                    delay=max(0,secs//60)
            if delay is None:
                self.policies[key]=json.dumps(p)
                return p
            paid=CAP*rate(delay)//100
            p.update(state="SETTLED",minutes=delay,paid=str(paid))
        self.reserved=str(int(self.reserved)-CAP)
        self.funds=str(int(self.funds)-paid)
        p.update(closed=now)
        self.policies[key]=json.dumps(p)
        if paid:
            gl.chain.Account(Address(p["recipient"])).emit_transfer(u256(paid))
        return p

    @gl.public.view
    def policy(self,key:str)->dict:
        return json.loads(self.policies[key]) if key in self.policies else {}

    @gl.public.view
    def page(self,before:str)->str:
        n=min(int(before) or int(self.count),int(self.count))
        rows=[]
        for i in range(n,max(n-20,0),-1):
            p=json.loads(self.policies[self.ids[str(i)]])
            if p["state"]=="LOCKED":rows.append(p)
        return json.dumps(dict(before=str(max(n-20,0)),rows=rows))

    @gl.public.view
    def owner_page(self,owner:str,before:str)->str:
        owner=owner.lower()
        total=int(self.owner_count.get(owner,"0"))
        n=min(int(before) or total,total)
        rows=[]
        for i in range(n,max(n-20,0),-1):
            rows.append(json.loads(self.policies[self.owner_ids[owner+"-"+str(i)]]))
        return json.dumps(dict(before=str(max(n-20,0)),rows=rows))
