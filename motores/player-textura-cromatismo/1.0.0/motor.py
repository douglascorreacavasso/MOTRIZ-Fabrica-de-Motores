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
    """Detecta desvios cromáticos locais com mediana e desvio absoluto mediano dos canais oponentes."""
    a,w,h,l=texture(data)
    med=statistics.median
    pairs=[(r-g,b-g) for row in a for r,g,b in row]
    u,v=map(med,zip(*pairs))
    distances=[math.hypot(x-u,y-v) for x,y in pairs]
    center=med(distances);mad=med(abs(x-center) for x in distances)
    out=mean(d>center+max(30,4*mad) for d in distances)
    return dict(alerta=out>.06,atipicos=out,vermelho=u,azul=v,saturacao=1-.25*out)

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
