import csv,unittest
from pathlib import Path
import numpy as np
from heureka.validation import rolling_forecast,noise_study,causal_study
from heureka.engines import execute, derivative
from test_engines import dynamics_data

class ValidationTests(unittest.TestCase):
    def test_real_historical(self):
        path=Path(__file__).resolve().parents[1]/'examples/real/sunspots.csv'
        with path.open() as f: values=[float(r['sunspots']) for r in csv.DictReader(f)]
        r=rolling_forecast(values)
        self.assertEqual((r['train_n'],r['test_n']),(231,78))
        self.assertTrue(r['beats_persistence'])
        self.assertAlmostEqual(r['rmse']['AR_ridge'],22.847387606,places=5)
    def test_no_tuning_leak(self):
        y=np.sin(np.arange(100));a=rolling_forecast(y)
        y[75:]+=100;b=rolling_forecast(y)
        self.assertEqual((a['lag'],a['penalty'],a['validation_rmse']),(b['lag'],b['penalty'],b['validation_rmse']))
    def test_noise_comparison(self):
        rows=noise_study((42,))
        for r in rows:
            if r['noise_std']>=.01:self.assertLess(r['smoothed_truth_rmse'],r['raw_truth_rmse'])
    def test_causal_null_confounding(self):
        for r in causal_study():
            self.assertLess(abs(r['adjusted']-r['truth']),.1)
            self.assertGreater(abs(r['unadjusted']-r['truth']),.8)
    def test_smoothing_polynomial(self):
        t=np.linspace(0,1,51);x=np.column_stack([t*t,2*t+1])
        np.testing.assert_allclose(derivative(x,t,11),np.column_stack([2*t,np.full(len(t),2)]),atol=1e-10)
    def test_window_validation(self):
        with self.assertRaises(ValueError):execute('dynamics',{**dynamics_data(),'smooth_window':20},'fallback')
    def test_stress(self):
        x=np.linspace(-1,1,100000)
        r=execute('symbolic',{'x':x.tolist(),'y':(2+3*x+4*x*x).tolist()},'fallback')
        self.assertLess(r['rmse_test'],1e-10)
