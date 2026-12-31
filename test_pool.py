import json,unittest
from pathlib import Path
from types import SimpleNamespace as NS

def model():
    text=Path('FlightPool.py').read_text()
    transfers=[]
    def deco(f):return f
    deco.payable=deco
    gl=NS(contract=NS(Contract=object),message=NS(value=10**15,sender_address='0x'+'a'*40),
          public=NS(view=deco,write=deco),vm=NS(UserError=ValueError),
          chain=NS(Account=lambda a:NS(emit_transfer=lambda v:transfers.append((a,v)))),
          eq_principle=NS(strict_eq=lambda f:f()))
    env=dict(gl=gl,Address=str,u256=int,TreeMap=dict)
    exec(text[text.index('import json'):],env)
    p=env['FlightPool']()
    p.policies,p.ids,p.daily={},{},{}
    p.funds=str(10**17)
    env['clock']=lambda:1798683449
    return p,env,transfers

class Tests(unittest.TestCase):
    def setUp(self):
        self.p,self.e,self.sent=model()
        self.day=str(self.e['clock']()//86400)
    def test_limits(self):
        p=self.p
        p.buy('101',self.day)
        self.assertRaises(ValueError,p.buy,'101',self.day)
        p.buy('102',self.day)
        p.buy('103',self.day)
        self.assertRaises(ValueError,p.buy,'104',self.day)
        self.assertEqual(int(p.reserved),3*10**16)
    def test_solvency(self):
        self.p.funds='0'
        self.assertRaises(ValueError,self.p.buy,'101',self.day)
    def test_payment(self):
        self.e['gl'].message.value=0
        self.assertRaises(ValueError,self.p.buy,'101',self.day)
    def test_expire(self):
        p=self.p.buy('101',self.day)
        self.assertRaises(ValueError,self.p.settle,p['key'])
        self.e['clock']=lambda:p['due']+172800
        self.assertEqual(self.p.settle(p['key'])['state'],'REFUNDED')
        self.assertEqual(self.sent,[(p['recipient'],10**15)])
    def test_rate(self):
        for m,r in [(0,0),(14,0),(15,5),(29,5),(30,10),(59,10),(60,25),(119,25),(120,50),(179,50),(180,75),(239,75),(240,100),(999,100),(-1,100)]:
            self.assertEqual(self.e['rate'](m),r)
    def test_draws(self):
        for roll,expected in [(0,0),(40,5),(55,10),(70,25),(82,50),(90,75),(95,100),(98,100)]:
            pool,e,sent=model()
            p=pool.buy('101',self.day)
            e['clock']=lambda:p['due']
            e['observation']=lambda n:''
            self.assertRaises(ValueError,pool.settle,p['key'])
            e['observation']=lambda n:format((roll-101*37)%100,'012x')+'0'*52
            e['gl'].message.sender_address='0x'+'b'*40
            r=pool.settle(p['key'])
            self.assertEqual(int(r['paid']),expected*10**14)
            self.assertEqual(sent,[(p['recipient'],int(r['paid']))] if expected else [])
            self.assertEqual(pool.reserved,'0')
            self.assertRaises(ValueError,pool.settle,p['key'])
