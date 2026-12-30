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
    """Agrupa finais por fatos, local e resolução para medir escolhas que convergem ao mesmo efeito."""
    paths=story(data);ends=collections.Counter()
    for path in paths:
        facts=set()
        for e in path:facts.difference_update(e['remove']);facts.update(e['set'])
        ends[(path[-1]['place'],tuple(sorted(facts)),tuple(sorted(path[-1]['resolve'])))]+=1
    return dict(alerta=len(ends)<2,finais=len(ends),convergencia=max(ends.values())/len(paths))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
