import unittest, bench, json
from pathlib import Path
class Checks(unittest.TestCase):
    def setUp(self):
        self.cases=json.loads(Path('memo.json').read_bytes())['cases']
        self.rows=[dict(cu=100,error=None,returned='',state={}) for c in self.cases]
    def run_case(self,limit=0,**changes):
        return bench.compare(self.cases,self.rows,[dict(r,**changes) for r in self.rows],limit)['failed']
    def test_equal(self): self.assertFalse(self.run_case())
    def test_threshold(self):
        self.assertTrue(self.run_case(2,cu=103))
        self.assertFalse(self.run_case(3,cu=103))
    def test_state(self): self.assertTrue(self.run_case(state={'x':'new'}))
    def test_return(self): self.assertTrue(self.run_case(returned='changed'))
    def test_failed(self):
        with self.assertRaises(ValueError): self.run_case(error='failed')
    def test_p95(self): self.assertEqual(bench.stats(list(range(1,101)))['p95'],95)
    def test_bad(self):
        with self.assertRaises(ValueError): bench.inspect(b'bad')
    def test_files(self):
        self.assertEqual(len(self.cases),128)
        for v,size in [(1,17280),(4,2304)]:
            self.assertEqual(bench.inspect(Path(f'memo{v}.so').read_bytes())['bytes'],size)

