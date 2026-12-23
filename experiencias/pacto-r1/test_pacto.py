"""Predefined fixtures for PACTO vs real motriz.contrato.validar (shape-only).
All artifact payloads are inert text; no motor execution. Expected labels authored before run.
"""
import base64,copy,json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT))
from motriz.contrato import validar as baseline
from pacto import evaluate,sha,hash_bytes,proof_digest,valid_contract,check_receipt
POLICY=["autoral_autorizada","MIT"]
def contract(k,kind="numero",inp="metric:mm",out="metric:mm",version="1.0.0"):
    return dict(nome=k,versao=version,categoria="fixture",descricao="synthetic inert",entradas=[dict(nome="x",tipo=kind,semantic=inp)],saidas=[dict(nome="y",tipo=kind,semantic=out)])
def proof(n,scope="fixture.local",cap="measure"):
    p=dict(status="verified_scope",scope=scope,capability=cap,artifact_sha256=n["artifact_sha256"],contract_sha256=sha(n["contract"]),fixture=True)
    p["receipt_sha256"]=proof_digest(p);return p
def node(k,runtime,c,blobs):
    data=("INERT FIXTURE "+k).encode();digest=hash_bytes(data);blobs[digest]=base64.b64encode(data).decode()
    n=dict(id=k,runtime=runtime,transport="json-value/1",license="autoral_autorizada",artifact_sha256=digest,contract=c,requires=[])
    n["proofs"]=[proof(n)];return n
def edge(provider,scope="fixture.local",cap="measure"):
    return dict(provider=provider["id"],min_version="1.0.0",max_exclusive="2.0.0",capability=cap,scope=scope,proof_sha256=provider["proofs"][0]["receipt_sha256"],artifact_sha256=provider["artifact_sha256"],contract_sha256=sha(provider["contract"]),map=[{"from":"y","to":"x"}])
def fixture(kind="numero"):
    blobs={};a=node("a","python",contract("a",kind),blobs);b=node("b","node",contract("b",kind),blobs);c=node("c","python",contract("c",kind),blobs)
    if kind=="inteiro":
        for n in (a,b,c):
            for side in ("entradas","saidas"):n["contract"][side][0]["max_abs"]=100
            n["proofs"]=[proof(n)]
    b["requires"]=[edge(a)];c["requires"]=[edge(b)]
    return dict(catalog=[a,b,c],artifact_blobs=blobs,targets=["c"])
def authority(m):return [p["receipt_sha256"] for n in m["catalog"] for p in n["proofs"]]
def run(m,trust=None,**kw):return evaluate(m,trusted_receipts=authority(m) if trust is None else trust,allowed_licenses=POLICY,**kw)
def reproof(m,i):
    n=m["catalog"][i];n["proofs"]=[proof(n)]
def repin(m,i,j):
    m["catalog"][i]["requires"]=[edge(m["catalog"][j])]
def fixture_cases():
    cases=[]
    def add(name,change,expected,reason=None,kind="numero"):
        m=fixture(kind);trust=None
        change(m)
        if name=="untrusted":trust=authority(m)[1:]
        cases.append((name,m,trust,expected,reason))
    add("valid_cross_runtime",lambda m:None,True)
    add("valid_integer_range",lambda m:None,True,kind="inteiro")
    def unrelated(m):
        d=node("unrelated","node",contract("d"),m["artifact_blobs"]);d["license"]="unknown";m["catalog"].append(d)
    add("valid_target_unrelated_block",unrelated,True)
    add("version_range",lambda m:m["catalog"][1]["requires"][0].update(min_version="2.0.0",max_exclusive="3.0.0"),False,"version_incompatible:a")
    def pre(m):m["catalog"][0]["contract"]["versao"]="1.0.0-beta";reproof(m,0);repin(m,1,0)
    add("prerelease_not_supported",pre,False,"contract_invalid")
    add("license_absent",lambda m:m["catalog"][0].pop("license"),False,"license_missing_or_unapproved")
    add("license_unapproved",lambda m:m["catalog"][0].update(license="unspecified"),False,"license_missing_or_unapproved")
    add("artifact_absent",lambda m:m["artifact_blobs"].pop(m["catalog"][0]["artifact_sha256"]),False,"artifact_missing_or_hash_mismatch")
    add("artifact_hash_mismatch",lambda m:m["artifact_blobs"].update({m["catalog"][0]["artifact_sha256"]:base64.b64encode(b"tampered").decode()}),False,"artifact_missing_or_hash_mismatch")
    add("untrusted",lambda m:None,False,"no_trusted_scope_proof")
    add("scope_wrong",lambda m:m["catalog"][1]["requires"][0].update(scope="prod.real"),False,"capability_scope_unproved:a")
    add("capability_wrong",lambda m:m["catalog"][1]["requires"][0].update(capability="invented"),False,"capability_scope_unproved:a")
    def semantic(m):m["catalog"][1]["contract"]["entradas"][0]["semantic"]="metric:inches";reproof(m,1);repin(m,2,1)
    add("unit_mismatch",semantic,False,"semantic_incompatible:a")
    add("mapping_missing",lambda m:m["catalog"][1]["requires"][0].update(map=[]),False,"semantic_mapping_missing:a")
    add("mapping_nonexistent",lambda m:m["catalog"][1]["requires"][0].update(map=[{"from":"other","to":"x"}]),False,"semantic_incompatible:a")
    add("transport_wrong",lambda m:m["catalog"][1].update(transport="binary"),False,"cross_runtime_transport:a")
    add("provider_missing",lambda m:m["catalog"][1]["requires"][0].update(provider="absent"),False,"provider_missing")
    add("cycle",lambda m:m["catalog"][0].update(requires=[edge(m["catalog"][2])]),False,"dependency_cycle")
    def integer(m):m["catalog"][0]["contract"]["saidas"][0]["max_abs"]=2**54;reproof(m,0);repin(m,1,0)
    add("integer_precision",integer,False,"integer_range_unproved:a",kind="inteiro")
    add("pin_stale",lambda m:m["catalog"][1]["requires"][0].update(artifact_sha256="0"*64),False,"dependency_pin_mismatch:a")
    return cases
class PactoTests(unittest.TestCase):
    def test_blind_matrix(self):
        rows=[]
        for name,m,trust,expected,reason in fixture_cases():
            with self.subTest(name=name):
                base=all(not baseline(n["contract"]) for n in m["catalog"])
                r=run(m,trust)
                pred=r["targets"]["c"]=="resolved_candidate"
                self.assertEqual(pred,expected)
                if reason:self.assertTrue(any(reason in x["reasons"] for x in r["nodes"].values()))
                self.assertFalse(r["execution"]);self.assertFalse(r["promotion"])
                self.assertTrue(check_receipt(r,r["receipt_sha256"]))
                rows.append(dict(case=name,expected=expected,baseline_shape_pass=base,pacto_candidate_pass=pred))
        metrics={"fixture_rows":rows,"baseline_expected_matches":sum(x["expected"]==x["baseline_shape_pass"] for x in rows),"pacto_expected_matches":sum(x["expected"]==x["pacto_candidate_pass"] for x in rows),"baseline_false_accepts":sum(not x["expected"] and x["baseline_shape_pass"] for x in rows),"pacto_false_accepts":sum(not x["expected"] and x["pacto_candidate_pass"] for x in rows)}
        print("MATRIX "+json.dumps(metrics,sort_keys=True))
    def test_cascade(self):
        m=fixture();m["catalog"][0].pop("license");r=run(m)
        self.assertEqual(r["nodes"]["a"]["state"],"abstain")
        self.assertIn("dependency_blocked:a",r["nodes"]["b"]["reasons"])
        self.assertIn("dependency_blocked:b",r["nodes"]["c"]["reasons"])
    def test_receipt_determinism(self):
        m=fixture();a=run(m);b=run(copy.deepcopy(m));self.assertEqual(a,b)
        self.assertEqual(a["resolution_order"],["a","b","c"])
    def test_changed_dependency_requalification(self):
        m=fixture();before=run(m);n=m["catalog"][0]
        # New inert artifact + valid new proof + refreshed dependent pin: static compatibility now valid.
        data=b"new artifact";h=hash_bytes(data);m["artifact_blobs"][h]=base64.b64encode(data).decode();n["artifact_sha256"]=h
        reproof(m,0);repin(m,1,0)
        self.assertEqual(run(m)["targets"]["c"],"resolved_candidate")
        after=run(m,previous=before,previous_sha=before["receipt_sha256"])
        self.assertEqual(after["requalification_required"],["a","b","c"]);self.assertEqual(after["targets"]["c"],"abstain")
    def test_mutated_previous_refused(self):
        m=fixture();previous=run(m);expected=previous["receipt_sha256"];previous["promotion"]=True
        with self.assertRaises(ValueError):run(m,previous=previous,previous_sha=expected)
    def test_existing_contract_regression(self):
        result=[]
        for name in ("eco","metron","janus","veredito","aprendiz"):
            raw=(ROOT/"motores"/name/"0.1.0/motor.json").read_bytes();c=json.loads(raw)
            old=not baseline(c);new=valid_contract(c)
            result.append({"motor":name,"baseline_valid":old,"pacto_shape_valid":new,"sha256":hash_bytes(raw)})
            self.assertTrue(old);self.assertTrue(new)
        print("REGRESSION "+json.dumps(result,sort_keys=True))
if __name__=="__main__":unittest.main()
