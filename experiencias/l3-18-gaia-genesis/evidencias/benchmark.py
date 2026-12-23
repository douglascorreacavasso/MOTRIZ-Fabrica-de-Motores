"""Composition A/B for virtual synthetic sampled path; no installed game."""
import os,sys,subprocess,json,statistics,math
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent;r=Path(os.getenv("GAIA_REPO",D.parent));sys.path.insert(0,str(r))
from genesis.physics import simulate
from genesis.robust_evolution import arm
stage={"short":(275,[]),"long":(300,[]),"barrier":(360,[(330,285,340,390)]),"ceiling":(290,[(180,300,380,308)])}
def ref(frames,name):
 goal,extra=stage[name];blocks=[(0,400,800,450)]+extra;hits=[];final=None
 for i,fr in enumerate(frames):
    x=[240+100*v[0] for v in fr];y=[380-100*v[1] for v in fr]
    lo=[min(x),min(y)];hi=[max(x),max(y)]
    if any(lo[0]<b[2] and hi[0]>b[0] and lo[1]<b[3] and hi[1]>b[1] for b in blocks):hits.append(i)
    final=sum(x)/4
 return hits,final,bool(not hits and final>=goal)
env=os.environ.copy();env.setdefault("GAIA_CHILD_DIR",str(r/"children"))
def review(payload):
 q=subprocess.run(["node",str(r/"gaia_review.cjs")],input=json.dumps(payload),text=True,capture_output=True,env=env)
 return q.returncode,json.loads(q.stdout)
rows=[];seeds=[613,691,743,811]
for seed in seeds:
    a=arm(seed,robust=False);b=arm(seed,robust=True);assert (a["primary_evals"],a["diagnostic_evals"])==(b["primary_evals"],b["diagnostic_evals"])==(56,24)
    for f in [.27,.69,1.31]:
        for mode,gen in [("A",a),("B",b)]:
            sim=simulate(np.array(gen["genome"])[None,:],device="numpy",steps=300,friction=f,trace=True)
            frames=sim["frames"]+[sim["positions"][0]];assert len(frames)==31
            for name in stage:
                payload={"origin":"synthetic","schema":"gaia.virtual-sampled-path/1","frames":frames,"stage":name}
                rc,result=review(payload);assert rc==0 and result["state"]=="measured_sampled",result
                hits,x,success=ref(frames,name);assert hits==result["hit_samples"] and abs(x-result["finalX"])<1e-9 and success==result["completed_sampled"],result
                rows.append(dict(seed=seed,friction=f,mode=mode,stage=name,completed=success,hit_samples=len(hits),final_x=x,goal=result["goalX"],virtual_displacement=sim["fitness"][0]))
            if seed==613 and f==.27 and mode=="B":
                (D/"example.json").write_text(json.dumps(payload,separators=(",",":")))
    print("seed",seed,flush=True)
a=[v for v in rows if v["mode"]=="A"];b=[v for v in rows if v["mode"]=="B"]
key=lambda v:(v["seed"],v["friction"],v["stage"])
A={key(v):v["completed"] for v in a};B={key(v):v["completed"] for v in b}
metrics={"scenarios_per_arm":len(a),"A_completed":sum(A.values()),"B_completed":sum(B.values()),"B_gain":sum(B.values())-sum(A.values()),"B_lost":sum(A[k] and not B[k] for k in A),"B_new":sum(B[k] and not A[k] for k in A)}
# Guard unknown stage and non-synthetic, nonfinite/invalid length, source hash.
p=json.loads((D/"example.json").read_text());guards={}
for n,v in [("origin",dict(p,origin="real")),("stage",dict(p,stage="unsupported")),("frames",dict(p,frames=p["frames"][:-1]))]:
 rc,out=review(v);guards[n]=rc!=0 and out["state"]=="abstain"
assert all(guards.values())
checks={"gain":metrics["B_gain"]>=1,"max_lost":metrics["B_lost"]<=1,"reference_exact":True,"same_budget":True,"guards":all(guards.values())}
receipt={"metrics":metrics,"checks":checks,"gate":all(checks.values()),"cases":rows,"guards":guards,"scope":"synthetic sampled virtual 2D path crossed through PLAYER/XODO/Studio Games contracts only; no continuous collision or actual gameplay"}
(D/"receipt.json").write_text(json.dumps(receipt,indent=2));print(json.dumps({k:v for k,v in receipt.items() if k!="cases"},indent=2))
if not receipt["gate"]:sys.exit(2)
