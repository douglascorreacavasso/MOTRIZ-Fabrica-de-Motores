import unittest,tempfile,sqlite3
from pathlib import Path
from contextlib import closing
import numpy as np
from heureka import frontier
from heureka.workspace import Workspace
from test_engines import causal_data

class FrontierTests(unittest.TestCase):
    def test_curiosity_bounded(self):
        r=frontier.curiosity({'x':list(range(40)),'y':list(range(40)),'budget':2})
        self.assertEqual(len(r['queue']),2);self.assertTrue(all(x['requires_review'] for x in r['queue']))
    def test_novelty_is_triage_only(self):
        r=frontier.novelty({'claim':'symbolic regression dynamics','references':[{'doi':'10.1/a','title':'Symbolic regression dynamics'},{'doi':'10.1/b','title':'Plant morphology'}]})
        self.assertEqual(r['matches'][0]['jaccard'],1);self.assertEqual(r['state'],'novidade_nao_estabelecida')
    def test_literature_consent_and_parse(self):
        calls=[]
        def fixture(url):
            calls.append(url)
            return {'message':{'items':[{'DOI':'10.1234/example','title':['A fixture title'],'published':{'date-parts':[[2020]]}}]}}
        with self.assertRaises(ValueError):frontier.literature({'query':'physics'},fixture)
        self.assertFalse(calls)
        r=frontier.literature({'query':'physics','allow_network':True},fixture)
        self.assertEqual(r['references'][0]['doi'],'10.1234/example');self.assertTrue(calls[0].startswith('https://api.crossref.org/works?'))
    def test_temporal_no_leakage_and_gap(self):
        t=np.arange(160);y=np.sin(t/4)
        r=frontier.temporal({'x':t.tolist(),'y':y.tolist()})
        self.assertEqual(r['test_n'],40)
        self.assertLess(r['rmse']['AR_ridge'],r['rmse']['persistencia'])
        with self.assertRaises(ValueError):frontier.temporal({'x':(t**2).tolist(),'y':y.tolist()})
    def test_counterfactual_known_scm(self):
        d=causal_data();d['assume_dag']=True;d['assume_structural']=True;d['individual']=0;d['treatment_new']=0
        r=frontier.counterfactual(d);self.assertAlmostEqual(r['difference'],3*(0-d['t'][0]),delta=.3)
    def test_cumulative_ab_and_holdout(self):
        def pack(x,y):return {'x':x.tolist(),'y':y.tolist()}
        x=np.arange(30.);d={'batches':[pack(x,3*x+2+np.sin(x)*10),pack(x,3*x+2)],'holdout':pack(x,3*x+2),'confirm_holdout':True}
        r=frontier.cumulative(d);self.assertGreater(r['improvement'],0);self.assertEqual(r['curve'][-1]['n_train'],60)
        d['confirm_holdout']=False
        with self.assertRaises(ValueError):frontier.cumulative(d)
    def test_batch_and_audit(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'data.sqlite';w=Workspace(path)
            task={'bench':4,'data':{'x':list(range(20)),'y':list(range(20))}}
            r=w.run(0,{'operation':'batch','tasks':[task],'confirm_execution':True,'budget':1})
            self.assertEqual(r['result']['completed'],1);self.assertTrue(w.audit()['integrity_ok'])
            self.assertEqual(w.run(0,{'operation':'batch','tasks':[{'bench':0,'data':{}}],'confirm_execution':True})['status'],'falha')
            with closing(sqlite3.connect(path)) as db,db:db.execute("UPDATE investigation SET payload='{}' WHERE id=?",(r['id'],))
            self.assertFalse(w.audit()['integrity_ok'])

    def test_memory_and_method_review(self):
        with tempfile.TemporaryDirectory() as d:
            w=Workspace(Path(d)/'db.sqlite')
            out=w.run(4,{'x':list(range(20)),'y':list(range(20))},note='movimento acelerado')
            r=w.run(19,{'operation':'memory_search','query':'movimento acelerado'})
            self.assertEqual(r['result']['matches'][0]['id'],out['id'])
            r=w.run(21,{'operation':'method_review','id':out['id']})
            self.assertTrue(r['result']['checks']['integrity']);self.assertFalse(r['result']['external_validation'])
