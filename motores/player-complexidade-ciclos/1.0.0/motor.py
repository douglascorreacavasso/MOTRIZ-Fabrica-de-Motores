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
    """Detecta componentes fortemente conexas, armadilhas cíclicas e retornos de estado."""
    n,edges,adj,walk=graph(data)
    stack=[];indices={};low={};active=set();loops=[]
    def visit(i):
        indices[i]=low[i]=len(indices);stack.append(i);active.add(i)
        for j,*_ in adj[i]:
            if j not in indices:visit(j);low[i]=min(low[i],low[j])
            elif j in active:low[i]=min(low[i],indices[j])
        if indices[i]==low[i]:
            part=set()
            while i not in part:
                a=stack.pop();part.add(a);active.remove(a)
            if len(part)>1 or any(t==i for t,*_ in adj[i]):loops.append(part)
    visit(0)
    traps=sum(all(t in part for i in part for t,*_ in adj[i]) for part in loops)
    return dict(alerta=traps>0,ciclos=len(loops),fechados=traps)

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
