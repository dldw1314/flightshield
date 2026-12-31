# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
from genlayer.types import Address, u256
from genlayer.storage import TreeMap
import json
import re
from datetime import datetime, timezone

CAP=10**16
PREMIUM=10**15
GENESIS=1595431050

def rate(delay):
    if delay==-1 or delay>=240:return 100
    for floor,pct in [(180,75),(120,50),(60,25),(30,10),(15,5)]:
        if delay>=floor:return pct
    return 0

def observation(round_id):
    r=gl.nondet.web.get("https://api.drand.sh/public/"+str(round_id))
    if r.status!=200:return ""
    d=json.loads(r.body.decode())
    seed=d.get("randomness","")
    if d.get("round")!=round_id or not re.fullmatch("[0-9a-f]{64}",seed):return ""
    return seed

def require(ok):
    if not ok:raise gl.vm.UserError("Policy unavailable")

def clock():
    return int(datetime.now(timezone.utc).timestamp())

class FlightPool(gl.contract.Contract):
    policies: TreeMap[str,str]
    ids: TreeMap[str,str]
    daily: TreeMap[str,str]
    count: str
    funds: str
    reserved: str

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
    def buy(self,flight:str,day:str)->dict:
        now=clock()
        owner=str(gl.message.sender_address).lower()
        require(day==str(now//86400) and flight in ("101","102","103","104","105","106"))
        prefix=owner+"-"+day
        key=prefix+"-"+flight
        n=int(self.daily.get(prefix,"0"))
        require(n<3 and key not in self.policies and int(gl.message.value)==PREMIUM)
        require(int(self.funds)-int(self.reserved)>=CAP)
        self.daily[prefix]=str(n+1)
        self.funds=str(int(self.funds)+PREMIUM)
        self.reserved=str(int(self.reserved)+CAP)
        rnd=(now+60-GENESIS+29)//30+1
        p=dict(key=key,mode="DEMO",flight=flight,recipient=owner,sponsor=owner,opened=now,
               due=GENESIS+(rnd-1)*30,round=rnd,state="LOCKED",returned="0")
        self.count=str(int(self.count)+1)
        self.ids[self.count]=key
        self.policies[key]=json.dumps(p)
        return p

    @gl.public.write
    def settle(self,key:str)->dict:
        require(key in self.policies)
        p=json.loads(self.policies[key])
        now=clock()
        require(p["state"]=="LOCKED" and now>=p["due"])
        if now>=p["due"]+172800:
            paid=PREMIUM
            p.update(state="REFUNDED")
        else:
            rnd=p["round"]
            seed=gl.eq_principle.strict_eq(lambda: observation(rnd))
            require(bool(seed))
            roll=(int(seed[:12],16)+int(p["flight"])*37)%100
            delay=next(d for end,d in [(40,0),(55,20),(70,45),(82,90),(90,150),(95,210),(98,270),(100,-1)] if roll<end)
            paid=CAP*rate(delay)//100
            p.update(state="SETTLED",minutes=delay,seed=seed)
        self.reserved=str(int(self.reserved)-CAP)
        self.funds=str(int(self.funds)-paid)
        p.update(closed=now,paid=str(paid))
        self.policies[key]=json.dumps(p)
        if paid:gl.chain.Account(Address(p["recipient"])).emit_transfer(u256(paid))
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
