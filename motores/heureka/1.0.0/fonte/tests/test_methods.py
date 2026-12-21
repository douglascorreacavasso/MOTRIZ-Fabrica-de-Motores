import tempfile,unittest
from pathlib import Path
import numpy as np
from heureka.workspace import Workspace
from heureka import methods

class ScientificMethods(unittest.TestCase):
    def setUp(self):
        self.x=np.linspace(-2,2,80); self.y=(self.x-.5)**2
        self.d={'x':self.x.tolist(),'y':self.y.tolist()}
    def test_questions_extrapolation(self):
        r=methods.questions(self.d)
        self.assertEqual(r['questions'][0]['priority'],1.)
        self.assertIn('fora',r['questions'][0]['question'])
    def test_optimize(self):
        r=methods.optimize({**self.d,'candidates':np.linspace(-1,0.9,20).tolist()})
        self.assertAlmostEqual(r['candidate'],.5);self.assertLess(r['rmse_test'],1e-9)
    def test_optimize_reject_extrapolation(self):
        with self.assertRaises(ValueError):methods.optimize({**self.d,'candidates':[1,20]})
    def test_uncertainty(self):
        rng=np.random.default_rng(18);d={'y':rng.normal(5,1,400).tolist(),'replicates':2000,'seed':42,'assume_iid':True}
        r=methods.uncertainty(d);self.assertEqual(r,methods.uncertainty(d))
        self.assertLess(r['interval'][0],5);self.assertGreater(r['interval'][1],5)
        self.assertAlmostEqual(r['standard_error_bootstrap'],.05,delta=.01)
    def test_uncertainty_assumptions(self):
        with self.assertRaises(ValueError):methods.uncertainty({'y':list(range(100))})
    def test_counterexamples(self):
        y=3*self.x+2;y[-1]+=10
        r=methods.counterexamples({'x':self.x.tolist(),'y':y.tolist(),'tolerance':.01})
        self.assertEqual(r['count'],1);self.assertEqual(r['counterexamples'][0]['index'],79)
    def test_workspace_methods(self):
        with tempfile.TemporaryDirectory() as d:
            w=Workspace(Path(d)/'db.sqlite')
            for b,name,data in [(3,'questions',self.d),(7,'optimize',{**self.d,'candidates':[-1,0,.5]}),(10,'uncertainty',{'y':self.d['y'],'assume_iid':True}),(11,'counterexamples',{**self.d,'tolerance':.1})]:
                r=w.run(b,{**data,'operation':name});self.assertEqual(r['status'],'executado')
                self.assertEqual(w.get(r['id'])['result'],r['result'])
                replay=w.run(12,{'id':r['id']});self.assertTrue(replay['result']['same_result'])
