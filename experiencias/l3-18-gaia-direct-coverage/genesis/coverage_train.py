"""Direct virtual training-coverage archive; test data never passed to learner."""
import os,json,subprocess
from pathlib import Path
import numpy as np
from .physics import DIM,simulate
ROOT=Path(__file__).resolve().parent.parent
STAGES=("tshort","tlong","tbarrier","tceiling")
F=(.30,.8,1.12)
def trace(g,f):
    s=simulate(np.array(g)[None,:],device="numpy",steps=300,friction=f,trace=True)
    return float(s["fitness"][0]),s["frames"]+[s["positions"][0]]
def measured(frames,stages=STAGES):
    env=os.environ.copy();env["GAIA_CHILD_DIR"]=str(ROOT/"children")
    payload=[{"origin":"synthetic","schema":"gaia.virtual-sampled-path/1","stage":n,"frames":t} for t in frames for n in stages]
    p=subprocess.run(["node",str(ROOT/"review_batch.cjs")],input=json.dumps(payload),text=True,capture_output=True,env=env,timeout=30)
    if p.returncode:raise ValueError(p.stdout)
    rows=json.loads(p.stdout)
    if any(x["state"]!="measured_sampled" for x in rows):raise ValueError("unmeasurable training layout")
    return tuple(v["completed_sampled"] for v in rows)
def eligible(a,b):
    return sum(a["coverage"])>sum(b["coverage"]) and all(not y or x for x,y in zip(a["coverage"],b["coverage"])) and a["scores"][1]>=b["scores"][1]-.10
def pick(records,base):
    options=[v for v in records.values() if eligible(v,base)]
    return max(options,key=lambda v:(sum(v["coverage"]),min(v["scores"]),float(np.linalg.norm(np.array(v["genome"])-base["genome"])))) if options else base
def train(seed,adaptive=False):
    rng=np.random.default_rng(seed);pop=rng.uniform(-1,1,(8,DIM))
    def batch(arr):
        q=[trace(g,.8) for g in arr];return np.array([v[0] for v in q]),[v[1] for v in q]
    scores,frames=batch(pop);primary=8;diag=0;ix=int(scores.argmax());best=float(scores[ix]);champ=pop[ix].copy();champ_frames=frames[ix];records={};switches=0
    for _ in range(6):
        parents=pop[rng.integers(0,8,8)].copy()
        if adaptive and records:
            current=records[tuple(map(float,champ))]
            chosen=pick(records,current)
            if chosen is not current:parents[:2]=np.array(chosen["genome"]);switches+=1
        trial=np.clip(parents+rng.normal(0,.20,pop.shape),-1,1)
        score,traces=batch(trial);primary+=8
        j=int(score.argmax())
        if float(score[j])>best:best=float(score[j]);champ=trial[j].copy();champ_frames=traces[j]
        options=[i for i,g in enumerate(trial) if not np.array_equal(g,champ)]
        top=max(score[i] for i in options)
        i=max((i for i in options if score[i]>=top-.15),key=lambda i:float(np.linalg.norm(trial[i]-champ)))
        for g,v,t in [(champ,best,champ_frames),(trial[i],float(score[i]),traces[i])]:
            lo,lt=trace(g,F[0]);hi,ht=trace(g,F[2]);diag+=2
            records[tuple(map(float,g))]={"genome":g.tolist(),"coverage":measured([lt,t,ht]),"scores":[lo,v,hi]}
        better=score>scores;pop[better]=trial[better];scores[better]=score[better]
    base=records[tuple(map(float,champ))]
    selected=pick(records,base) if adaptive else base
    assert primary==56 and diag==24
    return {"champion":champ.tolist(),"best":best,"selected":selected,"base":base,"switches":switches,"budget":[primary,diag],"archive_size":len(records)}
