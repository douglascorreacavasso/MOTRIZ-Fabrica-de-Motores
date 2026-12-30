import tempfile, importlib.util, pathlib, json, sys, time, unittest
base=pathlib.Path(__file__).parent
sys.path.insert(0,str(base))
from motriz.campanha_geracao import Campaign,digest
class Gate(unittest.TestCase):
 def test_01_optin(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d)
   self.assertFalse(c.status(True)["pending"])
   with self.assertRaises(ValueError):c.authorize({"enabled":True})
 def test_02_triage_limit(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d);c.authorize(dict(confirmed=True,enabled=True,mode="triagem",batch_size=3,max_batches=2,max_minutes=2,seeds=[]))
   with self.assertRaises(ValueError):c.reserve_batch("triagem",1,None,True)
   c.reserve_batch("triagem",3,None,True);c.finish(True,True)
   c.reserve_batch("triagem",3,None,True);c.finish(True,True)
   self.assertEqual(c.status(True)["status"],"completed");self.assertFalse(c.status(True)["pending"])
 def test_03_no_eligible(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d);c.authorize(dict(confirmed=True,enabled=True,mode="triagem",batch_size=1,max_batches=2,max_minutes=2,seeds=[]))
   self.assertFalse(c.status(False)["pending"])
   c.reserve_batch("triagem",1,None,True);c.finish(True,False)
   self.assertEqual(c.status(True)["status"],"completed")
 def test_04_manual_pause(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d);c.authorize(dict(confirmed=True,enabled=True,mode="triagem",batch_size=1,max_batches=2,max_minutes=2,seeds=[]))
   c.reserve_batch("triagem",1,None,True);c.manual_pause();c.finish(True,True)
   c=Campaign(d);self.assertTrue(c.status(True)["manual_paused"]);self.assertFalse(c.status(True)["pending"])
 def test_05_seed_reuse(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d);c.reserve_seed(4381,"fixture")
   auth=dict(confirmed=True,enabled=True,mode="series-r24",batch_size=1,max_batches=2,max_minutes=2,seeds=[4381])
   with self.assertRaises(ValueError):c.authorize(auth)
   auth["seeds"]=[4382,4383];c.authorize(auth)
   with self.assertRaises(ValueError):c.reserve_batch("series-r24",1,4383,True)
   c.reserve_batch("series-r24",1,4382,True);c.finish(True,True)
   c=Campaign(d);self.assertEqual(c.status(True)["next_seed"],4383)
   with self.assertRaises(ValueError):c.reserve_seed(4382,"ui")
 def test_06_crash(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d);c.authorize(dict(confirmed=True,enabled=True,mode="series-r24",batch_size=1,max_batches=2,max_minutes=2,seeds=[10,20]))
   c.reserve_batch("series-r24",1,10,True);c=Campaign(d);c.recovery("series-r24")
   self.assertEqual(c.status(True)["status"],"held");self.assertFalse(c.status(True)["pending"])
 def test_07_regression(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d);c.authorize(dict(confirmed=True,enabled=True,mode="series-r24",batch_size=1,max_batches=2,max_minutes=2,seeds=[10,20]))
   c.reserve_batch("series-r24",1,10,True);c.finish(False,True,"sem ganho")
   self.assertEqual(c.status(True)["status"],"held")
 def test_08_deadline(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d);c.authorize(dict(confirmed=True,enabled=True,mode="triagem",batch_size=1,max_batches=2,max_minutes=2,seeds=[]))
   c.data["deadline"]=time.time()-1
   self.assertFalse(c.status(True)["pending"])
 def test_09_tamper(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d);c.reserve_seed(10,"test")
   p=pathlib.Path(d)/"used-seeds.json";v=json.loads(p.read_text());v["data"]={};p.write_text(json.dumps(v))
   with self.assertRaises(ValueError):Campaign(d)
 def test_10_strict_scope(self):
  with tempfile.TemporaryDirectory() as d:
   c=Campaign(d)
   for bad in [dict(mode="auditado"),dict(batch_size=4),dict(max_minutes=61),dict(max_batches=11),dict(seeds=[2]),dict(source="bim")]:
    v=dict(confirmed=True,enabled=True,mode="triagem",batch_size=1,max_batches=2,max_minutes=2,seeds=[]);v.update(bad)
    with self.assertRaises(ValueError):c.authorize(v)
if __name__=="__main__":unittest.main(verbosity=2)
