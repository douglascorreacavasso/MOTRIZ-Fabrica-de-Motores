import math, statistics, collections, heapq, re
from statistics import fmean as mean

def story(data):
    paths=data['paths']
    if not isinstance(paths,list) or not 1<=len(paths)<=64:raise ValueError
    for path in paths:
        if not isinstance(path,list) or not 2<=len(path)<=48:raise ValueError
        for e in path:
            for k in ('id','place','text','goal'):
                if not isinstance(e[k],str) or not e[k].strip() or len(e[k])>1600:raise ValueError
            for k in ('intro','cast','set','needs','remove','promise','resolve','tags'):
                if not isinstance(e[k],list) or len(e[k])>32 or any(not isinstance(x,str) or not x for x in e[k]):raise ValueError
            if type(e['time'])!=int or type(e['tension'])!=int or not 0<=e['tension']<=10:raise ValueError
    return paths

def analisar(data):
    """Mede concentração de presença pelo índice de Herfindahl e ausências longas dos protagonistas."""
    scores=[];absent=[]
    for i,path in enumerate(story(data)):
        c=collections.Counter(x for e in path for x in e['cast'])
        scores.append(sum((v/sum(c.values()))**2 for v in c.values()) if c else 1)
        if not set(path[0]['cast'])&set(path[-1]['cast']):absent.append(i)
    return dict(alerta=mean(scores)>.85 or bool(absent),concentracao=mean(scores),ausentes=absent)

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
