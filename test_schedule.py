from settlement import eligible,pending
import unittest,json
class Scheduled(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(list(pending(lambda m,k:json.dumps(dict(rows=[] if k=='0' else [1],before='1' if k=='0' else '0')))),[1])
    def test_modes(self):
        p=dict(state='LOCKED',mode='DEMO',due=20)
        self.assertFalse(eligible(p,24))
        self.assertTrue(eligible(p,25))
        p['state']='SETTLED'
        self.assertFalse(eligible(p,99))
        self.assertFalse(eligible(dict(state='LOCKED',mode='REPLAY'),99))
    def test_live(self):
        p=dict(state='LOCKED',mode='LIVE',flight=dict(CHSTOL='2026-12-31T02:00:00'),expiry=1798718400)
        self.assertFalse(eligible(p,1798675200))
        self.assertTrue(eligible(p,1798675210))
        p['checked']=1798675210
        self.assertFalse(eligible(p,1798675250))
        self.assertTrue(eligible(p,p['expiry']))

class Receipt(unittest.TestCase):
    def test_no_transfers(self):
        from settlement import verify_transfers
        p=dict(recipient='a',paid='0',returned='0')
        verify_transfers(p,{})
        verify_transfers(p,{'messages':None})
        p['paid']='1'
        self.assertRaises(RuntimeError,verify_transfers,p,{})
        verify_transfers(p,{'messages':[dict(recipient='A',value=1)]})
