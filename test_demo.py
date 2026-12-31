import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from datetime import datetime,timezone
class Clock:
    t=100000
    @classmethod
    def now(cls,tz):return datetime.fromtimestamp(cls.t,tz)
def deco(f):return f
deco.payable=deco
class Demo(unittest.TestCase):
    def setUp(self):
        self.sent=[]
        self.msg=NS(sender_address='0x'+'1'*40,value=10**16)
        g=NS(contract=NS(Contract=object),public=NS(write=deco,view=deco),message=self.msg,vm=NS(UserError=ValueError),chain=NS(Account=lambda a:NS(emit_transfer=lambda v:self.sent.append((a,v)))))
        e=dict(gl=g,Address=str,u256=int,TreeMap=dict)
        exec('\n'.join(l for l in Path('FlightShieldDemo.py').read_text().splitlines() if 'import genlayer' not in l and not l.startswith('from genlayer')),e)
        e['datetime']=Clock
        self.c=e['FlightShieldDemo']()
        self.c.policies={}
        self.rec='0x'+'2'*40
    def test_all(self):
        for n,pct in enumerate([0,0,20,50,100,100],101):
            self.sent.clear()
            args=['demo'+str(n),self.rec,str(n)]
            k=self.c.cover(*args)['key']
            self.assertRaises(ValueError,self.c.cover,*args)
            Clock.t+=29
            self.assertRaises(ValueError,self.c.settle,k)
            Clock.t+=1
            r=self.c.settle(k)
            self.assertEqual(int(r['paid']),pct*10**14)
            self.assertEqual(sum(v for a,v in self.sent),10**16)
            self.assertEqual(sum(v for a,v in self.sent if a==self.rec),pct*10**14)
            self.assertRaises(ValueError,self.c.settle,k)
    def test_invalid(self):
        for a in [self.msg.sender_address,'','0x'+'0'*40]:
            self.assertRaises(ValueError,self.c.cover,'demo1',a,'101')
        self.assertRaises(ValueError,self.c.cover,'demo1',self.rec,'107')
        self.assertRaises(ValueError,self.c.cover,'live1',self.rec,'101')
        self.msg.value=0
        self.assertRaises(ValueError,self.c.cover,'demo1',self.rec,'101')
