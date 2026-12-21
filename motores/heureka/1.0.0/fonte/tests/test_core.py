import tempfile
import unittest
from pathlib import Path
from heureka.core import compare,record,export

class CoreTests(unittest.TestCase):
    def test_ranking(self):
        self.assertEqual(compare([1,4,9],{"linear":[1,2,3],"quadratic":[1,4,9]})["ranking"][0],"quadratic")
    def test_invalid(self):
        for y,p in [([],{"a":[]}),([1],{"a":[1,2]}),([float("nan")],{"a":[1]})]:
            with self.assertRaises(ValueError):
                compare(y,p)
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"test.sqlite"
            a=record(path,{"split":"held-out"},[1,2],{"a":[1,2]})
            self.assertEqual(a,record(path,{"split":"held-out"},[1,2],{"a":[1,2]}))
            self.assertEqual(export(path,a)["result"]["rmse"]["a"],0)

if __name__=="__main__":
    unittest.main()
