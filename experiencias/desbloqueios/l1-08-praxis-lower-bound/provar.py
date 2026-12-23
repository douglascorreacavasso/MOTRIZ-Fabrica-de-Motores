from pathlib import Path
import sys,json,time,math,hashlib,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PR=BASE/'L1-08-praxis-candidato';G=BASE/'perfil-motriz-n0'/'motores'/'garra'/'0.1.0'
sys.path[:0]=[str(PR),str(G),str(BASE/'deps-numpy-audit')]
from praxis.core import Scene,Circle,Plan,PlanError,plan_task,verify,validate_scene,ik,dist,edge
import numpy as np
s=importlib.util.spec_from_file_location('garra_pure',G/'motor.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
def alternative(scene,seed):
    validate_scene(scene);starts,ends=ik(scene.source,scene.lengths),ik(scene.target,scene.lengths)
    if not starts or not ends:raise PlanError('no candidate')
    # Exact Euclidean joint-space lower bound on allowed discrete endpoint pairs.
    scored=sorted((dist(scene.initial,a)+dist(a,b),i,j,a,b) for i,a in enumerate(starts) for j,b in enumerate(ends))
    bound,i,j,a,b=scored[0]
    # GARRA pure forward calculation only, in-process, used as independent geometry consistency check.
    elos=[(2,np.array([l,0.,0.]),-math.pi,math.pi) for l in scene.lengths]
    xyz=g.pontas(elos,np.array([a,b]))[:,-1,:2]
    if np.max(abs(xyz-np.array([scene.source,scene.target])))>1e-6:return plan_task(scene,seed),'fallback',bound
    ap=edge(scene.initial,a,scene,False);tr=edge(a,b,scene,True)
    if ap is not None and tr is not None:
        p=Plan(ap,tr,f'{i}:{j}',seed)
        # Only return early when original verifier passes and path achieves the global lower bound over the original endpoint pairs.
        if verify(p,scene) and abs(p.length()-bound)<=1e-8:return p,'lower_bound_proven',bound
    return plan_task(scene,seed),'fallback',bound
def one(scene,seed):
    t=time.perf_counter()
    try:b=plan_task(scene,seed);bv=verify(b,scene)
    except PlanError:b=None;bv=False
    base_ms=(time.perf_counter()-t)*1000;t=time.perf_counter()
    try:a,mode,bound=alternative(scene,seed);av=verify(a,scene)
    except PlanError:a=None;av=False;mode='abstain';bound=None
    ms=(time.perf_counter()-t)*1000
    return {'scene':scene.name,'seed':seed,'baseline_ok':bv,'candidate_ok':av,'baseline_length':b.length() if b else None,'candidate_length':a.length() if a else None,'baseline_ms':base_ms,'candidate_ms':ms,'mode':mode,'lower_bound':bound,'equivalent':bv==av and (not av or a.length()<=b.length()+1e-8)}
def main():
    # New frozen holdout; no scenes or seed from prior rejected run.
    sc=[Scene('holdout-a',(.45,.32),(.1,.64)),Scene('holdout-b',(.61,.12),(.28,.55)),Scene('holdout-c',(.53,.2),(-.3,.55),(Circle(.2,.52,.04),)),Scene('holdout-d',(.4,.3),(.45,.42)),Scene('holdout-unreachable',(.4,.3),(1.3,.1))]
    cases=[one(s,911+i*37) for i,s in enumerate(sc)]
    base=sum(c['baseline_ms'] for c in cases);candidate=sum(c['candidate_ms'] for c in cases)
    checks={'all_equivalent':all(c['equivalent'] for c in cases),'any_certified_early_exit':any(c['mode']=='lower_bound_proven' for c in cases),'aggregate_time_improved':candidate<.8*base,'unreachable_abstain':not cases[-1]['candidate_ok']}
    r={'checks':checks,'gate':all(checks.values()),'cases':cases,'baseline_ms_total':base,'candidate_ms_total':candidate,'speedup':base/candidate if candidate else None,'scope':'generic virtual toy pick/place only, GARRA pure forward math in-process and PRAXIS original verifier/lower-bound; no hardware control; new hypothesis/holdout, preserve prior rejected candidate; same route search on fallback, no production promotion'}
    (ROOT/'receipt-praxis-lower-bound.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
if __name__=='__main__':main()
