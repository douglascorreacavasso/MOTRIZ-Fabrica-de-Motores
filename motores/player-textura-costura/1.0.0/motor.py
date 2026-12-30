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
    """Compara transições de borda opostas com gradientes internos da textura repetida."""
    _,w,h,l=texture(data)
    def axis(rows):
        wrap=mean(abs(r[0]-r[-1]) for r in rows)
        inner=mean(abs(a-b) for r in rows for a,b in zip(r,r[1:]))
        return max(0,wrap-inner)
    x,y=axis(l),axis(list(zip(*l)))
    return dict(alerta=max(x,y)>18,horizontal=x,vertical=y,mescla=min(.42,max(x,y)/320))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
