import ast,json,subprocess,sys,tempfile,unittest,sqlite3
from pathlib import Path
from qa_profile import *
ROOT=Path(__file__).resolve().parent
class Gates(unittest.TestCase):
 def test_real_base_refused_without_opening(self):
  with tempfile.TemporaryDirectory(prefix="qa-parent-") as p:
   with self.assertRaises(ValueError):guarded_profile(REAL_BASE,Path(p))
 def test_relative_refusal(self):
  with tempfile.TemporaryDirectory(prefix="qa-parent-") as p:
   with self.assertRaises(ValueError):guarded_profile("relative",Path(p))
 def test_fixture_and_tamper(self):
  with tempfile.TemporaryDirectory(prefix="qa-parent-") as p:
   root=create_fixture(p);self.assertEqual(root,guarded_profile(root,p))
   with (root/DB).open("ab") as f:f.write(b"tamper")
   with self.assertRaises(ValueError):guarded_profile(root,p)
 def test_forged_marker_rejects_extra_record(self):
  with tempfile.TemporaryDirectory(prefix="qa-parent-") as p:
   root=create_fixture(p)
   with closing(sqlite3.connect(root/DB)) as db,db:db.execute("INSERT INTO contratos VALUES(?,?,?,?)",("extra","1","bad","[]"))
   (root/MARKER).write_text(json.dumps({"schema":SCHEMA,"domain":DOMAIN,"database_sha256":sha(root/DB)}),encoding="utf8")
   with self.assertRaises(ValueError):guarded_profile(root,p)
 def test_unexpected_file_refused(self):
  with tempfile.TemporaryDirectory(prefix="qa-parent-") as p:
   root=create_fixture(p);(root/"extra.txt").write_text("synthetic")
   with self.assertRaises(ValueError):guarded_profile(root,p)
 def test_wrong_parent(self):
  with tempfile.TemporaryDirectory(prefix="qa-parent-") as p,tempfile.TemporaryDirectory(prefix="other-parent-") as q:
   root=create_fixture(p)
   with self.assertRaises(ValueError):guarded_profile(root,q)
 def test_launcher_guard_exit_no_broad(self):
  candidate=ROOT/"studio_launcher_qa_candidate.py"
  a=subprocess.run([sys.executable,str(candidate),"--qa-profile","--bad"],capture_output=True,text=True,timeout=5)
  self.assertEqual(a.returncode,2);self.assertEqual(a.stderr,"")
  b=subprocess.run([sys.executable,str(candidate),"--qa-profile"],capture_output=True,text=True,timeout=10)
  self.assertEqual(b.returncode,0);self.assertEqual(b.stderr,"")
  proof=json.loads(b.stdout);self.assertFalse(proof["broad_imports"]);self.assertFalse(proof["production_homologation"]);self.assertTrue(proof["immutable"])
if __name__=="__main__":unittest.main(verbosity=2)

