import unittest,json
from settlement_live import pending,eligible
class Keeper(unittest.TestCase):
    def test_scan(self):
        def read(method,args):
            assert method=='page'
            return json.dumps(dict(before='2' if args==['0'] else '0',rows=[{'key':args[0]}]))
        self.assertEqual([r['key'] for r in pending(read)],['0','2'])
    def test_ready(self):
        p=dict(mode='LIVE',state='LOCKED',due=100,expiry=10000,checked=0)
        self.assertFalse(eligible(p,99));self.assertTrue(eligible(p,901))
        p['checked']=1000
        self.assertFalse(eligible(p,1001));self.assertTrue(eligible(p,1900))
        p['checked']=10000
        self.assertTrue(eligible(p,10000))
        p['state']='SETTLED'
        self.assertFalse(eligible(p,10001))
if __name__=='__main__':unittest.main()
