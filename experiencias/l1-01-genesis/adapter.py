"""Candidate consumer adapter L1-01 (no product installation).
Pins GÊNESIS V0.7 and two N0 motor versions. CARDUME proposes mutation
coefficients, NOT fitness. ESCADA selects friction tasks based on real observed scores.
"""
from pathlib import Path
import hashlib,json,sys,math,statistics
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from genesis.physics import DIM,simulate,evolve
from motriz import contrato as C
import numpy as np

def native(slug,entry,params):
    p=BASE/'perfil-motriz-n0'/'motores'/slug/'0.1.0'
    con=C.ler(str(p))
    r=C.rodar(str(p),[{'entrada':entry,'parametros':{**C.parametros_padrao(con),**params}}])
    rec=r['resultados'][0]
    if not rec['ok'] or rec.get('saida',{}).get('erro'): raise RuntimeError('native '+slug+' failed')
    return rec['saida']

def safe_native(slug,entry,params,check,fallback,runner):
    try:
        out=runner(slug,entry,params)
        if not check(out): raise ValueError('invalid motor output')
        return out,False
    except (ValueError,KeyError,TypeError,RuntimeError,IndexError):
        return fallback(),True

def candidate(seed,runner=native,steps=300):
    rng=np.random.default_rng(seed)
    pop=rng.uniform(-1,1,(4,DIM))
    elite=None; best=-math.inf
    log=[]; trials=[]; pool=[]; calls=0; n_eval=0
    for cycle in range(7):
        e={'variaveis':{'x':[-1,1],'y':[-1,1]},'nota':'-(x^2+y^2)',
           'medidas':[{'conta':'x','min':-1,'max':1},{'conta':'y','min':-1,'max':1}]}
        def valid_card(out):
            sol=out.get('solucoes',[])
            return len(sol)>=4 and all(all(math.isfinite(s['valores'][k]) and -1<=s['valores'][k]<=1 for k in ('x','y')) for s in sol)
        def fallback_card():
            return {'solucoes':[{'valores':{'x':float(x),'y':float(y)}} for x,y in rng.uniform(-1,1,(4,2))],'cobertura_pct':None}
        card,bc=safe_native('cardume',e,{'casas':2,'avaliacoes':200,'mostrar':4,'semente':seed*10+cycle},valid_card,fallback_card,runner)
        calls+=1
        coef=np.array([[s['valores']['x'],s['valores']['y']] for s in card['solucoes'][:4]])
        if cycle:
            # Parent repertoire is scored by measured physics, not the CARDUME proxy.
            ranked=sorted(pool,key=lambda x:(-x[1],-x[2]))
            parents=np.array([ranked[i%len(ranked)][0] for i in range(4)])
            pop=np.clip(parents+rng.normal(0,.16,(4,DIM)),-1,1)
        pop[:,cycle%DIM]=np.clip(pop[:,cycle%DIM]+.35*coef[:,0],-1,1)
        pop[:,(cycle+6)%DIM]=np.clip(pop[:,(cycle+6)%DIM]+.35*coef[:,1],-1,1)
        entry={'limites':[[.15,1.25]],'tentativas':trials,'quantas':4}
        def valid_tasks(o):
            tasks=o.get('proximas_tarefas',[])
            return len(tasks)==4 and all(len(t)==1 and math.isfinite(t[0]) and .15<=t[0]<=1.25 for t in tasks)
        esc,be=safe_native('escada',entry,{'semente':seed*10+cycle},valid_tasks,
            lambda:{'proximas_tarefas':[[float(x)] for x in rng.uniform(.15,1.25,4)],'fase':'fallback random'},runner)
        calls+=1
        fixed=simulate(pop,device='numpy',steps=steps,friction=.8)
        f=np.array(fixed['fitness']);n_eval+=4
        rows=[]
        for g,score,task in zip(pop,f,esc['proximas_tarefas']):
            fr=task[0];result=simulate(g[None,:],device='numpy',steps=steps,friction=fr)
            measured=float(result['fitness'][0]);n_eval+=1
            # Predeclared bounded progression score; not success classification.
            grade=min(1,max(0,.5+measured/2))
            trials.append({'tarefa':[fr],'nota':grade})
            # Select repertoire using same fixed-env metric for all and curriculum score tiebreak.
            row=(g.copy(),float(score),measured)
            pool.append(row)
            if score>best:best=float(score);elite=g.copy()
            rows.append({'friction':fr,'measured_m':measured,'progress_grade':grade,'fixed_m':float(score)})
        log.append({'cycle':cycle,'cardume_coverage':card.get('cobertura_pct'),'coefficients':coef.tolist(),'escada_phase':esc['fase'],'fallback':[bc,be],'rows':rows,'best_fixed_m':best})
    assert n_eval==56 and len(trials)==28 and calls==14
    return {'genome':elite.tolist(),'best_m':best,'evaluations':n_eval,'native_calls':calls,'cycles':log}

def eval_holdout(g,steps):
    return [float(simulate(np.array(g)[None,:],device='numpy',steps=steps,friction=f)['fitness'][0]) for f in [.23,.47,.91,1.17]]

def main():
    steps=300; cases=[]
    for seed in (11,29,47):
        baseline=evolve(method='own',seed=seed,population=8,generations=6,device='numpy',steps=steps)
        cand=candidate(seed,steps=steps)
        assert baseline['evaluations']==cand['evaluations']==56
        assert all(not any(c['fallback']) for c in cand['cycles']), 'native fallback'
        assert cand['cycles'][-1]['escada_phase']=='treino dirigido', 'curriculum not directed'
        base_hold=eval_holdout(baseline['genome'],steps);cand_hold=eval_holdout(cand['genome'],steps)
        assert all(math.isfinite(x) for x in base_hold+cand_hold)
        cases.append({'seed':seed,'baseline':{k:baseline[k] for k in ('best_m','evaluations','history','genome')},'candidate':cand,'heldout_friction':[.23,.47,.91,1.17],'baseline_holdout':base_hold,'candidate_holdout':cand_hold,'delta_holdout_mean_m':statistics.mean(cand_hold)-statistics.mean(base_hold)})
        print('seed',seed,'baseline',baseline['best_m'],'candidate',cand['best_m'],'heldout delta',cases[-1]['delta_holdout_mean_m'],flush=True)
    # Deliberately unavailable service and malformed results, using pure adapter test.
    for slug in ('cardume','escada'):
        for bad in (lambda *a: {},lambda *a: (_ for _ in ()).throw(RuntimeError('offline test'))):
            out,fb=safe_native(slug,{}, {},lambda z:False,lambda:{'fixture':'fallback'},bad)
            assert fb and out=={'fixture':'fallback'}
    receipt={'scope':'GÊNESIS V0.7 real consumer physics CPU; not UI or deployment; POET study only, not native implementation',
             'budget_note':'56 simulator calls counting genome evaluations per arm; baseline native champion trace replay is separate; 4 heldout per arm',
             'method_note':'CARDUME analytic coefficient proposals; fitness measured exclusively by physics. ESCADA directs real friction assessments; primary fixed fitness ranks repertoire. Not a POET reimplementation.',
             'cases':cases,'fallback_negative_tests':4,'native_calls':42,
             'mean_holdout_delta_m':statistics.mean(c['delta_holdout_mean_m'] for c in cases),
             'source_hashes':{str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'genesis'/'physics.py',BASE/'perfil-motriz-n0'/'motores'/'cardume'/'0.1.0'/'motor.py',BASE/'perfil-motriz-n0'/'motores'/'escada'/'0.1.0'/'motor.py']}}
    (ROOT/'receipt-l1-01.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf8')
    print('COMPLETE',receipt['mean_holdout_delta_m'],flush=True)
if __name__=='__main__':main()

