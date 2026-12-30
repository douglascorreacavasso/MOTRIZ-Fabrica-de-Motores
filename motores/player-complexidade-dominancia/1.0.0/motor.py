import math, statistics, collections, heapq, re
from statistics import fmean as mean

def graph(data):
    n=data['n']
    edges=data['edges']
    if type(n)!=int or not 2<=n<=128 or not isinstance(edges,list) or not 1<=len(edges)<=512:raise ValueError
    adj=[[] for _ in range(n)]
    for edge in edges:
        if not isinstance(edge,(list,tuple)) or len(edge)!=5:raise ValueError
        u,v,cost,risk,reward=edge
        if any(type(t)!=int for t in edge) or min(u,v)<0 or max(u,v)>=n or min(cost,risk,reward)<0 or max(cost,risk,reward)>1000:raise ValueError
        adj[u].append((v,cost,risk,reward))
    if adj[-1]:raise ValueError
    def walk(start,blocked=-1,reverse=False):
        seen={start};queue=[start]
        for u in queue:
            for a,b,*_ in edges:
                if reverse:a,b=b,a
                if a==u and b!=blocked and b not in seen:seen.add(b);queue.append(b)
        return seen
    return n,edges,adj,walk

def analisar(data):
    """Localiza ações dominadas com o mesmo destino, considerando risco, custo e retorno."""
    n,edges,adj,walk=graph(data)
    bad=[]
    for i,(u,v,c,r,b) in enumerate(edges):
        if any(j==v and x<=c and y<=r and z>=b and (x<c or y<r or z>b) for j,x,y,z in adj[u]):bad.append(i)
    return dict(alerta=bool(bad),dominadas=bad,fracao=len(bad)/len(edges))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
