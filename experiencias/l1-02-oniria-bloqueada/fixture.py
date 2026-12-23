"""L1-02 only: proposed interface fixture, NOT ONÍRIA integration.
Scalar simulated room temperature deviation with bounded heater command.
No hardware, no external Dreamer code, no proprietary source.
"""
import sys, pathlib, json, math, statistics, random
ROOT=pathlib.Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native

def trial(seed,shift=False):
    rng=random.Random(seed); rows=[]
    for i in range(300):
        x=rng.uniform(-2,2);u=rng.uniform(-1,1)
        # independent exact environment; shift is strong and predeclared.
        a,b=(.35,.6) if shift and i>=150 else (.85,.22)
        rows.append((x,u,a*x+b*u))
    now=.9;target=0
    r=native('profeta',{'estados':[[x] for x,u,y in rows],'acoes':[[u] for x,u,y in rows],
      'proximos':[[y] for x,u,y in rows],'agora':[now],'alvo':[target]},
      {'passos_a_frente':8,'semente':seed})
    assert len(r['plano'])==len(r['futuro_imaginado'])==8
    a,b=(.35,.6) if shift else (.85,.22)
    x=now;actual=[];pred=[]
    for u,p in zip(r['plano'],r['futuro_imaginado']):
        assert len(u)==len(p)==1 and -1<=u[0]<=1 and math.isfinite(p[0])
        x=a*x+b*u[0];actual.append(x);pred.append(p[0])
    return dict(seed=seed,shift=shift,output=r,actual=actual,
        model_mae=statistics.mean(abs(x-y) for x,y in zip(actual,pred)),
        persistence_mae=statistics.mean(abs(x-now) for x in actual))
def main():
    tests=[trial(17),trial(31),trial(47,True)]
    bad=False
    try:native('profeta',{'estados':[[0]],'acoes':[[0]],'proximos':[[0]],'agora':[0],'alvo':[0]}, {'semente':9})
    except RuntimeError:bad=True
    assert bad
    rec={'status':'fixture_only_oniria_source_missing','native_profeta_tests':tests,'invalid_shape_rejected':bad,
      'fixture_gate':all(t['model_mae']<t['persistence_mae'] for t in tests),'drift_flag':tests[-1]['output']['a_maquina_mudou'],
      'scope':'NOT ONIRIA; source 0.7.0 missing in checked local project and manifests, Library no results; DreamerV3 metadata/static study only'}
    (ROOT/'receipt-l1-02-fixture.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in rec.items() if k!='native_profeta_tests'}))
    for t in tests:print(t['seed'],t['model_mae'],t['persistence_mae'],t['output']['pode_confiar'],t['output']['a_maquina_mudou'])
if __name__=='__main__':main()

