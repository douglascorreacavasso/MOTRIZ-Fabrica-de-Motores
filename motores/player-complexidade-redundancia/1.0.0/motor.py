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
    """Mede a redundância de rotas até o fim com fluxo máximo por arestas independentes."""
    n,edges,adj,walk=graph(data)
    capacity=[[0]*n for _ in range(n)]
    for u,v,*_ in edges:capacity[u][v]=1
    routes=0
    while True:
        prev={0:0};q=[0]
        for u in q:
            for v,c in enumerate(capacity[u]):
                if c and v not in prev:prev[v]=u;q.append(v)
        if n-1 not in prev:break
        v=n-1
        while v:
            u=prev[v];capacity[u][v]-=1;capacity[v][u]+=1;v=u
        routes+=1
    return dict(alerta=routes<2,rotas=routes)

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
