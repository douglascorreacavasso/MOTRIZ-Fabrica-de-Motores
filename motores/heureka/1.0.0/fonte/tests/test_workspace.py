import http.client,json,tempfile,threading,unittest
from pathlib import Path
from heureka.workspace import Workspace,SUPPORTED,digest
from heureka.server import make_server
from test_engines import causal_data,dynamics_data,symbolic_data

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.w=Workspace(Path(self.tmp.name)/'evidence.sqlite')
    def test_all_connected(self):
        pair=symbolic_data()
        example=self.w.run(4,pair)
        self.assertEqual(example['status'],'executado')
        special={5:causal_data(),6:dynamics_data(),7:{'replicates':3,'seed':42},9:causal_data(),12:{'id':example['id']}}
        for b in sorted(SUPPORTED):
            with self.subTest(bench=b):
                d=special.get(b,pair if b not in {0,17,18,19,20,21,23} else {})
                if b==8:d={'x':list(range(12))}
                r=self.w.run(b,d)
                self.assertEqual(r['status'],'executado',r)
                self.assertEqual(r['dataset_sha256'],digest(d))
                self.assertEqual(self.w.get(r['id'])['result'],r['result'])
                if b==12:self.assertTrue(r['result']['same_result'])
    def test_failure_evidence(self):
        d=causal_data();d['assume_dag']=False
        r=self.w.run(5,d);self.assertEqual(r['status'],'falha')
        self.assertEqual(self.w.run(18,{})['result']['failures'][0]['id'],r['id'])
    def test_unsupported(self):
        for b in [-1,24]:
            with self.assertRaises(ValueError):self.w.run(b,{})
    def test_database_reopen(self):
        r=self.w.run(4,symbolic_data())
        self.assertEqual(Workspace(self.w.path).get(r['id'])['dataset_sha256'],r['dataset_sha256'])
    def test_server(self):
        import re
        with make_server(0,Path(self.tmp.name)/'server.sqlite') as server:
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=20)
                c.request('GET','/');r=c.getresponse();self.assertEqual(r.status,200);html=r.read().decode()
                token=re.search('name="heureka-token" content="([^"]+)"',html)[1]
                c.request('GET','/api/history');r=c.getresponse();self.assertEqual(r.status,403);r.read()
                payload=json.dumps({'bench':4,'data':symbolic_data()})
                c.request('POST','/api/run',payload,{'Origin':'http://evil.invalid','X-Heureka-Token':token});r=c.getresponse();self.assertEqual(r.status,403);r.read()
                c.request('POST','/api/run',payload,{'X-Heureka-Token':token,'Content-Type':'application/json'});r=c.getresponse();self.assertEqual(r.status,200);record=json.loads(r.read());self.assertEqual(record['result']['engine'],'numpy-polynomial')
                c.request('GET','/api/evidence/'+record['id'],headers={'X-Heureka-Token':token});r=c.getresponse();self.assertEqual(r.status,200);self.assertEqual(json.loads(r.read())['status'],'executado')
                c.close()
            finally:server.shutdown();t.join()
