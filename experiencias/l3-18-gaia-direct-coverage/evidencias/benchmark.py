"""Frozen independent holdout evaluation."""
import sys,json,os,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent;r=D.parent;sys.path.insert(0,str(r))
import numpy as np
from genesis.coverage_train import train,trace,measured
from genesis.physics import evolve
STAGES={"short":(273,[]),"long":(297,[]),"barrier":(366,[(338,278,350,391)]),"ceiling":(288,[(176,295,385,305)])}
def ref(frames,name):
    goal,extra=STAGES[name];blocks=[(0,400,800,450)]+extra;hits=[];final=None
    for i,fr in enumerate(frames):
        x=[240+100*v[0] for v in fr];y=[380-100*v[1] for v in fr]
        if any(min(x)<b[2] and max(x)>b[0] and min(y)<b[3] and max(y)>b[1] for b in blocks):hits.append(i)
        final=sum(x)/4
    return hit if False else (hits,final,bool(not hits and final>=goal))
def check(frames):
    env=os.environ.copy();env["GAIA_CHILD_DIR"]=str(r/"children")
    p=[{"origin":"synthetic","schema":"gaia.virtual-sampled-path/1","stage":n,"frames":frames} for n in STAGES]
    q=subprocess.run(["node",str(r/"review_batch.cjs")],input=json.dumps(p),text=True,capture_output=True,env=env,timeout=30)
    assert q.returncode==0,q.stdout
    out=json.loads(q.stdout)
    for n,v in zip(STAGES,out):
        h,x,g=ref(frames,n)
        assert v["state"]=="measured_sampled" and h==v["hit_samples"] and abs(x-v["finalX"])<1e-9 and g==v["completed_sampled"]
    return out,p[0]
rows=[];archives=[]
for seed in [1213,1289,1327,1409,1481,1531]:
    a=train(seed);b=train(seed,True);e=evolve(method="own",seed=seed,population=8,generations=6,device="numpy",steps=300)
    assert np.array_equal(a["champion"],e["genome"]) and abs(a["best"]-e["best_m"])<1e-12
    assert a["budget"]==b["budget"]==[56,24]
    archives.append({"seed":seed,"A":{k:v for k,v in a.items() if k!="champion"},"B":{k:v for k,v in b.items() if k!="champion"}})
    for f in (.29,.62,1.34):
        for mode,t in [("A",a),("B",b)]:
            score,frames=trace(t["selected"]["genome"],f);out,example=check(frames)
            for v in out:rows.append(dict(seed=seed,mode=mode,friction=f,stage=v["stage"],completed=v["completed_sampled"],finalX=v["finalX"],hit_samples=len(v["hit_samples"]),score=score))
            if seed==1213 and mode=="A" and f==.29:(D/"example.json").write_text(json.dumps(example))
    print("seed",seed,"switches",b["switches"],flush=True)
key=lambda v:(v["seed"],v["friction"],v["stage"])
A={key(v):v for v in rows if v["mode"]=="A"};B={key(v):v for v in rows if v["mode"]=="B"}
m={"A_completed":sum(v["completed"] for v in A.values()),"B_completed":sum(v["completed"] for v in B.values()),"B_lost":sum(A[k]["completed"] and not B[k]["completed"] for k in A),"B_new":sum(not A[k]["completed"] and B[k]["completed"] for k in A),"scenarios_per_arm":len(A)};m["gain"]=m["B_completed"]-m["A_completed"]
p=json.loads((D/"example.json").read_text());env=os.environ.copy();env["GAIA_CHILD_DIR"]=str(r/"children");guards={}
for k,v in [("origin",dict(p,origin="real")),("stage",dict(p,stage="unsupported")),("frames",dict(p,frames=p["frames"][:-1]))]:
    q=subprocess.run(["node",str(r/"gaia_review_v3.cjs")],input=json.dumps(v),text=True,capture_output=True,env=env);guards[k]=q.returncode!=0 and json.loads(q.stdout)["state"]=="abstain"
checks={"gain":m["gain"]>=1,"max_lost":m["B_lost"]<=1,"native_exact":True,"reference":True,"equal_budget":True,"guards":all(guards.values())}
out=dict(metrics=m,checks=checks,gate=all(checks.values()),cases=rows,archives=archives,guards=guards,scope="virtual sampled static stage review only")
(D/"receipt.json").write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k not in ("cases","archives")},indent=2))
sys.exit(0 if out["gate"] else 2)
