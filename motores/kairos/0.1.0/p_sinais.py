"""Peças de fabricade-regras-signals: period_candidates, changepoint_candidate."""
from __future__ import annotations

import numpy as np

def finite_valid(x,n=12):return len(x)>=n and np.all(np.isfinite(x)) and float(np.std(x))>1e-10

def detrend(x):
    x=np.asarray(x,dtype=float)
    if len(x)<3:return x
    t=np.arange(len(x),dtype=float)
    p=np.polyfit(t,x,1)
    return x-(p[0]*t+p[1])

def valid_corr(x,y):
    if not finite_valid(x,4) or not finite_valid(y,4):return 0.0
    return float(np.corrcoef(x,y)[0,1])

def period_candidates(x,max_period=32):
    x=detrend(x)
    n=len(x)
    out=[]
    for k in range(2,min(max_period,n//6)+1):
        # period test on temporally separated train/test data, without selecting on test
        cut=int(n*.6)
        train=x[:cut];test=x[cut:]
        if len(train)<=3*k or len(test)<=3*k:continue
        rt=valid_corr(train[:-k],train[k:]);rv=valid_corr(test[:-k],test[k:])
        # autocorrelacao alta que decai monotonicamente e tipica de passeio aleatorio
        # e NAO prova periodicidade: exigir maximo local no lag candidato.
        def local_peak(v,p,r):
            left=valid_corr(v[:-(p-1)],v[p-1:]) if p>=2 else -1.0
            right=valid_corr(v[:-(p+1)],v[p+1:]) if len(v)>p+6 else -1.0
            return r>left+.012 and r>right+.012
        if rt>=.56 and rv>=.45 and local_peak(train,k,rt) and local_peak(test,k,rv):
            out.append({'period':k,'train_corr':round(rt,4),'holdout_corr':round(rv,4),
                        'score':round(min(rt,rv),4),'n_train':len(train),'n_holdout':len(test)})
    return sorted(out,key=lambda y:-y['score'])

def changepoint_candidate(x):
    n=len(x)
    if not finite_valid(x,30):return None
    best=None
    for s in range(max(6,n//10),n-max(6,n//10),max(1,n//100)):
        a=x[:s];b=x[s:]
        effect=abs(np.mean(a)-np.mean(b))/(np.std(x)+1e-10)
        # melhora da perda quadratica vs media global
        base=np.sum((x-np.mean(x))**2)
        split=np.sum((a-np.mean(a))**2)+np.sum((b-np.mean(b))**2)
        gain=(base-split)/max(1e-9,base)
        # Um gradiente linear pode parecer 'mudanca de regime' se comparado
        # apenas a duas medias. Exigir ganho tambem versus tendencia linear.
        t=np.arange(n,dtype=float);slope,bias=np.polyfit(t,x,1)
        linerr=np.sum((x-(slope*t+bias))**2)
        improvement=(linerr-split)/max(1e-9,linerr)
        if gain>.42 and improvement>.25 and effect>.9 and (best is None or gain>best['gain']):
            best={'index':int(s),'effect_std':round(float(effect),3),'gain':round(float(gain),4)}
    return best
