"""Peças de fabricade-receita-receitas-v31: conformidade, obj, nomes, grupos, universo, estado."""
from __future__ import annotations

from p_base import digest

def obj(d):
    if not isinstance(d,dict): raise ValueError('Objeto esperado')

def nomes(x,lim=128,vazio=False):
    if not isinstance(x,list) or len(x)>lim or (not vazio and not x) or any(not isinstance(s,str) or not 1<=len(s)<=128 for s in x): raise ValueError('Lista de nomes inválida')
    return tuple(x)

def env(d,t):
    return {'tipo':t,'versao':'31.0','evidencia_sha256':digest(d),'estado_publicacao':'candidato','politica':'somente_simulacao'}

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

def distancia(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        cur=[i]
        for j,y in enumerate(b,1): cur.append(min(prev[j]+1,cur[-1]+1,prev[j-1]+(x!=y)))
        prev=cur
    return prev[-1]

def conformidade(d):
    obj(d); variants=d.get('variantes'); obs=nomes(d.get('observado'),128,True)
    if not isinstance(variants,list) or not 1<=len(variants)<=128: raise ValueError('1 a 128 variantes obrigatórias')
    vs=sorted(set(nomes(v) for v in variants)); ranked=sorted((distancia(obs,v),v) for v in vs); cost,v=ranked[0]
    # full DP for closest variant; reconstruct exact edit script, with deterministic tie breaking.
    a=obs;b=v; dp=[list(range(len(b)+1))]
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1): row.append(min(dp[-1][j]+1,row[-1]+1,dp[-1][j-1]+(x!=y)))
        dp.append(row)
    edits=[];i=len(a);j=len(b)
    while i or j:
        if i and j and dp[i][j]==dp[i-1][j-1]+(a[i-1]!=b[j-1]):
            edits.append({'op':'igual' if a[i-1]==b[j-1] else 'substituir','de':a[i-1],'para':b[j-1]}); i-=1;j-=1
        elif i and dp[i][j]==dp[i-1][j]+1: edits.append({'op':'remover','de':a[i-1]});i-=1
        else: edits.append({'op':'inserir','para':b[j-1]});j-=1
    return {**env(d,'conformidade'),'distancia':cost,'variante':list(v),'edicoes':edits[::-1],'empates':sum(c==cost for c,_ in ranked),'conforme':cost==0,'aviso':'Distância de edição de sequências finitas; não implica autorização de reparo, concorrência ou causalidade.'}
