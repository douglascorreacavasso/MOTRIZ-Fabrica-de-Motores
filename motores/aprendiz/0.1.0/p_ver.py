"""Peças de fabricade-receita-receitas-v31: aprender_acoes, nomes."""
from __future__ import annotations

from p_base import digest

from collections import defaultdict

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

def aprender_acoes(d):
    obj(d); u=universo(d)
    def parse(r):
        a=nomes([r.get('acao')],1)[0]; pre=estado(r.get('antes'),u); ok=r.get('sucesso')
        if type(ok)!=bool: raise ValueError('Sucesso booleano obrigatório')
        pos=estado(r.get('depois'),u) if ok else None
        return a,pre,ok,pos
    tr,ho=grupos(d,parse)
    if {(a,p) for a,p,_,_ in tr}&{(a,p) for a,p,_,_ in ho}: raise ValueError('Estados da mesma ação não podem cruzar treino e validação')
    by=defaultdict(list)
    for r in tr: by[r[0]].append(r)
    modelos={}
    for a,rows in sorted(by.items()):
        succ=[(p,q) for _,p,ok,q in rows if ok]; fail=[p for _,p,ok,_ in rows if not ok]
        if not succ: continue
        req=set.intersection(*(set(p) for p,q in succ)); forbid=set.intersection(*(set(u-p) for p,q in succ)); add=set.union(*(set(q-p) for p,q in succ)); rem=set.union(*(set(p-q) for p,q in succ))
        contrad=bool(add&rem) or any(req<=p and not forbid&p for p in fail) or any((p-rem)|add != q for p,q in succ)
        modelos[a]={'requer':sorted(req),'impede':sorted(forbid),'acrescenta':sorted(add),'remove':sorted(rem),'sucessos_treino':len(succ),'falhas_treino':len(fail),'consistente':not contrad}
    resultados=[]
    for a,p,ok,q in ho:
        m=modelos.get(a); previsto=None
        if m and m['consistente'] and set(m['requer'])<=p and not set(m['impede'])&p: previsto=(p-set(m['remove']))|set(m['acrescenta'])
        status='abstencao' if previsto is None else ('correto' if ok and previsto==q else 'contraexemplo')
        resultados.append({'acao':a,'estado':status,'previsto':sorted(previsto) if previsto is not None else None})
    return {**env(d,'modelo_acoes'),'modelos':modelos,'validacao':resultados,'cobertura':sum(r['estado']!='abstencao' for r in resultados)/len(ho),'contraexemplos':sum(r['estado']=='contraexemplo' for r in resultados),'aviso':'Modelo conjuntivo empírico; não prova causalidade nem segurança fora do universo observado. Falta de cobertura implica abstenção.'}
