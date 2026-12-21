import copy,tempfile,unittest
from pathlib import Path
from heureka.exchange import make,verify
from heureka.workspace import Workspace

class ExchangeTests(unittest.TestCase):
    def test_roundtrip_and_tamper(self):
        p=make('CAIN','observations',{'x':[1,2],'y':[3,4]})
        self.assertEqual(verify(p)['state'],'recebido_nao_validado')
        p['payload_json']=p['payload_json'].replace('[3,4]','[99,4]')
        with self.assertRaises(ValueError):verify(p)
    def test_numeric_lexemes_survive_browser_roundtrip(self):
        import json,subprocess,shutil
        p=make('CAIN','observations',{'values':[1.0,1e-7,9007199254740993]})
        # The opaque canonical payload is unchanged even when a UI parses/re-serializes the envelope.
        self.assertEqual(verify(json.loads(json.dumps(p)))['state'],'recebido_nao_validado')
        if shutil.which('node'):
            out=subprocess.run(['node','-e','process.stdout.write(JSON.stringify(JSON.parse(require("fs").readFileSync(0,"utf8"))))'],input=json.dumps(p),text=True,capture_output=True,check=True)
            self.assertEqual(json.loads(out.stdout),p);verify(json.loads(out.stdout))
    def test_reject_unknown_source(self):
        with self.assertRaises(ValueError):make('unknown','simulation',{})
    def test_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            w=Workspace(Path(d)/'source.sqlite')
            r=w.run(4,{'x':list(range(20)),'y':list(range(20))})
            a=w.run(20,{'operation':'export_exchange','id':r['id']})
            self.assertEqual(a['status'],'executado')
            other=Workspace(Path(d)/'dest.sqlite')
            b=other.run(20,{'operation':'import_exchange','package':a['result']['package']})
            self.assertEqual(b['result']['state'],'recebido_nao_validado')
            self.assertEqual(other.get(b['id'])['result']['source_declared'],'HEUREKA')
