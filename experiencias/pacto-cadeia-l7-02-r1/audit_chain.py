"""PACTO R1: static projection of published chain. No motor import/execution.
Reads exact git blobs from pinned authorized checkouts; verifies blob identity and raw SHA256.
"""
import argparse,base64,copy,hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"pacto-r1"))
from pacto import evaluate,sha,hash_bytes,valid_contract,check_receipt

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],timeout=30)
def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def verify_blob(data,expected):
    if git_blob(data)!=expected:raise ValueError("git blob origin mismatch")
    return hash_bytes(data)
def read_pinned(root,spec):
    checkout=root/spec["checkout"]
    head=git(checkout,"rev-parse","HEAD").decode().strip()
    if head!=spec["ref"]:raise ValueError("checkout origin mismatch")
    tree_blob=git(checkout,"rev-parse",head+":"+spec["path"]).decode().strip()
    if tree_blob!=spec["git_blob_sha1"]:raise ValueError("tree blob mismatch")
    data=git(checkout,"cat-file","blob",tree_blob)
    raw=verify_blob(data,tree_blob)
    return data,dict(spec,raw_sha256=raw,bytes=len(data))
def old_digest(x):
    return hash_bytes(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode())
def compare_declared(data,declared):
    return {"declared_sha256":declared,"raw_matches":hash_bytes(data)==declared,"lf_matches_diagnostic_only":hash_bytes(data.replace(b"\r\n",b"\n"))==declared,"crlf_matches_diagnostic_only":hash_bytes(data.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n"))==declared}
def manifest_chain(raw,pins):
    p=json.loads(raw["l531-receipt"]);lab=json.loads(raw["l607-receipt"]);laudo=json.loads(raw["l702-receipt"])
    mani=json.loads(raw["l607-source-manifest"]);inte=json.loads(raw["l501-source-manifest"])
    l501=json.loads(raw["l501-receipt"]);rip=json.loads(raw["l603-receipt"])
    accepted=[h for h in lab["hypotheses"] if h["state"]=="reviewed_hypothesis"]
    prem=[m for m in p["manifests"]]+[h["candidate_manifest"] for h in accepted]
    source_bind=[]
    for i,m in enumerate(prem):
        for pp in m["prerequisites"]:
            slug=pp["slug"];expected_version={"diafragma":"0.1.0","metron":"0.1.2","integrador-das-quatro-fabricas":"0.1.0"}.get(slug)
            source_bind.append({"manifest":i,"slug":slug,"version_matches":pp["version"]==expected_version,"source_manifest_hash_matches":pp["source_manifest_sha256"]==old_digest(pins[slug])})
    pin_subset=pins["integrador-das-quatro-fabricas"]
    excerpt_checks={name:pin_subset.get(name)==d.get("excerpt_sha256",d.get("source_sha256")) for name,d in inte.items()}
    p_manifest_sha=[old_digest(m) for m in p["manifests"]]
    p_receipts=[c["manifest_sha256"] for c in p["cases"] if c["manifest_sha256"]]
    l_manifest_sha=[old_digest(h["candidate_manifest"]) for h in accepted]
    l_receipts=[h["candidate"]["manifest_sha256"] for h in accepted]
    return {
      "l501":{"shape_contract":valid_contract(json.loads(raw["l501-contract"])),"registered_version":l501["registered_version"],"state":l501["registered_state"],"active":l501["active"],"native_proof":bool(l501["native_proof"]["aprovado"]),"native_cases":len(l501["native_proof"]["provas"]),"direct_checks":sum(v is True for v in l501["checks"].values()),"review_only":True},
      "l531":{"review_gate":p["gate"],"cases":len(p["cases"]),"manifest_count":len(p["manifests"]),"manifest_hashes_match":p_manifest_sha==p_receipts,"manifest_hash_pairs":[{"computed_from_published":x,"declared_in_case":y,"matches":x==y} for x,y in zip(p_manifest_sha,p_receipts)],"catalog_unchanged":p["checks"]["catalog_unchanged"],"active":False},
      "l607":{"review_gate":lab["gate"],"checks":sum(v is True for v in lab["checks"].values()),"accepted":len(accepted),"manifest_hashes_match":l_manifest_sha==l_receipts,"frozen_hashes_match":all(old_digest(x["frozen"])==x["frozen_sha256"] for x in accepted),"active":False},
      "l603":{"review_gate":rip["gate"],"checks":sum(v is True for v in rip["checks"].values()),"fixture_files":len(rip["manifest"]["files"]),"fixture_bytes":rip["manifest"]["bytes"],"source_only":True,"full_gate":False},
      "l702":{"historical_state":laudo["gate"]["state"],"historical_blockers":laudo["gate"]["blocked_or_rejected"],"limited":laudo["gate"]["limited"],"homologated":laudo["whole_system_homologated"],"accepted_manifest_hashes_match":l_manifest_sha==laudo["accepted_hypothesis_manifest_sha256"]},
      "source_pin_manifests_identical":pins==mani["registered_source_pins"],
      "prerequisite_bindings":source_bind,
      "excerpt_manifest_pin_agreement":excerpt_checks,
      "declared_raw_checks":{
        "l501_contract":compare_declared(raw["l501-contract"],pin_subset["motor.json"]),
        "l501_artifact":compare_declared(raw["l501-artifact"],pin_subset["motor.py"]),
        "l531_artifact":compare_declared(raw["l531-artifact"],mani["review_adapter_sha256"]),
        "historical_l531_receipt":compare_declared(raw["l531-receipt"],laudo["dependencies"]["L5-31"]["local_receipt_sha256"]),
        "historical_l607_receipt":compare_declared(raw["l607-receipt"],laudo["dependencies"]["L6-07"]["local_receipt_sha256"]),
        "historical_l603_receipt":{"available":False,"declared_local_sha256":laudo["dependencies"]["L6-03"]["local_receipt_sha256"],"note":"New RIP source-only receipt is separate, never substituted for historical byte hash."}
      }
    }
def overlay(raw,meta,observations):
    c501=json.loads(raw["l501-contract"])
    catalog=[];blobs={}
    for key,runtime,contract,kind in (
      ("l501","python",c501,"actual motor.py observed, package dependency excerpts not republished"),
      ("l531","python",{},"review adapter source, no formal motor contract found"),
      ("l607","python",{},"discovery adapter source, no formal motor contract found"),
      ("l603","node",{},"RIP Oficina source API, no formal motor contract found"),
      ("l702","python",{},"review script; not actual full megazord artifact")):
        a=raw[key+"-artifact"];digest=hash_bytes(a);blobs[digest]=base64.b64encode(a).decode()
        n={"id":key,"runtime":runtime,"transport":None,"contract":contract,"license":contract.get("licenca"),"artifact_sha256":digest,"proofs":[],"requires":[],"origin":{"source":meta[key+"-artifact"],"receipt":meta[key+"-receipt"],"kind":kind},"observed_scope":observations[key]}
        catalog.append(n)
    d={n["id"]:n for n in catalog}
    def dependency(provider,explicit_501_version=False):
        n=d[provider];e={"provider":provider,"artifact_sha256":n["artifact_sha256"],"map":[]}
        if explicit_501_version:
            # Original manifests require exact 0.1.0. PACTO's [0.1.0,0.1.1) expresses exact stable patch.
            e.update(min_version="0.1.0",max_exclusive="0.1.1")
            if observations["declared_raw_checks"]["l501_contract"]["raw_matches"]:e["contract_sha256"]=sha(n["contract"])
        return e
    d["l531"]["requires"]=[dependency("l501",True)]
    d["l607"]["requires"]=[dependency("l531"),dependency("l501",True)]
    d["l702"]["requires"]=[dependency("l531"),dependency("l607"),dependency("l603")]
    # Explicitly no formal minting of proof authority/transport/semantic mapping from narrative receipts.
    return {"catalog":catalog,"artifact_blobs":blobs,"targets":["l702"]}
def run(m,**kw):return evaluate(m,trusted_receipts=[],allowed_licenses=[],**kw)
def check(m,baseline,raw,specs):
    result={}
    graph_expected={"l501":[],"l531":["l501"],"l607":["l501","l531"],"l603":[],"l702":["l531","l603","l607"]}
    result["exact_chain_dag"]=baseline["graph"]=={k:sorted(v) for k,v in graph_expected.items()}
    result["explicit_abstention_all"]=all(x["state"]=="abstain" for x in baseline["nodes"].values()) and baseline["targets"]["l702"]=="abstain"
    result["no_execution_or_promotion"]=not baseline["execution"] and not baseline["promotion"]
    result["receipt_hash_valid"]=check_receipt(baseline,baseline["receipt_sha256"])
    # Raw mutation must fail exact Git blob verification.
    try:verify_blob(raw["l531-receipt"]+b" ",specs["l531-receipt"]["git_blob_sha1"]);result["raw_receipt_tamper_refused"]=False
    except ValueError:result["raw_receipt_tamper_refused"]=True
    try:verify_blob(raw["l501-artifact"],"0"*40);result["wrong_origin_blob_refused"]=False
    except ValueError:result["wrong_origin_blob_refused"]=True
    x=copy.deepcopy(m);n=x["catalog"][0];n["contract"]["versao"]="0.0.0"
    r=run(x,previous=baseline,previous_sha=baseline["receipt_sha256"])
    expected=["l501","l531","l607","l702"]
    result["wrong_version_and_cascade"]=r["requalification_required"]==expected and "version_incompatible:l501" in r["nodes"]["l531"]["reasons"]
    x=copy.deepcopy(m);a=x["catalog"][0]["artifact_sha256"];x["artifact_blobs"][a]=base64.b64encode(b"unauthorized mutated artifact").decode()
    r=run(x)
    result["artifact_tamper_blocks_chain"]="artifact_missing_or_hash_mismatch" in r["nodes"]["l501"]["reasons"] and "dependency_blocked:l501" in r["nodes"]["l531"]["reasons"] and r["targets"]["l702"]=="abstain"
    x=copy.deepcopy(m);x["catalog"][0]["origin"]["source"]["ref"]="unverified-origin"
    r=run(x,previous=baseline,previous_sha=baseline["receipt_sha256"])
    result["changed_origin_requalification"]=r["requalification_required"]==expected and not r["execution"]
    x=copy.deepcopy(m);x["catalog"][3]["origin"]["receipt"]["raw_sha256"]="0"*64
    r=run(x,previous=baseline,previous_sha=baseline["receipt_sha256"])
    result["changed_rip_receipt_invalidates_l7_only"]=r["requalification_required"]==["l603","l702"] and not r["execution"]
    old=copy.deepcopy(baseline);old["promotion"]=True
    try:run(m,previous=old,previous_sha=baseline["receipt_sha256"]);result["altered_overlay_receipt_refused"]=False
    except ValueError:result["altered_overlay_receipt_refused"]=True
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--checkouts",type=Path,required=True);p.add_argument("--out",type=Path,required=True);q=p.parse_args()
    specs=json.loads((HERE/"sources.json").read_text(encoding="utf8"));raw={};meta={}
    for spec in specs:raw[spec["key"]],meta[spec["key"]]=read_pinned(q.checkouts.resolve(),spec)
    pins=json.loads(raw["l531-pins"]);obs=manifest_chain(raw,pins)
    m=overlay(raw,meta,obs);baseline=run(m)
    tests=check(m,baseline,raw,{x["key"]:x for x in specs})
    expected_checks={
      "source_pin_manifests_identical":obs["source_pin_manifests_identical"],
      "prerequisite_bindings_all_match":all(x["version_matches"] and x["source_manifest_hash_matches"] for x in obs["prerequisite_bindings"]),
      "excerpt_manifest_pins_all_match":all(obs["excerpt_manifest_pin_agreement"].values()),
      "l531_manifest_hashes_match":obs["l531"]["manifest_hashes_match"],
      "l607_manifest_hashes_match":obs["l607"]["manifest_hashes_match"] and obs["l607"]["frozen_hashes_match"],
      "l702_historical_accepted_manifests_match":obs["l702"]["accepted_manifest_hashes_match"],
      "historical_l7_not_promoted":obs["l702"]["historical_state"]=="blocked_main" and not obs["l702"]["homologated"],
    }
    report={"scope":"Static Git provenance + PACTO overlay, no execution. Exact published Git blobs vs declared local raw hashes; normalized comparisons diagnostic only. No authority/licensing or formal edge semantics invented.","sources":meta,"observations":obs,"overlay_receipt":baseline,"adversarial_checks":tests,"cross_receipt_checks":expected_checks}
    report["passed"]=all(tests.values()) and all(expected_checks.values())
    q.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"passed":report["passed"],"verified_git_blobs":len(meta),"l531_manifest_hash_pairs":obs["l531"]["manifest_hash_pairs"],"checks":tests,"cross_receipt_checks":expected_checks,"raw_pin_checks":obs["declared_raw_checks"],"states":baseline["nodes"],"target":baseline["targets"],"receipt_sha256":baseline["receipt_sha256"]},ensure_ascii=False))
    if not report["passed"]:raise SystemExit(1)
if __name__=="__main__":main()
