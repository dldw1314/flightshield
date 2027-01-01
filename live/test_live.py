import json,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from datetime import datetime,timezone
SRC=Path(__file__).with_name('LiveFlightPool.py')
SCHEDULED='2027-01-01T20:00:00'
DUE=int(datetime.fromisoformat(SCHEDULED).replace(tzinfo=timezone.utc).timestamp())-7200
BUYER='0x'+'a'*40
SETTLER='0x'+'b'*40
def model():
    sent=[]
    def deco(f):return f
    deco.payable=deco
    gl=NS(contract=NS(Contract=object),message=NS(value=10**15,sender_address=BUYER),
          public=NS(view=deco,write=deco),vm=NS(UserError=ValueError),
          chain=NS(Account=lambda a:NS(emit_transfer=lambda v:sent.append((a,v)))),
          eq_principle=NS(strict_eq=lambda f:f()))
    e=dict(gl=gl,Address=str,u256=int,TreeMap=dict)
    text=SRC.read_text()
    exec(text[text.index('import json'):],e)
    p=e['LiveFlightPool']()
    p.policies,p.ids,p.daily,p.owner_count,p.owner_ids={},{},{},{},{}
    p.funds=str(10**17)
    e['clock']=lambda:DUE-3601
    e['read_flight']=lambda f:['NOT FINAL',SCHEDULED]
    return p,e,sent
class Live(unittest.TestCase):
    def setUp(self):self.p,self.e,self.sent=model()
    def buy(self,n='101',scheduled=SCHEDULED):return self.p.buy_live('AZ',n,scheduled,'FCO')
    def test_buy_and_same_wallet_payout(self):
        p=self.buy()
        self.assertEqual(p['recipient'],BUYER)
        self.assertEqual(self.p.reserved,str(10**16))
        self.assertRaises(ValueError,self.buy)
        self.assertRaises(ValueError,self.p.settle,p['key'])
        self.e['clock']=lambda:DUE+1200
        self.e['read_flight']=lambda f:['LANDED','2027-01-01T20:20:00']
        self.e['gl'].message.sender_address=SETTLER
        out=self.p.settle(p['key'])
        self.assertEqual((out['state'],out['minutes'],out['paid']),('SETTLED',20,str(5*10**14)))
        self.assertEqual(self.sent,[(BUYER,5*10**14)])
        self.assertEqual(self.p.reserved,'0')
        self.assertEqual(self.p.funds,str(10**17+10**15-5*10**14))
        self.assertRaises(ValueError,self.p.settle,p['key'])
    def test_on_time_zero_payout(self):
        p=self.buy();self.e['clock']=lambda:DUE+6
        self.e['read_flight']=lambda f:['LANDED',SCHEDULED]
        out=self.p.settle(p['key'])
        self.assertEqual((out['state'],out['paid'],self.p.reserved),('SETTLED','0','0'))
        self.assertEqual(self.sent,[])
    def test_canceled(self):
        p=self.buy();self.e['clock']=lambda:DUE+6
        self.e['read_flight']=lambda f:['CANCELED','']
        self.assertEqual(self.p.settle(p['key'])['paid'],str(10**16))
    def test_unavailable_pending_and_expiry(self):
        p=self.buy();self.e['clock']=lambda:DUE+10
        self.e['read_flight']=lambda f:['UNAVAILABLE','']
        self.assertEqual(self.p.settle(p['key'])['state'],'LOCKED')
        self.assertEqual(self.p.reserved,str(10**16))
        self.assertRaises(ValueError,self.p.settle,p['key'])
        self.e['clock']=lambda:p['expiry']
        out=self.p.settle(p['key'])
        self.assertEqual((out['state'],out['paid'],out['returned']),('REFUNDED','0',str(10**15)))
        self.assertEqual(self.sent,[(BUYER,10**15)])
    def test_sales_cutoff_and_bad_source(self):
        self.e['clock']=lambda:DUE-3599
        self.assertRaises(ValueError,self.buy)
        self.e['clock']=lambda:DUE-3601
        for record in [['DELAYED',SCHEDULED],['LANDED',SCHEDULED],['CANCELED',''],['UNAVAILABLE',''],['NOT FINAL','2027-01-01T21:00:00']]:
            self.e['read_flight']=lambda f,r=record:r
            self.assertRaises(ValueError,self.buy)
        self.assertEqual(self.p.reserved,'0')
    def test_funds_limits_and_owner_history(self):
        self.p.funds='0'
        self.assertRaises(ValueError,self.buy)
        self.p.funds=str(10**17)
        for n in ['101','102','103']:self.buy(n)
        self.assertRaises(ValueError,self.buy,'104')
        self.assertEqual(len(json.loads(self.p.owner_page(BUYER,'0'))['rows']),3)
        self.assertEqual(len(json.loads(self.p.page('0'))['rows']),3)
    def test_oracle_identity_and_season(self):
        f=self.e['flight_key']('AZ','101',SCHEDULED,'FCO')
        row=dict(f,CHRMINE='LANDED',CHPTOL=SCHEDULED)
        raw=dict(success=True,result=dict(resource_id=self.e['RID'],total=1,records=[row]))
        self.assertEqual(self.e['normalize'](f,raw),['LANDED',SCHEDULED])
        row['CHFLTN']='102'
        self.assertEqual(self.e['normalize'](f,raw),['UNAVAILABLE',''])
        self.assertRaises(ValueError,self.e['local'],'2027-03-28T14:00:00')
    def test_all_tiers(self):
        for m,r in [(0,0),(14,0),(15,5),(29,5),(30,10),(59,10),(60,25),(119,25),(120,50),(179,50),(180,75),(239,75),(240,100),(-1,100)]:
            self.assertEqual(self.e['rate'](m),r)
if __name__=='__main__':unittest.main()
