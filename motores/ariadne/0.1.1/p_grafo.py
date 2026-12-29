"""Peças de fabricade-receita-receitas-v32: grafo_receita."""
from __future__ import annotations

from p_base import digest

from p_v31 import obj, nomes

def envelope(d,t):
    return dict(tipo=t,versao='32.0',evidencia_sha256=digest(d),estado_publicacao='candidato',politica='somente_simulacao')

def unicos(x,lim=128,vazio=False):
    s=nomes(x,lim,vazio)
    if len(s)!=len(set(s)): raise ValueError('Nomes repetidos')
    return s

def grafo_receita(d):
    obj(d); nodes=unicos(d.get('nos'),64); ns=set(nodes); edges=d.get('arestas',[])
    if not isinstance(edges,list) or len(edges)>4096:raise ValueError('Arestas inválidas')
    deps={n:set() for n in nodes}
    for edge in edges:
        a,b=nomes(edge,2)
        if a not in ns or b not in ns or a==b:raise ValueError('Aresta inválida')
        deps[b].add(a)
    layers=[];done=set()
    while done!=ns:
        layer=sorted(n for n in ns-done if deps[n]<=done)
        if not layer:raise ValueError('Ciclo no grafo')
        layers.append(layer);done.update(layer)
    ancestors={}
    for layer in layers:
        for n in layer: ancestors[n]=deps[n].union(*(ancestors[k] for k in deps[n]))
    reduced=[[a,b] for b in sorted(ns) for a in sorted(deps[b]) if not any(a in ancestors[k] for k in deps[b]-{a})]
    return {**envelope(d,'grafo_receita'),'ordem':[n for layer in layers for n in layer],'camadas':layers,'arestas_minimas':reduced,'aviso':'Ordem parcial declarada; camadas não autorizam paralelismo físico. Causalidade não inferida.'}
