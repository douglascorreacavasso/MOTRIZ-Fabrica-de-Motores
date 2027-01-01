import tempfile,pathlib,sys,hashlib,time,unittest,types,importlib
here=pathlib.Path(__file__).parent
sys.path.insert(0,str(here.parent))
from motriz.processador_fila import Processor
from motriz.fila_experiencias import Fila
import motriz.processador_fila as mod
def h(s):return hashlib.sha256(s.encode()).hexdigest()
class F:
 def __init__(self,root):self.dir_dados=root;self.b=None
class W:
 def __init__(self,root):self.fab=F(root);self.fila=Fila(root);self.root=pathlib.Path(root)
class Integrate(unittest.TestCase):
 def wait(self,p):
  p.worker.join(2);self.assertFalse(p.worker.is_alive())
 def test_process_and_budget(self):
  with tempfile.TemporaryDirectory() as d:
   p=Processor(W(d));p._audit_tasks=lambda:[]
   old=mod.guard;mod.guard=lambda:None
   try:
    for i in range(3):
     p.serial.fila.ingest({"schema":"motriz-experience-inbox/1","records":[{"sha256":h("file"+str(i)),"receipt_sha256":h("receipt"+str(i)),"kind":"metadata","label":"fixture_"+str(i),"category":"metadata","origin":"proprio","authorized":True,"protected":False,"priority":100,"source_status":"extracted"}]})
    p.authorize_bim({"confirmed":True,"enabled":True})
    start={"source":"bim","confirmed":True,"mode":"triagem","batch_size":1}
    with self.assertRaises(ValueError):p.start(start)
    p.authorize_campaign(dict(confirmed=True,enabled=True,mode="triagem",batch_size=1,max_batches=2,max_minutes=2,seeds=[]))
    p.start(start);self.wait(p)
    self.assertEqual(p.status()["campaign"]["remaining"],1)
    p.start(start);self.wait(p)
    self.assertFalse(p.status()["campaign"]["pending"])
    with self.assertRaises(ValueError):p.start(start)
    p2=Processor(W(d));p2._audit_tasks=lambda:[]
    self.assertEqual(p2.status()["campaign"]["status"],"completed")
   finally:mod.guard=old
 def test_series_denied_reuse(self):
  with tempfile.TemporaryDirectory() as d:
   p=Processor(W(d));p._audit_tasks=lambda:[]
   p.campaign.reserve_seed(123,"fixture")
   with self.assertRaises(ValueError):p.start(dict(confirmed=True,mode="series-r24",batch_size=1,seed=123))
   self.assertIsNone(p.worker)
if __name__=="__main__":unittest.main(verbosity=2)
