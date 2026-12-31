import unittest,json
from pathlib import Path
from types import SimpleNamespace as NS
from datetime import datetime,timezone
def identity(fn):return fn
identity.payable=identity
class Clock:
    fromisoformat=datetime.fromisoformat
    current=0
    @classmethod
    def now(cls,tz):return datetime.fromtimestamp(cls.current,tz)
class Test(unittest.TestCase):
    def setUp(self):
        self.sent=[]
        self.wire=json.loads(Path('tlv-20261230-140856.json').read_text())['checks'][0]
        self.rows=self.wire['rows']
        def get(url,headers):
            return NS(status=200,body=json.dumps(dict(success=True,result=dict(resource_id=e['RID'],total=len(self.rows),records=self.rows))).encode())
        gl=NS(contract=NS(Contract=object),message=NS(sender_address='0x'+'1'*40,value=10**16),
              public=NS(write=identity,view=identity),eq_principle=NS(strict_eq=lambda fn:fn()),vm=NS(UserError=ValueError),
              chain=NS(Account=lambda x:NS(emit_transfer=lambda v:self.sent.append((x,v)))),nondet=NS(web=NS(get=get)))
        e=dict(gl=gl,Address=str,u256=int,TreeMap=dict)
        exec('\n'.join(l for l in Path('FlightShield.py').read_text().splitlines() if 'import genlayer' not in l and not l.startswith('from genlayer')),e)
        e['datetime']=Clock
        self.e=e
        self.c=e['FlightShield']()
        self.c.policies={}
        self.args=['t','0x'+'2'*40,*self.wire['key'],'REPLAY']
        Clock.current=e['local'](self.args[4])+36000
    def test_payout(self):
        p=self.c.cover(*self.args)
        self.assertEqual(p['source'],self.wire['request']['url'])
        self.assertRaises(ValueError,self.c.cover,*self.args)
        self.assertEqual(self.c.settle(p['key'])['minutes'],302)
        self.assertRaises(ValueError,self.c.settle,p['key'])
        self.assertEqual(self.sent,[(self.args[1],10**16)])
    def test_missing_expiry(self):
        p=self.c.cover(*self.args)
        self.rows=[]
        self.assertEqual(self.c.settle(p['key'])['state'],'LOCKED')
        self.assertFalse(self.sent)
        Clock.current=p['expiry']
        self.assertEqual(self.c.settle(p['key'])['state'],'EXPIRED')
        self.assertEqual(self.sent,[(p['sponsor'],10**16)])
    def test_cancel(self):
        self.rows[0]['CHRMINE']='CANCELED'
        self.assertEqual(self.c.settle(self.c.cover(*self.args)['key'])['paid'],str(10**16))
    def test_live(self):
        self.args[-1]='LIVE'
        self.assertRaises(ValueError,self.c.cover,*self.args)
        Clock.current-=43200
        self.assertRaises(ValueError,self.c.cover,*self.args)
        self.rows[0].update(CHRMINE='NOT FINAL',CHPTOL=self.args[4])
        key=self.c.cover(*self.args)['key']
        self.assertRaises(ValueError,self.c.settle,key)
        Clock.current+=14400
        self.assertEqual(self.c.settle(key)['state'],'LOCKED')
        self.rows[0].update(CHRMINE='LANDED',CHPTOL='2026-12-30T05:00:00')
        self.assertEqual(self.c.settle(key)['paid'],str(5*10**15))
        self.assertEqual(sum(v for _,v in self.sent),10**16)
    def test_guards(self):
        for idx,v in [(2,'XX'),(3,'123'),(4,'2026-12-30T03:01:00'),(5,'ABC'),(6,'LIVE')]:
            args=self.args.copy()
            args[idx]=v
            self.assertRaises(ValueError,self.c.cover,*args)
        self.e['gl'].message.value=0
        self.assertRaises(ValueError,self.c.cover,*self.args)
    def test_rates(self):
        self.assertEqual([self.e['rate'](x) for x in [-1,59,60,119,120,239,240]],[0,0,20,20,50,50,100])
if __name__=='__main__':unittest.main()
