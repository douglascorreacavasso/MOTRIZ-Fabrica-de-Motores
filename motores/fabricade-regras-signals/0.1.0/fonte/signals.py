"""Detectores deterministas, candidatos, testes fora da amostra. Sem LLM."""
from __future__ import annotations
import math, numpy as np
from dataclasses import dataclass
from typing import Any
from scipy.stats import spearmanr
from .accelerator import Accelerator

@dataclass
class Signal:
    id:int
    dataset_id:int
    title:str
    field:str
    values:np.ndarray
    rows:np.ndarray
    times:list
    entities:list
    locators:list
    segment:int=0
    omitted:int=0

    def label(self):return f'{self.title} / {self.field}'
    def regularity(self):
        if self.times and all(self.times):
            try:
                dt=np.array([np.datetime64(t) for t in self.times],dtype='datetime64[D]')
                delta=np.diff(dt).astype('timedelta64[D]').astype(int)
                return bool(len(delta)>0 and np.all(delta==delta[0]) and delta[0]>0),int(delta[0]) if len(delta) else None
            except Exception:pass
        return False,None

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

def trend_candidate(x):
    n=len(x)
    if not finite_valid(x,25):return None
    cut=int(n*.65)
    rho1=float(spearmanr(np.arange(cut),x[:cut]).statistic)
    rho2=float(spearmanr(np.arange(n-cut),x[cut:]).statistic)
    if abs(rho1)>.85 and abs(rho2)>.7 and rho1*rho2>0:
        return {'direction':'crescente' if rho1>0 else 'decrescente', 'train_rho':round(rho1,4),'holdout_rho':round(rho2,4)}
    return None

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

def select_peaks(corr, threshold, k, max_n=20, blocked=[]):
    order=np.argsort(corr)[::-1]
    picked=list(blocked)
    out=[]
    for j in order:
        if len(out)>=max_n:break
        j=int(j);score=float(corr[j])
        if score<threshold:break
        if all(abs(j-old)>=k for old in picked):
            out.append({'start':j,'score':round(score,5)});picked.append(j)
    return sorted(out,key=lambda a:a['start'])

def motif_candidates(x,windows,acc:Accelerator,anchors=40,similarity=.94):
    n=len(x);res=[]
    for k in windows:
        if n<k*3:continue
        max_starts=n-k+1
        samples=np.unique(np.linspace(0,max_starts-1,min(anchors,max_starts),dtype=int))
        best=None
        for a in samples:
            p=x[a:a+k]
            if not finite_valid(p,4):continue
            corr=acc.window_correlation(x,p)
            picks=select_peaks(corr,similarity,k,max_n=12)
            if len(picks)<2:continue
            score=float(np.mean([e['score'] for e in picks]))
            # evitar motivos triviais de tendencia linear nos quais qualquer janela combina
            shape=np.diff(p)
            if np.std(shape)<1e-7:continue
            if best is None or (len(picks),score)>(len(best['occurrences']),best['score']):
                best={'window':k,'anchor':int(a),'score':round(score,4),'occurrences':picks}
        if best is not None:res.append(best)
    return sorted(res,key=lambda a:(-len(a['occurrences']),-a['score']))

def detect_seed(x,seed,acc:Accelerator,threshold=.82,max_results=50):
    p=np.asarray(seed,dtype=float);x=np.asarray(x,dtype=float)
    if not finite_valid(p,4) or len(x)<len(p):return []
    corr=acc.window_correlation(x,p)
    return select_peaks(corr,threshold,len(p),max_n=max_results)

def relation_candidate(a:Signal,b:Signal,max_lag=0):
    """Relaciona por data OU pelo indice dentro do MESMO dataset, nunca por ordinal entre datasets."""
    if a.dataset_id==b.dataset_id:
        da={int(pos):v for pos,v in zip(a.rows,a.values)}
        db={int(pos):v for pos,v in zip(b.rows,b.values)}
        keys=sorted(set(da)&set(db));basis='mesma_tabela_mesma_linha'
        x=np.array([da[k] for k in keys]);y=np.array([db[k] for k in keys])
    elif all(a.times) and all(b.times):
        if len(set(a.times))!=len(a.times) or len(set(b.times))!=len(b.times):return None
        da={t:v for t,v in zip(a.times,a.values)}
        db={t:v for t,v in zip(b.times,b.values)}
        keys=sorted(set(da)&set(db));basis='datas_coincidentes_sem_identidade_confirmada'
        x=np.array([da[k] for k in keys]);y=np.array([db[k] for k in keys])
    else:return None
    if len(x)<25 or not finite_valid(x,25) or not finite_valid(y,25):return None
    n=len(x);cut=int(n*.65)
    # regression fitted ONLY on train, evaluated on chronologically later values
    xt=x[:cut];yt=y[:cut]
    m,c=np.polyfit(xt,yt,1)
    pred=m*x[cut:]+c
    baseline=np.mean(yt)
    sse=np.sum((y[cut:]-pred)**2);base=np.sum((y[cut:]-baseline)**2)
    r2=1-sse/max(base,1e-12)
    train_corr=valid_corr(xt,yt)
    if abs(train_corr)<.87 or r2<.65:return None
    return {'x':a.id,'y':b.id,'n':n,'basis':basis,'slope':round(float(m),8),'intercept':round(float(c),8),
            'train_corr':round(train_corr,5),'holdout_r2':round(float(r2),5),'train_rows':cut,'holdout_rows':n-cut}

def algebraic_candidates(signals:list[Signal],max_triples=80):
    """Procura identidade y ~= a OP b em campos da mesma tabela. Amostra HOLDOUT contiguo."""
    from itertools import combinations
    found=[]; tested=0
    by_ds={}
    for s in signals:by_ds.setdefault(s.dataset_id,[]).append(s)
    for ds,ss in by_ds.items():
        if len(ss)<3:continue
        for trio in combinations(ss,3):
            if tested>=max_triples:return found,tested
            tested+=1
            shared=set(trio[0].rows)&set(trio[1].rows)&set(trio[2].rows)
            if len(shared)<16:continue
            keys=sorted(shared)
            arr=[]
            for s in trio:
                d=dict(zip(s.rows,s.values));arr.append(np.array([d[k] for k in keys],dtype=float))
            for target in range(3):
                a,b=[k for k in range(3) if k!=target]
                z=arr[target];x=arr[a];y=arr[b]
                recipes={'soma':x+y,'diferenca':x-y,'diferenca_invertida':y-x,
                         'produto':x*y,'razao':np.divide(x,y,out=np.full_like(x,np.nan),where=abs(y)>1e-12)}
                for name,pred in recipes.items():
                    if not np.all(np.isfinite(pred)):continue
                    cut=int(len(z)*.65)
                    scale=max(1,float(np.median(np.abs(z[:cut]))))
                    tr=float(np.mean(np.abs(z[:cut]-pred[:cut]))/scale)
                    te=float(np.mean(np.abs(z[cut:]-pred[cut:]))/scale)
                    if tr<.01 and te<.01:
                        found.append({'target':trio[target].id,'a':trio[a].id,'b':trio[b].id,
                                      'operation':name,'train_rel_mae':round(tr,7),'holdout_rel_mae':round(te,7),
                                      'n':len(keys),'example_rows':keys[:3]})
    return found,tested

def ghost_candidates(a:Signal,b:Signal,max_period=14):
    """Avalia Y = slope*X+intercept + latent(periodo,fase). Latente e hipotetico, nao observado."""
    if a.dataset_id!=b.dataset_id:return None
    xmap=dict(zip(a.rows,a.values));ymap=dict(zip(b.rows,b.values))
    shared=sorted(set(xmap)&set(ymap));n=len(shared)
    if n<50:return None
    x=np.array([xmap[j] for j in shared]);y=np.array([ymap[j] for j in shared]);idx=np.array(shared)
    if not finite_valid(x,20) or not finite_valid(y,20):return None
    cut=int(n*.63)
    mat=np.column_stack((x,np.ones(n)))
    base=np.linalg.lstsq(mat[:cut],y[:cut],rcond=None)[0]
    pred=mat@base;baseline_rmse=float(np.sqrt(np.mean((y[cut:]-pred[cut:])**2)))
    if baseline_rmse<1e-8:return None
    best=None
    for p in range(2,min(max_period,n//8)+1):
        for phase in range(p):
            mask=(idx%p==phase).astype(float)
            if np.sum(mask[:cut])<3 or np.sum(mask[cut:])<2:continue
            features=np.column_stack((mat,mask))
            fit=np.linalg.lstsq(features[:cut],y[:cut],rcond=None)[0]
            train_error=float(np.sqrt(np.mean((y[:cut]-features[:cut]@fit)**2)))
            test_error=float(np.sqrt(np.mean((y[cut:]-features[cut:]@fit)**2)))
            gain=(baseline_rmse-test_error)/baseline_rmse
            if gain>.32 and (best is None or gain>best['holdout_gain']):
                best={'period':p,'phase':phase,'estimated_effect':round(float(fit[2]),7),
                      'holdout_gain':round(float(gain),5),'holdout_base_rmse':round(baseline_rmse,5),
                      'holdout_augmented_rmse':round(test_error,5),'train_augmented_rmse':round(train_error,5),
                      'n_train':cut,'n_holdout':n-cut,'latent_is_synthetic':True,'basis':'same_dataset_rows'}
    return best
