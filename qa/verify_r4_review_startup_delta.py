"""Verify exact scope against audited MOTRIZ R4 parent from Git objects."""
import subprocess,json,pathlib
BASE="5000162dce4d8d74a6f12ecad5852ce33422166c"
ALLOWED={"motriz/servidor.py","motriz/contract_review_service.py","qa/native_contract_review_startup_fixture.py","qa/supermotor-r1/test_entrypoint_campaign_r2.py","qa/verify_r4_review_startup_delta.py",".github/workflows/review-startup-r4-candidate.yml","docs/review-startup-r4-candidate.md"}
def tree(ref):
 out={}
 for item in subprocess.check_output(["git","ls-tree","-r","-z",ref]).split(b"\0"):
  if not item:continue
  h,n=item.split(b"\t",1);out[n.decode()]=h.decode()
 return out
a,b=tree(BASE),tree("HEAD");changed={k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
assert changed==ALLOWED and not a.keys()-b.keys(),(changed,ALLOWED)
assert not any(k.startswith(("dados/","motores/","experiencias/")) for k in changed)
pathlib.Path("qa-review-startup-preservation.json").write_text(json.dumps({"base":BASE,"changed":sorted(changed),"deleted":0,"preserved":len(a)-sum(k in a for k in changed),"release":False}))
