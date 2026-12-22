"""Peças de fabricade-receita-receitas-v32: replanejar."""
from __future__ import annotations

from p_base import digest

from p_v31 import obj, nomes, universo, estado

from heapq import heappush, heappop

def envelope(d,t):
    return dict(tipo=t,versao='32.0',evidencia_sha256=digest(d),estado_publicacao='candidato',politica='somente_simulacao')

def unicos(x,lim=128,vazio=False):
    s=nomes(x,lim,vazio)
    if len(s)!=len(set(s)): raise ValueError('Nomes repetidos')
    return s

def replanejar(d):
    obj(d); u=universo(d); initial=estado(d.get('atual'),u); goal=d.get('objetivo'); obj(goal)
    if not set(goal)<=u or any(type(v)!=bool for v in goal.values()):raise ValueError('Objetivo inválido')
    rows=d.get('acoes'); blocked=set(unicos(d.get('bloqueadas',[]),128,True)); cap=d.get('max_expansoes',1000)
    if type(cap)!=int or not 0<=cap<=10000 or not isinstance(rows,list) or len(rows)>128:raise ValueError('Limites inválidos')
    actions=[]; used=set()
    for a in rows:
        obj(a); name=nomes([a.get('nome')],1)[0]; cost=a.get('custo',1)
        if name in used or type(cost)!=int or not 1<=cost<=1000000:raise ValueError('Nome duplicado ou custo inválido')
        used.add(name); parts=[frozenset(unicos(a.get(k,[]),64,True)) for k in ('requer','impede','acrescenta','remove')]; p,n,add,rem=parts
        if not (p|n|add|rem)<=u or p&n or add&rem:raise ValueError('Fatos desconhecidos ou efeitos conflitantes')
        if name not in blocked:actions.append((name,cost,p,n,add,rem))
    if not blocked<=used:raise ValueError('Ação bloqueada desconhecida')
    q=[(0,(),initial)]; best={initial:0}; expanded=0
    while q:
        cost,path,s=heappop(q)
        if best[s]!=cost:continue
        if all((k in s)==v for k,v in goal.items()):
            return {**envelope(d,'replanejamento'),'estado':'plano_encontrado','passos':list(path),'custo':cost,'estado_final':{k:k in s for k in sorted(u)},'expansoes':expanded}
        if expanded>=cap:return {**envelope(d,'replanejamento'),'estado':'busca_incompleta','expansoes':expanded}
        expanded+=1
        for name,c,p,n,add,rem in actions:
            if p<=s and not n&s:
                nxt=(s-rem)|add; nc=cost+c
                if nc<best.get(nxt,float('inf')):
                    if len(best)>=50000 and nxt not in best:return {**envelope(d,'replanejamento'),'estado':'busca_incompleta','expansoes':expanded,'motivo':'limite de estados'}
                    best[nxt]=nc;heappush(q,(nc,path+(name,),nxt))
    return {**envelope(d,'replanejamento'),'estado':'sem_plano_no_modelo','expansoes':expanded}
