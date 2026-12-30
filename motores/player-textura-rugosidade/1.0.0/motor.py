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
    """Distingue microvariação de superfícies lisas pela matriz de coocorrência de níveis de cinza."""
    _,w,h,l=texture(data)
    pairs=collections.Counter((int(a/16),int(b/16)) for row in l+list(zip(*l)) for a,b in zip(row,row[1:]))
    n=sum(pairs.values())
    entropy=-sum(k/n*math.log2(k/n) for k in pairs.values())
    smooth=sum(k/(1+(a-b)**2) for (a,b),k in pairs.items())/n
    return dict(alerta=entropy<1.1,entropia=entropy,homogeneidade=smooth,rugosidade=.38+.51*(1-smooth))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
