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
    """Estima direção predominante e coerência pelo tensor de estrutura dos gradientes."""
    _,w,h,l=texture(data)
    xx=xy=yy=0
    for j in range(1,h-1):
        for i in range(1,w-1):
            x=l[j][i+1]-l[j][i-1];y=l[j+1][i]-l[j-1][i]
            xx+=x*x;xy+=x*y;yy+=y*y
    coh=math.hypot(xx-yy,2*xy)/max(1,xx+yy)
    return dict(alerta=coh>.86,coerencia=coh,angulo=.5*math.degrees(math.atan2(2*xy,xx-yy)))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
