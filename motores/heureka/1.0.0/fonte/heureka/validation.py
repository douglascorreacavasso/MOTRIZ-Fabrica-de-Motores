"""Benchmark reproduzível: previsão histórica e testes sintéticos separados."""
import argparse,csv,hashlib,json,time
from pathlib import Path
import numpy as np
from .engines import execute,rmse,vector


def _ar_design(values,lag,begin,end):
    return np.array([[1.,*values[i-lag:i][::-1]] for i in range(begin,end)]),values[begin:end]


def _ar_fit(y,lag,end,penalty):
    x,target=_ar_design(y,lag,lag,end)
    scale=x[:,1:].std(axis=0);scale=np.where(scale>0,scale,1.)
    mu=x[:,1:].mean(axis=0);x[:,1:]=(x[:,1:]-mu)/scale
    reg=np.diag([0.]+[penalty]*lag)
    beta=np.linalg.solve(x.T@x+reg,x.T@target)
    return beta,mu,scale


def _ar_predict(y,lag,begin,end,model):
    beta,mu,scale=model;x,_=_ar_design(y,lag,begin,end);x[:,1:]=(x[:,1:]-mu)/scale
    return x@beta


def rolling_forecast(values):
    """Frozen fit; each one-step test prediction sees observed past only."""
    y=vector(values,'série',80);n=len(y)*3//4;v=n*3//4
    candidates=[]
    for lag in (1,3,5,11):
        for penalty in (.01,1.,10.):
            fit=_ar_fit(y,lag,v,penalty);pred=_ar_predict(y,lag,v,n,fit)
            candidates.append((rmse(y[v:n],pred),lag,penalty))
    score,lag,penalty=min(candidates)
    model=_ar_fit(y,lag,n,penalty)
    p=_ar_predict(y,lag,n,len(y),model)
    # Persistence may use the latest actual observation, not the future.
    scores={'AR_ridge':rmse(y[n:],p),'persistencia':rmse(y[n:],y[n-1:-1]),'media_treino':rmse(y[n:],np.full(len(y)-n,y[:n].mean()))}
    return {'train_n':n,'validation_start':v,'test_n':len(y)-n,'lag':lag,'penalty':penalty,'validation_rmse':score,'rmse':scores,
            'beats_persistence':scores['AR_ridge']<scores['persistencia'],
            'limitation':'Previsão histórica de um passo, valores passados observados; sem previsão multi-passo ou causalidade.'}


def noise_study(seeds=(2,7,42)):
    rows=[]
    t=np.linspace(0,18,1001);x=np.exp(-.04*t)*np.cos(t);y=np.exp(-.04*t)*np.sin(t)
    truth=np.column_stack([-.04*x-y,x-.04*y]);states=np.column_stack([x,y]);n=len(t)*3//4
    xs,ys=states[n:].T;design=np.column_stack([xs**0,xs,ys,xs*xs,xs*ys,ys*ys])
    for noise in (0.,.002,.01,.03):
        for seed in seeds:
            measured=states+np.random.default_rng(seed).normal(scale=noise,size=states.shape)
            d={'time':t.tolist(),'states':measured.tolist()}
            a=execute('dynamics',d,'fallback')
            b=execute('dynamics',{**d,'smooth_window':21},'fallback')
            rows.append({'noise_std':noise,'seed':seed,'raw_truth_rmse':rmse(truth[n:],design@np.asarray(a['coefficients'])),
                         'smoothed_truth_rmse':rmse(truth[n:],design@np.asarray(b['coefficients']))})
    return rows


def causal_study():
    rows=[]
    for effect in (0.,3.):
        for seed in (2,7,42):
            rng=np.random.default_rng(seed);z=rng.normal(size=2000);t=z+rng.normal(size=2000);y=effect*t+2*z+rng.normal(size=2000)
            r=execute('causal',{'t':t.tolist(),'z':z.tolist(),'y':y.tolist(),'assume_dag':True},'fallback')
            unadjusted=float(np.linalg.lstsq(np.column_stack([np.ones(len(t)),t]),y,rcond=None)[0][1])
            rows.append({'truth':effect,'seed':seed,'adjusted':r['effect'],'unadjusted':unadjusted})
    return rows


def run(path):
    raw=Path(path).read_bytes()
    with open(path,encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
    years=[int(float(r['year'])) for r in rows];y=[float(r['sunspots']) for r in rows]
    if any(b-a!=1 for a,b in zip(years,years[1:])):raise ValueError('Ano ausente/repetido')
    historic=rolling_forecast(y);historic.update(first_year=years[0],last_year=years[-1],test_first_year=years[historic['train_n']],sha256=hashlib.sha256(raw).hexdigest())
    x=np.linspace(-1,1,100000);t0=time.perf_counter();r=execute('symbolic',{'x':x.tolist(),'y':(2+3*x+4*x*x).tolist()},'fallback')
    return {'historical_sunspots':historic,'synthetic_noise':noise_study(),'synthetic_causality':causal_study(),
            'stress':{'n':len(x),'rmse_test':r['rmse_test'],'wall_seconds':time.perf_counter()-t0},
            'limitation':'Benchmarks internos de escopo limitado. Não certificam descoberta científica autônoma.'}


def main():
    p=argparse.ArgumentParser();p.add_argument('csv',nargs='?',default='examples/real/sunspots.csv');a=p.parse_args()
    print(json.dumps(run(a.csv),ensure_ascii=False,indent=2,allow_nan=False))

if __name__=='__main__':main()
