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
    """Identifica saltos entre o menor risco de duas etapas sucessivas por profundidade de busca."""
    n,edges,adj,walk=graph(data)
    depths={0:0};queue=[0];levels=collections.defaultdict(list)
    for u in queue:
        if adj[u]:levels[depths[u]].append(min(t[2] for t in adj[u]))
        for v,*_ in adj[u]:
            if v not in depths:depths[v]=depths[u]+1;queue.append(v)
    risks=[mean(x) for x in levels.values()]
    peaks=[i+1 for i,(a,b) in enumerate(zip(risks,risks[1:])) if b-a>3]
    return dict(alerta=bool(peaks),picos=peaks,curva=risks)

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
