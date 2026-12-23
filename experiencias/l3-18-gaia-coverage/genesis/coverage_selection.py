"""Virtual synthetic scenario review: conservative training-only policy portfolio."""
import math
import numpy as np
from .physics import DIM,simulate
FRICTIONS=(.32,.8,1.09)
TARGETS=(.30,.50,.70)

def archive(seed):
    if type(seed) is not int or not 0<=seed<2**32:raise ValueError("seed")
    rng=np.random.default_rng(seed);pop=rng.uniform(-1,1,(8,DIM));scores=np.array(simulate(pop,device="numpy",steps=300)["fitness"]);primary=8;diag=0
    ix=int(scores.argmax());best=float(scores[ix]);champ=pop[ix].copy();records={}
    for _ in range(6):
        trial=np.clip(pop[rng.integers(0,8,8)]+rng.normal(0,.20,pop.shape),-1,1)
        score=np.array(simulate(trial,device="numpy",steps=300)["fitness"]);primary+=8
        j=int(score.argmax())
        if float(score[j])>best:best=float(score[j]);champ=trial[j].copy()
        ordered=sorted([(float(v),g.copy()) for v,g in zip(score,trial)]+[(best,champ.copy())],key=lambda a:-a[0])
        # Always measure champion and best distinct trial, exact fixed diagnostic budget.
        chosen=[(best,champ.copy())]+[next((v,g) for v,g in ordered if not np.array_equal(g,champ))]
        batch=np.array([v[1] for v in chosen]);lo=simulate(batch,device="numpy",steps=300,friction=FRICTIONS[0])["fitness"];hi=simulate(batch,device="numpy",steps=300,friction=FRICTIONS[2])["fitness"];diag+=4
        for j,(v,g) in enumerate(chosen):records[tuple(map(float,g))]={"genome":g.tolist(),"scores":[float(lo[j]),v,float(hi[j])]}
        better=score>scores;pop[better]=trial[better];scores[better]=score[better]
    assert primary==56 and diag==24
    return {"champion":champ.tolist(),"baseline":records[tuple(map(float,champ))],"archive":list(records.values()),"primary_evals":primary,"diagnostic_evals":diag}

def coverage(scores):return tuple(s>=goal for s in scores for goal in TARGETS)
def envelope(scores,friction):
    if friction<=FRICTIONS[0]:return scores[0]
    if friction>=FRICTIONS[-1]:return scores[-1]
    for i in range(2):
        if FRICTIONS[i]<=friction<=FRICTIONS[i+1]:return min(scores[i:i+2])
    raise ValueError("friction")
def choose(a,friction,target):
    if not isinstance(friction,(int,float)) or not isinstance(target,(int,float)) or not math.isfinite(friction) or not math.isfinite(target) or not 0<=friction<=2 or not 0<target<=2:raise ValueError("virtual context bounds")
    base=a["baseline"];s=base["scores"];c=coverage(s);env=envelope(s,friction)
    if env>=target:return {"genome":base["genome"],"decision":"baseline_estimated_meets","train_envelope":env}
    options=[]
    for v in a["archive"]:
        b=v["scores"];q=coverage(b);estimate=envelope(b,friction)
        if any(x and not y for x,y in zip(c,q)) or sum(q)<=sum(c) or b[1]<s[1]-.10 or min(b)<min(s)-.02 or estimate<target or estimate<env+.02:continue
        options.append((estimate,sum(q),min(b),v))
    if not options:return {"genome":base["genome"],"decision":"baseline_no_dominant_measured_alternative","train_envelope":env}
    v=sorted(options,key=lambda x:(-x[0],-x[1],-x[2],x[3]["genome"]))[0]
    return {"genome":v[3]["genome"],"decision":"training_coverage_dominates","train_envelope":v[0],"baseline_envelope":env}
