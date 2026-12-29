"""Peças de fabricade-receita-receitas-v32: parametricas."""
from __future__ import annotations

from p_base import digest

from p_v31 import obj, nomes, grupos

def envelope(d,t):
    return dict(tipo=t,versao='32.0',evidencia_sha256=digest(d),estado_publicacao='candidato',politica='somente_simulacao')

def unicos(x,lim=128,vazio=False):
    s=nomes(x,lim,vazio)
    if len(s)!=len(set(s)): raise ValueError('Nomes repetidos')
    return s

def parametricas(d):
    """Infer role references from explicitly annotated demonstrations, not raw media."""
    obj(d); roles=unicos(d.get('papeis'),16)
    def parse(r):
        p=r.get('vinculos'); seq=r.get('passos')
        if not isinstance(p,dict) or set(p)!=set(roles): raise ValueError('Vínculos incompletos')
        vals=unicos([p[k] for k in roles],16)
        if not isinstance(seq,list) or not 1<=len(seq)<=128: raise ValueError('Passos inválidos')
        out=[]
        for a in seq:
            obj(a); name=nomes([a.get('acao')],1)[0]; args=nomes(a.get('args'),16,True)
            out.append((name,args))
        return tuple(vals),tuple(out)
    tr,ho=grupos(d,parse)
    if {v for v,s in tr}&{v for v,s in ho}: raise ValueError('Vínculos repetidos entre treino e validação')
    first=tr[0][1]; template=[]; consistent=True
    if any(len(s)!=len(first) or any(a!=b or len(x)!=len(y) for (a,x),(b,y) in zip(first,s)) for v,s in tr): consistent=False
    if consistent:
        for j,(name,args) in enumerate(first):
            tokens=[]
            for k,_ in enumerate(args):
                col=tuple(s[j][1][k] for v,s in tr)
                candidates=[role for i,role in enumerate(roles) if all(x==v[i] for x,(v,s) in zip(col,tr))]
                # Constant versus role is ambiguous unless role values varied in training.
                if len(set(col))>1 and len(candidates)==1: tokens.append({'papel':candidates[0]})
                elif len(set(col))==1 and not candidates: tokens.append({'literal':col[0]})
                else: consistent=False;break
            if not consistent:break
            template.append({'acao':name,'args':tokens})
    results=[]
    for v,s in ho:
        pred=None
        if consistent:
            p=dict(zip(roles,v));pred=tuple((a['acao'],tuple(p[t['papel']] if 'papel' in t else t['literal'] for t in a['args'])) for a in template)
        results.append({'estado':'abstencao' if pred is None else ('correto' if pred==s else 'contraexemplo'),'previsto':None if pred is None else [{'acao':a,'args':list(x)} for a,x in pred]})
    return {**envelope(d,'receita_parametrica'),'modelo':template if consistent else None,'validacao':results,'cobertura':sum(r['estado']!='abstencao' for r in results)/len(ho),'contraexemplos':sum(r['estado']=='contraexemplo' for r in results),'aviso':'Papéis anotados; argumentos ambíguos ou não explicados causam abstenção. Não infere tipos ou causalidade.'}
