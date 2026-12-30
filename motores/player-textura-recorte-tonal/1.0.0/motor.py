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
    """Detecta manchas conectadas de altas luzes e sombras sem detalhe."""
    _,w,h,l=texture(data)
    def blob(sign):
        pts={(i,j) for j,r in enumerate(l) for i,v in enumerate(r) if (v<7 if sign<0 else v>248)}
        area=0
        while pts:
            q=[pts.pop()]
            for x,y in q:
                for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                    if p in pts:pts.remove(p);q.append(p)
            area=max(area,len(q))
        return area/(w*h)
    a,b=blob(-1),blob(1)
    return dict(alerta=max(a,b)>.08,sombras=a,luzes=b,exposicao=max(.78,min(1.22,1+a-b)))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
