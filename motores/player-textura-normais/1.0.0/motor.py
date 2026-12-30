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
    """Avalia inclinação extrema de relevo no mapa com gradientes de Sobel."""
    _,w,h,l=texture(data)
    slopes=[]
    for y in range(1,h-1):
        for x in range(1,w-1):
            dx=sum(k*(l[y+t][x+1]-l[y+t][x-1]) for t,k in ((-1,1),(0,2),(1,1)))
            dy=sum(k*(l[y+1][x+t]-l[y-1][x+t]) for t,k in ((-1,1),(0,2),(1,1)))
            slopes.append(math.hypot(dx,dy)/1020)
    p95=sorted(slopes)[int(.95*len(slopes))]
    return dict(alerta=p95>.8 or p95<.02,inclinacao=p95,relevo=min(.14,.042/(.3+p95)))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
