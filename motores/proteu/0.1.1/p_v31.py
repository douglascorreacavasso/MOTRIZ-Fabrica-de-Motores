"""Peças de fabricade-receita-receitas-v31: obj, nomes, grupos, universo, estado."""
from __future__ import annotations

def obj(d):
    if not isinstance(d,dict): raise ValueError('Objeto esperado')

def nomes(x,lim=128,vazio=False):
    if not isinstance(x,list) or len(x)>lim or (not vazio and not x) or any(not isinstance(s,str) or not 1<=len(s)<=128 for s in x): raise ValueError('Lista de nomes inválida')
    return tuple(x)

def universo(d):
    u=nomes(d.get('fatos'),64)
    if len(u)!=len(set(u)): raise ValueError('Fatos repetidos')
    return frozenset(u)

def estado(x,u):
    if not isinstance(x,dict) or set(x)!=u or any(type(v)!=bool for v in x.values()): raise ValueError('Estado deve especificar todos os fatos booleanos; desconhecido não é falso')
    return frozenset(k for k,v in x.items() if v)

def grupos(d,parse):
    seen=set(); out=[]
    for campo in ('treino','validacao'):
        rows=d.get(campo)
        if not isinstance(rows,list) or not 1<=len(rows)<=256: raise ValueError('Treino e validação obrigatórios: 1 a 256 registros')
        group=[]
        for r in rows:
            obj(r); ident=r.get('id')
            if not isinstance(ident,str) or not 1<=len(ident)<=128 or ident in seen: raise ValueError('ID ausente ou repetido entre conjuntos')
            seen.add(ident); group.append(parse(r))
        out.append(group)
    return out
