"""Repeated reference experiments, not scientific discovery or general validation."""
import csv,json
from pathlib import Path
import numpy as np
from heureka.methods import optimize,uncertainty,questions,counterexamples

def run():
    # Design fixed before evaluating: optimum true x = 0.5; finite grid includes it.
    x=np.linspace(-2,2,100)
    grid=np.linspace(-1.,.9,39)
    optimization=[]
    for sigma in (0.,.1,.5,1.):
        errors=[];rmses=[]
        for seed in range(30):
            y=(x-.5)**2+np.random.default_rng(seed).normal(0,sigma,len(x))
            r=optimize({'x':x.tolist(),'y':y.tolist(),'candidates':grid.tolist()})
            errors.append((r['candidate']-.5)**2);rmses.append(r['rmse_test'])
        optimization.append({'noise_std':sigma,'seeds':30,'mean_true_regret':float(np.mean(errors)),
                             'mean_heldout_rmse':float(np.mean(rmses)),'baseline_true_regret_at_grid_midpoint':float((grid[len(grid)//2]-.5)**2)})
    covered=0;widths=[]
    for seed in range(100):
        y=np.random.default_rng(seed).normal(5,1,100)
        r=uncertainty({'y':y.tolist(),'assume_iid':True,'replicates':1000,'seed':1000+seed})
        a,b=r['interval'];covered+=a<=5<=b;widths.append(b-a)
    p=Path(__file__).parent/'real'/'sunspots.csv'
    with p.open() as f:rows=list(csv.DictReader(f))
    x=np.asarray([float(r['year']) for r in rows]);y=np.asarray([float(r['sunspots']) for r in rows]);n=len(x)*3//4
    a=np.column_stack([np.ones(n),x[:n]])
    residual=y[:n]-a@np.linalg.lstsq(a,y[:n],rcond=None)[0]
    tolerance=2*float(np.std(residual,ddof=1))
    d={'x':x.tolist(),'y':y.tolist()}
    cr=counterexamples({**d,'tolerance':tolerance})
    return {'optimization_synthetic':optimization,
            'bootstrap_iid_normal':{'samples':100,'sample_size':100,'replicates_per_sample':1000,'true_mean':5,
              'interval_nominal':.95,'coverage_count':int(covered),'mean_interval_width':float(np.mean(widths))},
            'sunspots_historical':{'train_n':n,'test_n':len(x)-n,'question':questions(d)['questions'][0],
              'tolerance_from_training':tolerance,'counterexample_count':cr['count'],'first_year':int(x[0]),'last_year':int(x[-1]),
              'limitation':'Ajuste linear secular deliberadamente restrito, não teoria solar; série dependente, não aplicar bootstrap IID.'},
            'limitation':'Experimentos internos, sintéticos exceto série histórica; não validação científica independente.'}
if __name__=='__main__': print(json.dumps(run(),ensure_ascii=False,indent=2))
