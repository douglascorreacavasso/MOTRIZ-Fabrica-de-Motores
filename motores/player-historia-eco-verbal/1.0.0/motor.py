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
    """Identifica cenas diferentes com frases recicladas por sobreposição de trigramas lexicais."""
    found=set()
    for path in story(data):
        seen=[]
        for e in path:
            tokens=re.findall(r'\w+',e['text'].casefold());grams=set(zip(tokens,tokens[1:],tokens[2:]))
            for id,g in seen:
                if e['id']!=id and grams and len(grams&g)/len(grams|g)>.65:found.add((id,e['id']))
            seen.append((e['id'],grams))
    return dict(alerta=bool(found),pares=sorted(found))

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
