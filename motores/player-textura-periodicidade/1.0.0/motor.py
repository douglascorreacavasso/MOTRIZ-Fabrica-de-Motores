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
    """Busca translação periódica por autocorrelação normalizada nos dois eixos."""
    _,w,h,l=texture(data)
    def axis(rows):
        scores=[]
        for lag in range(2,len(rows[0])//2+1):
            pairs=[(a,b) for r in rows for a,b in zip(r,r[lag:])]
            u,v=map(mean,zip(*pairs))
            xy=sum((a-u)*(b-v) for a,b in pairs)
            norm=math.sqrt(sum((a-u)**2 for a,b in pairs)*sum((b-v)**2 for a,b in pairs))
            scores.append((xy/norm if norm else 0,-lag))
        return max(scores)
    value,lag=max(axis(l),axis(list(zip(*l))))
    return dict(alerta=value>.94,correlacao=value,periodo=-lag,variacao=max(0,value-.75)*.4)

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
