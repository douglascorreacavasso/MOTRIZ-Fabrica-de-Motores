import os,unittest
from unittest.mock import patch
import numpy as np
from heureka.engines import execute, EngineUnavailable

def symbolic_data():
    x=np.linspace(-2,2,80)
    return {'x':x.tolist(),'y':(3*x+2).tolist(),'iterations':40}

def dynamics_data():
    t=np.linspace(0,18,1001);x=np.exp(-.04*t)*np.cos(t);y=np.exp(-.04*t)*np.sin(t)
    return {'time':t.tolist(),'states':np.column_stack([x,y]).tolist()}

def causal_data():
    rng=np.random.default_rng(42);z=rng.normal(size=1500);t=z+rng.normal(size=1500)
    return {'t':t.tolist(),'z':z.tolist(),'y':(3*t+2*z+rng.normal(size=1500)).tolist(),'assume_dag':True}

class Routing(unittest.TestCase):
    def test_fallback_math(self):
        r=execute('symbolic',symbolic_data(),'fallback');self.assertEqual(r['engine'],'numpy-polynomial');self.assertLess(r['rmse_test'],1e-10)
    def test_fallback_dynamics(self):
        r=execute('dynamics',dynamics_data(),'fallback');self.assertLess(r['rmse_test'],.002)
    def test_fallback_causal(self):
        r=execute('causal',causal_data(),'fallback');self.assertAlmostEqual(r['effect'],3,delta=.1)
    def test_missing(self):
        with patch('heureka.engines.adapters.availability',return_value={'pysr':False}):
            r=execute('symbolic',symbolic_data(),'auto');self.assertIn('não instalado',r['fallback_reason'])
            with self.assertRaises(EngineUnavailable):execute('symbolic',symbolic_data(),'native')
    def test_failure(self):
        with patch('heureka.engines.adapters.availability',return_value={'pysr':True}),patch('heureka.engines._isolated',side_effect=EngineUnavailable('timeout')):
            self.assertEqual(execute('symbolic',symbolic_data(),'auto')['fallback_reason'],'timeout')
    def test_no_masking(self):
        with patch('heureka.engines.adapters.availability',return_value={'dowhy':True}),patch('heureka.engines._isolated',side_effect=ValueError('not identified')):
            with self.assertRaises(ValueError):execute('causal',causal_data(),'auto')
    def test_no_causal_without_dag(self):
        d=causal_data();d['assume_dag']=False
        with self.assertRaises(ValueError):execute('causal',d,'fallback')
    def test_no_leakage(self):
        d=symbolic_data();a=execute('symbolic',d,'fallback');d['y'][60:]=[999]*20;b=execute('symbolic',d,'fallback')
        self.assertEqual(a['coefficients'],b['coefficients']);self.assertGreater(b['rmse_test'],500)
    def test_bad_time(self):
        d=dynamics_data();d['time'][4]=d['time'][3]
        with self.assertRaises(ValueError):execute('dynamics',d,'fallback')

@unittest.skipUnless(os.environ.get('HEUREKA_TEST_NATIVE')=='1','native suite opt-in')
class Native(unittest.TestCase):
    def test_pysr(self):
        r=execute('symbolic',symbolic_data(),'native',timeout=900);print('NATIVE PYSR',r);self.assertEqual(r['engine'],'pysr');self.assertLess(r['rmse_test'],.15)
    def test_pysindy(self):
        r=execute('dynamics',dynamics_data(),'native',timeout=180);print('NATIVE PYSINDY',r);self.assertEqual(r['engine'],'pysindy');self.assertLess(r['rmse_test'],.03)
    def test_dowhy(self):
        r=execute('causal',causal_data(),'native',timeout=180);print('NATIVE DOWHY',r);self.assertEqual(r['engine'],'dowhy');self.assertAlmostEqual(r['effect'],3,delta=.1)
