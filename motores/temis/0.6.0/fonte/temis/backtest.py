"""Rolling historical risk forecasts and likelihood-ratio tests."""
import math
from .core import financial, series, integer, InputError

def _ll(success,total,p):
    return (success*math.log(p) if success else 0.)+((total-success)*math.log1p(-p) if total-success else 0.)
def _maxll(k,n): return _ll(k,n,k/n) if n else 0.
def coverage(hits):
    if len(hits)<20 or any(x not in (0,1) for x in hits): raise InputError('20 excedências binárias exigidas')
    n=len(hits); k=sum(hits); uc=max(0.,2*(_maxll(k,n)-_ll(k,n,.05)))
    a,b,c,d=(sum((x,y)==(i,j) for x,y in zip(hits,hits[1:])) for i,j in [(0,0),(0,1),(1,0),(1,1)])
    ind=max(0.,2*(_maxll(b,a+b)+_maxll(d,c+d)-_maxll(b+d,n-1)))
    identifiable=bool(a+b and c+d and b+d and a+c)
    return {'n':n,'exceedances':k,'expected':n*.05,'rate':k/n,'kupiec_lr':uc,'kupiec_p':math.erfc(math.sqrt(uc/2)), 'transitions':{'00':a,'01':b,'10':c,'11':d},'christoffersen_ind_lr':ind if identifiable else None,'christoffersen_ind_p':math.erfc(math.sqrt(ind/2)) if identifiable else None,'christoffersen_cc_lr':uc+ind if identifiable else None,'christoffersen_cc_p':math.exp(-(uc+ind)/2) if identifiable else None,'warning':'p-valores assintóticos; amostras pequenas e transições raras limitam potência.'}

def backtest(returns,window=60):
    r=series(returns,'Retornos',minimum=40); window=integer(window,'Janela',20,1000)
    if len(r)<window+20 or len(r)*window>5000000: raise InputError('Janela/amostra incompatível ou carga excessiva')
    if any(not -1<x<=10 for x in r): raise InputError('Retorno inválido')
    records=[]
    for i in range(window,len(r)):
        f=financial(r[i-window:i]); loss=-r[i]; v=f['var95_loss']; es=f['es95_loss']; records.append({'index':i,'loss':loss,'var95':v,'es95':es,'hit':int(loss>v)})
    hits=[x['hit'] for x in records]; exceed=[x['loss'] for x in records if x['hit']]
    return {'window':window,'coverage':coverage(hits),'mean_var95':sum(x['var95'] for x in records)/len(records),'mean_es95':sum(x['es95'] for x in records)/len(records),'mean_realized_exceedance':sum(exceed)/len(exceed) if exceed else None,'mean_forecast_es_on_hits':sum(x['es95'] for x in records if x['hit'])/len(exceed) if exceed else None,'records':records,'note':'ES: diagnóstico descritivo, não teste formal de calibração; sem informação futura na janela.'}
