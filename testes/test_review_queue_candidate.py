import copy,json,pathlib,subprocess,unittest,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from motriz.evidence_queue_candidate import read_candidate_queue,validate_candidate_queue
from motriz.evidence_review import validate,digest,identity,InvalidEvidence
D=json.loads((ROOT/'qa/aprendizado/REVIEW-QUEUE-THREE-PROGRAMS-R2-20270101.json').read_text(encoding='utf8'))
class Queue(unittest.TestCase):
 def test_native_contract_all_four_entries(self):
    q=read_candidate_queue((ROOT/'qa/aprendizado/REVIEW-QUEUE-THREE-PROGRAMS-R2-20270101.json').read_bytes())
    self.assertEqual(q["state"],"review_only_candidate");self.assertEqual(len(q["entries"]),4)
    self.assertEqual([x["records"]["outcome"] for x in q["entries"]],["passed","passed","passed","blocked"])
    self.assertEqual(len({x["identity_sha256"] for x in q["entries"]}),4)
    for k in ("actual_submission","origin_verified_by_native","trained","graph_mutated","motor_created","promoted","physical_test"):self.assertIs(q[k],False)
    self.assertTrue(all(x["requires_human_confirmation"] for x in q["entries"]))
 def test_source_and_proof_pins(self):
    for e in D["records"]:
      r=validate(e["record"]);self.assertEqual(digest(e["fixture"]),r["fixture_sha256"]);self.assertEqual(digest(e["proof"]),r["proof_sha256"])
 def test_existing_motor_objects_exact_no_duplicate_new_motor(self):
    for key,b in D["bindings"].items():
      for f in b["files"]:
        line=subprocess.check_output(["git","ls-tree","-r","-l","HEAD","--",f["path"]],cwd=ROOT,text=True).strip()
        head,path=line.split("\t",1);mode,kind,oid,size=head.split()
        self.assertEqual((path,oid,int(size)),(f["path"],f["git_blob"],f["size"]))
    self.assertFalse(D["bindings"]["scan3dfotogrametria"]["native_proof_present"])
    self.assertEqual(D["bindings"]["scan3dfotogrametria"]["binding_status"],"hold_mined_source_only")
    self.assertEqual(len(D["mini_factories"]),3);self.assertEqual(D["missing_capability"]["state"],"request_only_not_native_registered")
 def test_tampered_duplicate_or_promoted_queue_rejected(self):
    for mut in [lambda d:d["records"][0]["proof"].update(revision="0"*40),lambda d:d["records"].append(copy.deepcopy(d["records"][0])),lambda d:d["flags"].update(trained=True),lambda d:d["native_contract"].update(confirmation_omitted=False),lambda d:d["records"][0]["fixture"].update(repo="other"),lambda d:d["records"][-1]["record"].update(outcome="passed",checks_passed=1),lambda d:d["mini_factories"][0].update(reuse=["scan3dfotogrametria"])]:
      d=copy.deepcopy(D);mut(d)
      with self.assertRaises(InvalidEvidence):validate_candidate_queue(d)
 def test_ci_pass_not_global_fidelity_or_bim_runtime(self):
    e=D["records"][-1];self.assertEqual(e["record"]["outcome"],"blocked");self.assertEqual(e["record"]["checks_passed"],0)
    self.assertIn("end-to-end",e["proof"]["missing_required_check"])
    self.assertFalse(D["records"][0]["proof"]["artifact_bytes_reverified"])
    self.assertIn("paridade",D["records"][1]["limitation"])
 def test_no_duplicate_keys_or_oversized_body(self):
    for raw in (b'{"schema":"a","schema":"b"}',b"x"*150000):
      with self.assertRaises(InvalidEvidence):read_candidate_queue(raw)
if __name__=="__main__":unittest.main()
