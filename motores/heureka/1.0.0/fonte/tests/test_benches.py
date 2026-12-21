import unittest
import numpy as np
from heureka.benches import run
class Benches(unittest.TestCase):
    def test_math(self):
        t=np.linspace(0,2,100);r=run('Matemática',t=t,y=20+2*t-4.905*t*t);print('FREE FALL',r);np.testing.assert_allclose(r['coefficients'],[20,2,-4.905],atol=1e-9)
    def test_dynamic(self):
        rng=np.random.default_rng(42);x,y=rng.uniform(.5,4,(2,200));r=run('Dinâmica',states=np.column_stack([x,y]),derivatives=np.column_stack([1.5*x-x*y,-3*y+x*y]));print('LOTKA',r);np.testing.assert_allclose(r['coefficients'],[[0,0],[1.5,0],[0,-3],[0,0],[-1,1],[0,0]],atol=1e-9)
    def test_causal(self):
        rng=np.random.default_rng(42);z=rng.normal(size=1000);t=z+rng.normal(size=1000);r=run('Causalidade',t=t,z=z,y=3*t+2*z+rng.normal(size=1000));print('CAUSAL',r);self.assertAlmostEqual(r['effect'],3,delta=.15)
    def test_experiment(self): self.assertTrue(run('Experimentos',x=range(40),y=range(40))['refutation']['beats_baseline'])
    def test_stats(self): self.assertEqual(run('Estatística',observed=[1,2],candidates={'a':[1,2]})['rmse']['a'],0)
    def test_refutation(self): self.assertFalse(run('Refutação',x=range(40),y=[5]*40)['beats_baseline'])
