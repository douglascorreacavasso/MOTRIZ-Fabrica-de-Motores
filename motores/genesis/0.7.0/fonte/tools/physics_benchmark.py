"""Measured, paired seed benchmark; exact budgets and separate replay."""
import argparse,csv,json,statistics,time,importlib.util
from pathlib import Path
import numpy as np
from genesis.physics import simulate,evolve,DIM

def main():
    p=argparse.ArgumentParser();p.add_argument('--device',choices=['auto','numpy','torch','cuda'],default='auto');p.add_argument('--seeds',type=int,nargs='+',default=[41,42,43,44,45]);p.add_argument('--population',type=int,default=24);p.add_argument('--generations',type=int,default=12);p.add_argument('--steps',type=int,default=600);p.add_argument('--output',default='evidence/v07');a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    methods=['own','scipy'];runs=[];history=[]
    if importlib.util.find_spec('deap'):methods.append('deap')
    else:print('DEAP indisponível: A/B não executado',flush=True)
    for seed in a.seeds:
        for m in methods:
            r=evolve(m,seed,a.population,a.generations,a.device,a.steps)
            if r['method']!=m:
                print(m,'fallback:',r['fallback'],flush=True);continue
            runs.append({k:r[k] for k in ('method','seed','evaluations','best_m','wall_seconds')}|{'backend':r['replay']['backend'],'replay_evaluations':1})
            history.extend({'method':m,'seed':seed,**h} for h in r['history']);print(runs[-1],flush=True)
            if m=='own' and seed==a.seeds[0]:(out/'champion.json').write_text(json.dumps(r))
    for name,rows in [('runs',runs),('fitness',history)]:
        with (out/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary={m:{'runs':len(rr),'evaluations':sum(r['evaluations'] for r in rr),'mean_final_m':statistics.mean(r['best_m'] for r in rr),'std_final_m':statistics.stdev(r['best_m'] for r in rr) if len(rr)>1 else 0,'mean_wall_seconds':statistics.mean(r['wall_seconds'] for r in rr)} for m in methods if (rr:=[r for r in runs if r['method']==m])}
    g=np.random.default_rng(42).uniform(-1,1,(128,DIM));timing={};results={}
    for d in ['numpy','torch','cuda']:
        simulate(g[:1],d,steps=10);start=time.perf_counter();r=simulate(g,d,steps=a.steps);timing[d]={'actual':r['backend'],'seconds':time.perf_counter()-start,'fallback':r['fallback']};results[d]=r['fitness']
        timing[d]['max_abs_error_vs_numpy']=float(np.max(np.abs(np.array(results[d])-results['numpy'])))
    (out/'summary.json').write_text(json.dumps({'optimizer':summary,'backend':timing,'steps':a.steps,'dt':.005,'population':a.population,'generations':a.generations,'seeds':a.seeds},indent=2));print(summary,timing,flush=True)
if __name__=='__main__':main()
