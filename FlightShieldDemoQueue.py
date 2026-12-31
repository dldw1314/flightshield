# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
from genlayer.types import Address, u256
from genlayer.storage import TreeMap
import json
import re
from datetime import datetime, timezone

CAP=10**16
SCENARIOS={"101":0,"102":45,"103":90,"104":150,"105":300,"106":-1}

class FlightShieldDemoQueue(gl.contract.Contract):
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
    def cover(self,nonce:str,recipient:str,flight:str)->dict:
        sponsor=str(gl.message.sender_address).lower()
        key=sponsor+"-"+nonce
        if (not re.fullmatch("demo2[a-z0-9]{1,19}",nonce) or key in self.policies or
            int(gl.message.value)!=CAP or not re.fullmatch("0x[0-9a-fA-F]{40}",recipient) or
            int(recipient,16)==0 or recipient.lower()==sponsor or flight not in SCENARIOS):
            raise gl.vm.UserError("Invalid demo policy")
        now=int(datetime.now(timezone.utc).timestamp())
        p=dict(key=key,mode="DEMO",flight=dict(CHOPER="FS",CHFLTN=flight,CHLOC1="SIM"),
               sponsor=sponsor,recipient=recipient.lower(),opened=now,due=now+30,
               state="LOCKED",locked=str(CAP),initial=["SIMULATED",""])
        self.count=str(int(self.count)+1)
        self.ids[self.count]=key
        self.policies[key]=json.dumps(p)
        return p

    @gl.public.write
    def settle(self,key:str)->dict:
        if key not in self.policies:
            raise gl.vm.UserError("Unknown demo key")
        p=json.loads(self.policies[key])
        now=int(datetime.now(timezone.utc).timestamp())
        if p["state"]!="LOCKED" or now<p["due"]:
            raise gl.vm.UserError("Already settled or too early")
        delay=SCENARIOS[p["flight"]["CHFLTN"]]
        pct=100 if delay==-1 or delay>=240 else 50 if delay>=120 else 20 if delay>=60 else 0
        paid=CAP*pct//100
        if delay>=0:
            p["minutes"]=delay
        p.update(last=["CANCELED" if delay==-1 else "LANDED",""],closed=now,
                 state="SETTLED",locked="0",paid=str(paid),returned=str(CAP-paid))
        self.policies[key]=json.dumps(p)
        if paid:
            gl.chain.Account(Address(p["recipient"])).emit_transfer(u256(paid))
        if paid<CAP:
            gl.chain.Account(Address(p["sponsor"])).emit_transfer(u256(CAP-paid))
        return p

    @gl.public.view
    def policy(self,key:str)->dict:
        return json.loads(self.policies[key]) if key in self.policies else {}
