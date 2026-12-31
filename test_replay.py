import json,unittest
from pathlib import Path
from build import decide
class Replay(unittest.TestCase):
 def test_cases(self):
    cases=json.loads(Path('cases.json').read_text())
    for k,expected in zip(['Exact cutoff','Just below','After midnight','Early arrival','Cancelled','Diverted'],['Half','Fifth','Full','None','Full','Review']):
        with self.subTest(k=k):self.assertEqual(decide(cases[k]),expected)
 def test_invalid(self):
    r=json.loads(Path('cases.json').read_text())['Exact cutoff']
    for change in [dict(ArrTime='2460'),dict(ArrDelay=''),dict(ArrDelay='121.00'),dict(Cancelled='1.00'),dict(Diverted='1.00')]:
        with self.subTest(change=change):self.assertEqual(decide({**r,**change}),'Review')
if __name__=='__main__':unittest.main()
