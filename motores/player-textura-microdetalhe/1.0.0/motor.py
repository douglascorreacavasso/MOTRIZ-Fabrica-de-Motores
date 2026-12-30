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
    """Separa o relevo fino e o contraste regional por duas escalas de vizinhança."""
    _,w,h,l=texture(data)
    def energy(r):
        return mean(abs(l[y][x]-mean(l[j][i] for j in range(y-r,y+r+1) for i in range(x-r,x+r+1))) for y in range(r,h-r) for x in range(r,w-r))
    a,b=energy(1),energy(min(3,(min(h,w)-1)//2))
    return dict(alerta=a<3 or a>55,fino=a,regional=b,nitidez=max(.72,min(1.6,1.35-a/60)))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
