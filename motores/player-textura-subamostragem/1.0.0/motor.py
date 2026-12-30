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
    """Mede perda relativa de energia em blocos após redução de resolução por média."""
    _,w,h,l=texture(data)
    blocks=[[l[y+j][x+i] for i in (0,1) for j in (0,1)] for y in range(0,h-1,2) for x in range(0,w-1,2)]
    energy=statistics.pvariance(x for b in blocks for x in b)
    loss=mean(statistics.pvariance(b) for b in blocks)/max(1,energy)
    return dict(alerta=loss>.56,perda=loss,anisotropia=2+round(6*loss))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
