"""Peças de fabricade-receita-receitas-v31: obj, nomes."""
from __future__ import annotations

def obj(d):
    if not isinstance(d,dict): raise ValueError('Objeto esperado')

def nomes(x,lim=128,vazio=False):
    if not isinstance(x,list) or len(x)>lim or (not vazio and not x) or any(not isinstance(s,str) or not 1<=len(s)<=128 for s in x): raise ValueError('Lista de nomes inválida')
    return tuple(x)
