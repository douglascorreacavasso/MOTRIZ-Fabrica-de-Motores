import tempfile,unittest,json,hashlib
from pathlib import Path
from neutral_ledger import *
def h(v):return hashlib.sha256(v.encode()).hexdigest()
def rec(source,record,metric=1.,proof="proof",case="case"):
 return {"domain":"software_ui_qa","kind":"window_control_check","contract_digest":h("contract"),"proof_digest":h(proof),"case_digest":h(case),"outcome":"verified","metric":metric,"source":source,"record_id":h(record)}
class Test(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix="neutral-parent-");self.parent=Path(self.temp.name)
  self.root=Path(tempfile.mkdtemp(prefix="neutral-fixture-",dir=self.parent))
  (self.root/"schema.json").write_text(json.dumps({"schema":SCHEMA,"purpose":"synthetic-only"}))
  self.l=Ledger(self.root,self.parent)
 def tearDown(self):self.l.close();self.temp.cleanup()
 def test_dedupe_and_provenance(self):
  a=rec("stable_040","a");b=rec("fusion_051","b")
  x=self.l.add_batch([a,b,a]);self.assertEqual(x["events"],1);self.assertEqual(x["origins"],2)
 def test_conflict_not_overwrite(self):
  a=rec("stable_040","a");b=rec("fusion_051","b",2.,"another-proof")
  x=self.l.add_batch([a,b]);self.assertEqual(x["events"],2);self.assertEqual(x["identity_conflicts"],1);self.assertEqual(x["origins"],2)
 def test_conflicting_same_source_record(self):
  a=rec("stable_040","a");b=rec("stable_040","a",2.,"different")
  x=self.l.add_batch([a,b]);self.assertEqual(x["source_record_conflicts"],1);self.assertEqual(x["events"],2)
 def test_negative_batch_atomic(self):
  a=rec("stable_040","a");bad={**rec("fusion_051","b"),"domain":"unknown"}
  with self.assertRaises(ValueError):self.l.add_batch([a,bad])
  self.assertEqual(self.l.summary()["events"],0)
 def test_unknown_payload_and_nan_refused(self):
  for r in ({**rec("stable_040","a"),"payload":"unexpected"},{**rec("stable_040","a"),"metric":float("nan")}):
   with self.assertRaises(ValueError):self.l.add_batch([r])
  self.assertEqual(self.l.summary()["events"],0)
 def test_restart_idempotent(self):
  a=rec("stable_040","a");b=rec("fusion_051","b")
  before=self.l.add_batch([a,b]);self.l.close();self.l=Ledger(self.root,self.parent)
  self.assertEqual(self.l.add_batch([a,b]),before)
 def test_tamper_refused(self):
  self.l.add_batch([rec("stable_040","a")])
  with self.l.db:self.l.db.execute("UPDATE events SET content='{}'")
  with self.assertRaises(ValueError):self.l.summary()
 def test_backup_rollback_new_copy(self):
  a=rec("stable_040","a");b=rec("fusion_051","b",2.,"new-proof")
  original=self.l.add_batch([a])
  backup=Path(tempfile.mkdtemp(prefix="neutral-fixture-",dir=self.parent))
  (backup/"schema.json").write_text(json.dumps({"schema":SCHEMA,"purpose":"synthetic-only"}))
  self.l.backup_to_new_fixture(backup,self.parent)
  with self.assertRaises(ValueError):self.l.backup_to_new_fixture(backup,self.parent)
  changed=self.l.add_batch([b])
  restored=Ledger(backup,self.parent)
  try:self.assertEqual(restored.summary(),original)
  finally:restored.close()
  self.assertEqual(self.l.summary(),changed);self.assertEqual(changed["events"],2)
 def test_foreign_database_rejected(self):
  other=Path(tempfile.mkdtemp(prefix="neutral-fixture-",dir=self.parent))
  (other/"schema.json").write_text(json.dumps({"schema":SCHEMA,"purpose":"synthetic-only"}))
  with closing(sqlite3.connect(other/"ledger.sqlite")) as c,c:c.execute("CREATE TABLE unexpected(k TEXT)")
  with self.assertRaises(ValueError):Ledger(other,self.parent)
 def test_real_path_refusal(self):
  with self.assertRaises(ValueError):fixture_path(Path.home(),self.parent)
if __name__=="__main__":unittest.main(verbosity=2)

