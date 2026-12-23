"""PRAXIS V0.6 planar virtual pick/place toy scenes; GARRA N0 advisory only.
No hardware controller. The existing consumer independently validates carry collision.
"""
from pathlib import Path
import sys,json,math,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from praxis.core import Scene,Circle,SCENES,PlanError,plan_task,verify,ik,dist,fk
def advise(s,runner=native):
    # The native motor has no payload model; it can only propose a strategy.
    links=[dict(eixo='z',ate_o_proximo=[l,0,0],min=-m,max=m) for l,m in zip(s.lengths,[180,math.degrees(2.85)])]
    obs=[{'centro':[o.x,o.y,0],'raio':o.r} for o in s.obstacles]
    def get(q,p):
        r=runner('garra',{'elos':links,'alvo':[p[0],p[1],0],'angulos_agora':[math.degrees(a) for a in q],
                            'obstaculos':obs,'raio_do_braco':.025},{'semente':71,'margem_m':.005})
        if not r.get('conseguiu'):return None
        return tuple(math.radians(a) for a in r['caminho_graus'][-1])
    try:
        first=get(s.initial,s.source)
        if first is None:return None
        starts=ik(s.source,s.lengths);ends=ik(s.target,s.lengths)
        if not starts or not ends:return None
        i=min(range(len(starts)),key=lambda j:dist(starts[j],first))
        if dist(starts[i],first)>.01:return None
        second=get(starts[i],s.target)
        if second is None:return None
        j=min(range(len(ends)),key=lambda k:dist(ends[k],second))
        if dist(ends[j],second)>.01:return None
        return f'{i}:{j}'
    except (RuntimeError,TypeError,KeyError,ValueError,IndexError):return None

def run(s,seed=42):
    start=time.perf_counter()
    try:b=plan_task(s,seed);base_ok=verify(b,s)
    except PlanError:b=None;base_ok=False
    ms=(time.perf_counter()-start)*1000
    start=time.perf_counter();p=advise(s)
    try:a=plan_task(s,seed,preferred=p);cand_ok=verify(a,s)
    except PlanError:a=None;cand_ok=False
    newms=(time.perf_counter()-start)*1000
    ok=(base_ok==cand_ok) and (not cand_ok or a.length()<=b.length()+1e-8)
    return {'scene':s.name,'preferred':p,'baseline_ok':base_ok,'candidate_ok':cand_ok,
            'baseline_strategy':b.strategy if b else None,'candidate_strategy':a.strategy if a else None,
            'baseline_length_rad':b.length() if b else None,'candidate_length_rad':a.length() if a else None,
            'baseline_ms':ms,'candidate_ms':newms,'pass':ok}
def main():
    cases=[run(s) for s in SCENES.values()]
    cases.append(run(Scene('payload-obstructed',(.52,.28),(-.42,.49),(Circle(-.42,.49,.03),))))
    fallback=advise(next(iter(SCENES.values())),lambda *a: (_ for _ in ()).throw(RuntimeError('offline fixture'))) is None
    rec={'scope':'actual PRAXIS V0.6 virtual-only planar source; GARRA advisory IK branch, original verify checks full path and object carry; no external MoveIt/curobo/LeRobot/Habitat execution',
         'cases':cases,'fallback':fallback,'gate':all(r['pass'] for r in cases) and fallback,
         'source_sha256':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (ROOT/'praxis').glob('*.py')}}
    (ROOT/'receipt-l1-08.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

