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
    """Estima sobrecarga de leitura por palavras, conceitos novos e distância entre decisões."""
    heavy=[];maximum=0
    for i,path in enumerate(story(data)):
        load=0
        for e in path:
            load+=len(e['text'].split())+6*len(e['intro'])+4*len(e['promise'])
            maximum=max(maximum,load)
            if load>95:heavy.append([i,e['id']])
            if {'escolha','acao'}&set(e['tags']):load=0
    return dict(alerta=bool(heavy),trechos=heavy,carga=maximum)

def executar(entrada,parametros=None):
    try:
        dados=entrada['dados']
        if not isinstance(dados,dict):raise ValueError
        return analisar(dados)
    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
        return {'erro':'Dados ausentes, inconsistentes ou fora dos limites do contrato.'}
