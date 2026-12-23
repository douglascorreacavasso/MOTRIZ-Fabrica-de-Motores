"""Independent new GAIA context holdout; policy selected only from training archive."""
import sys,os,json,subprocess
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent;r=Path(os.getenv("GAIA_REPO",D.parent));sys.path.insert(0,str(r))
from genesis.physics import simulate,evolve
from genesis.coverage_selection import archive,choose
stage={"short":(272,[]),"long":(298,[]),"barrier":(364,[(335,280,347,390)]),"ceiling":(286,[(170,296,390,306)])}
env=os.environ.copy();env.setdefault("GAIA_CHILD_DIR",str(r/"children"))
def reference(frames,name):
 goal,extra=stage[name];blocks=[(0,400,800,450)]+extra;hits=[];final=None
 for i,fr in enumerate(frames):
    x=[240+100*v[0] for v in fr];y=[380-100*v[1] for v in fr]
    if any(min(x)<b[2] and max(x)>b[0] and min(y)<b[3] and max(y)>b[1] for b in blocks):hits.append(i)
    final=sum(x)/4
 return hits,final,bool(not hits and final>=goal)
def review(payload):
 q=subprocess.run(["node",str(r/"gaia_review_v2.cjs")],input=json.dumps(payload),text=True,capture_output=True,env=env)
 return q.returncode,json.loads(q.stdout)
rows=[];archives=[]
for seed in [877,911,971,1013,1061,1097]:
    a=archive(seed);direct=evolve(method="own",seed=seed,population=8,generations=6,device="numpy",steps=300)
    assert np.array_equal(a["champion"],direct["genome"]) and a["baseline"]["scores"][1]==direct["best_m"]
    assert (a["primary_evals"],a["diagnostic_evals"])==(56,24)
    archives.append({"seed":seed,"archive_size":len(a["archive"]),"baseline_scores":a["baseline"]["scores"]})
    for f in (.24,.73,1.28):
        for n,(goal,_) in stage.items():
            selected=choose(a,f,(goal-240)/100)
            for mode,gen in [("A",a["champion"]),("B",selected["genome"])]:
                sim=simulate(np.array(gen)[None,:],device="numpy",steps=300,friction=f,trace=True)
                frames=sim["frames"]+[sim["positions"][0]]
                payload={"origin":"synthetic","schema":"gaia.virtual-sampled-path/1","frames":frames,"stage":n}
                rc,result=review(payload);assert rc==0 and result["state"]=="measured_sampled",result
                hit,end,good=reference(frames,n);assert hit==result["hit_samples"] and abs(end-result["finalX"])<1e-9 and good==result["completed_sampled"]
                rows.append({"seed":seed,"friction":f,"stage":n,"mode":mode,"completed":good,"hit_samples":len(hit),"finalX":end,"decision":selected["decision"] if mode=="B" else "baseline","virtual_displacement":sim["fitness"][0]})
            if seed==877 and f==.24 and n=="short":(D/"example.json").write_text(json.dumps(payload,separators=(",",":")))
    print("seed",seed,flush=True)
key=lambda v:(v["seed"],v["friction"],v["stage"])
A={key(v):v for v in rows if v["mode"]=="A"};B={key(v):v for v in rows if v["mode"]=="B"}
metric={"scenarios_per_arm":len(A),"A_completed":sum(v["completed"] for v in A.values()),"B_completed":sum(v["completed"] for v in B.values()),"B_lost":sum(A[k]["completed"] and not B[k]["completed"] for k in A),"B_new":sum(B[k]["completed"] and not A[k]["completed"] for k in A),"B_alternatives":sum(v["decision"]=="training_coverage_dominates" for v in B.values())};metric["B_gain"]=metric["B_completed"]-metric["A_completed"]
p=json.loads((D/"example.json").read_text());guards={}
for n,v in [("origin",dict(p,origin="real")),("stage",dict(p,stage="unsupported")),("frames",dict(p,frames=p["frames"][:-1]))]:
 rc,out=review(v);guards[n]=rc!=0 and out["state"]=="abstain"
assert all(guards.values())
checks={"gain":metric["B_gain"]>=1,"max_lost":metric["B_lost"]<=1,"reference":True,"budgets_equal":True,"native_exact":True,"guards":all(guards.values())}
receipt={"metrics":metric,"checks":checks,"gate":all(checks.values()),"cases":rows,"archives":archives,"guards":guards,"scope":"sampled static authored layout, training-only policy portfolio; no real game/hardware"}
(D/"receipt.json").write_text(json.dumps(receipt,indent=2));print(json.dumps({k:v for k,v in receipt.items() if k not in ("cases","archives")},indent=2))
if not receipt["gate"]:sys.exit(2)
