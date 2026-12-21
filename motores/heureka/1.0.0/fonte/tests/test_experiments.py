import unittest
from heureka.experiments import investigate
from heureka.adapters import availability
class ExperimentTests(unittest.TestCase):
    def test_known_linear(self):
        x=list(range(40));r=investigate(x,[2+3*v for v in x])
        self.assertAlmostEqual(r["coefficients"]["slope"],3)
        self.assertAlmostEqual(r["result"]["rmse"]["linear"],0)
        self.assertTrue(r["refutation"]["beats_baseline"])
    def test_null(self):
        r=investigate(range(40),[5]*40)
        self.assertFalse(r["refutation"]["beats_baseline"])
    def test_no_leakage(self):
        x=list(range(40));a=investigate(x,x);b=investigate(x,x[:30]+[999]*10)
        self.assertEqual(a["coefficients"],b["coefficients"])
    def test_invalid(self):
        with self.assertRaises(ValueError):investigate([1]*20,[2]*20)
    def test_availability(self):
        self.assertEqual(set(availability()),{"pysr","dowhy","pysindy"})
