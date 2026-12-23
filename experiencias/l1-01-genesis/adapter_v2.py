"""L1-01 second design; frozen before executing: seeds 113, 137, 173.
Same baseline evolution and 56 primary + 24 diagnostic physics eval per arm.
CARDUME changes only 2/8 mutations per cycle; ESCADA task grades influence
bounded mutation scaling, NOT primary fitness. Four independent heldout tasks.
Gate: positive mean heldout delta, at least 2/3 nonnegative heldout deltas,
and nonnegative mean primary delta. No selection of seed or after-the-fact tuning.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adapter import *
SEEDS=(113,137,173)
HOLDOUT=(.31,.58,.99,1.21)
def arm(seed,augmented,steps=300):
    rng=np.random.default_rng(seed);extra=np.random.default_rng(seed+10000)
    pop=rng.uniform(-1,1,(8,DIM));score=np.array(simulate(pop,device='numpy',steps=steps)['fitness'])
    best=float(score.max());champ=pop[score.argmax()].copy();history=[best];grades=[];cycles=[]
    primary=8;diagnostics=0
    for k in range(6):
        indices=rng.integers(0,8,8); noise=rng.normal(0,.20,pop.shape)
        if augmented:
            ce={'variaveis':{'x':[-1,1],'y':[-1,1]},'nota':'-(x^2+y^2)','medidas':[{'conta':'x','min':-1,'max':1},{'conta':'y','min':-1,'max':1}]}
            c=native('cardume',ce,{'casas':2,'avaliacoes':200,'mostrar':4,'semente':seed*10+k})
            co=np.array([[z['valores']['x'],z['valores']['y']] for z in c['solucoes']])
            assert co.shape==(4,2) and np.isfinite(co).all() and (abs(co)<=1).all()
            e=native('escada',{'limites':[[.15,1.25]],'tentativas':grades,'quantas':4},{'semente':seed*10+k})
            tasks=[t[0] for t in e['proximas_tarefas']]
            assert len(tasks)==4 and all(.15<=x<=1.25 and math.isfinite(x) for x in tasks)
            scale=.85+.30*(sum(tasks)/4-.15)/1.10
            noise[:2]*=scale
            noise[:2,k%DIM]+=.12*co[:2,0];noise[:2,(k+6)%DIM]+=.12*co[:2,1]
        else:
            tasks=list(extra.uniform(.15,1.25,4));scale=1
        trial=np.clip(pop[indices]+noise,-1,1)
        new=np.array(simulate(trial,device='numpy',steps=steps)['fitness']);primary+=8
        for i,fr in enumerate(tasks):
            v=float(simulate(trial[i:i+1],device='numpy',steps=steps,friction=fr)['fitness'][0]);diagnostics+=1
            grades.append({'tarefa':[float(fr)],'nota':min(1.,max(0.,.5+v/2))})
        i=int(new.argmax())
        if new[i]>best:best=float(new[i]);champ=trial[i].copy()
        better=new>score;pop[better]=trial[better];score[better]=new[better]
        history.append(best)
        cycles.append({'tasks':tasks,'scale':scale,'phase':e['fase'] if augmented else 'uniform', 'coverage':c['cobertura_pct'] if augmented else None,'grades':grades[-4:]})
    assert primary==56 and diagnostics==24
    heldout=[float(simulate(champ[None,:],device='numpy',steps=steps,friction=f)['fitness'][0]) for f in HOLDOUT]
    return {'best_m':best,'genome':champ.tolist(),'primary':primary,'diagnostics':diagnostics,'history':history,'heldout':heldout,'cycles':cycles}
def main():
    rr=[]
    for seed in SEEDS:
        b=arm(seed,False);a=arm(seed,True)
        direct=evolve(method='own',seed=seed,population=8,generations=6,device='numpy',steps=300)
        assert abs(direct['best_m']-b['best_m'])<1e-12 and np.array_equal(direct['genome'],b['genome']), 'baseline mismatch'
        dh=statistics.mean(a['heldout'])-statistics.mean(b['heldout']);dp=a['best_m']-b['best_m']
        rr.append({'seed':seed,'baseline':b,'candidate':a,'delta_holdout_m':dh,'delta_primary_m':dp,'native_baseline_equal':True})
        (ROOT/'receipt-l1-01-v2-partial.json').write_text(json.dumps(rr,indent=2),encoding='utf8')
        print('seed',seed,'primary delta',dp,'holdout delta',dh,flush=True)
    hm=statistics.mean(r['delta_holdout_m'] for r in rr);pm=statistics.mean(r['delta_primary_m'] for r in rr);nn=sum(r['delta_holdout_m']>=0 for r in rr)
    rec={'cases':rr,'holdout_mean_delta_m':hm,'primary_mean_delta_m':pm,'nonnegative_seeds':nn,'gate_pass':hm>0 and pm>=0 and nn>=2,'heldout_friction':HOLDOUT,'scope':'core real GÊNESIS CPU, no GUI, no activation','proof':'baseline individually identical to native evolve; curriculum actual but changes two mutations only; no full POET'}
    (ROOT/'receipt-l1-01-v2.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    print('GATE',rec['gate_pass'],hm,pm,nn,flush=True)
if __name__=='__main__':main()

