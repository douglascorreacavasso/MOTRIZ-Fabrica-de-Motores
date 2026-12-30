import math, statistics, collections, heapq, re
from statistics import fmean as mean

def texture(data):
    a=data["rgb"]
    if not isinstance(a,list) or not 4<=len(a)<=64 or not isinstance(a[0],list) or not 4<=len(a[0])<=64:
        raise ValueError
    w,h=len(a[0]),len(a)
    for row in a:
        if not isinstance(row,list) or len(row)!=w:raise ValueError
        for c in row:
            if not isinstance(c,(list,tuple)) or len(c)!=3 or any(type(n)!=int or not 0<=n<=255 for n in c):raise ValueError
    l=[[.2126*r+.7152*g+.0722*b for r,g,b in row] for row in a]
    return a,w,h,l

def analisar(data):
    """Localiza patamares tonais sucessivos em rampas de baixa amplitude."""
    _,w,h,l=texture(data)
    def ramp(row):
        changes=[round(b)-round(a) for a,b in zip(row,row[1:])]
        nz=[x for x in changes if x]
        return len(nz)>=2 and len(nz)<=.7*len(changes) and max(map(abs,nz))<=20 and abs(sum(nz))>=.9*sum(map(abs,nz))
    rate=mean(ramp(r) for r in l+list(zip(*l)))
    return dict(alerta=rate>.22,fracao=rate,dither=min(3,rate*6))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
