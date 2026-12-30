"""Audit declared dependencies against observed import metadata and runtime probe reports; no install, I/O or network."""
import re,sys
NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,79}\Z")
MODULE=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,79}(?:\.[A-Za-z_][A-Za-z0-9_]{0,79}){0,5}\Z")
DIST=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
VERSION=re.compile(r"\d{1,8}(?:\.\d{1,8}){0,5}\Z")
SPEC=re.compile(r"(==|>=|<=|>|<)\s*(\d{1,8}(?:\.\d{1,8}){0,5})\Z")
def canonical(s):return re.sub(r"[-_.]+","-",s.lower())
def ver(s):return tuple(int(x) for x in s.split("."))+(0,)*(6-len(s.split(".")))
def test_version(s,clauses):
    if not isinstance(s,str) or not VERSION.fullmatch(s):return None
    x=ver(s)
    for op,v in clauses:
        y=ver(v)
        if not {"==":x==y,">=":x>=y,"<=":x<=y,">":x>y,"<":x<y}[op]:return False
    return True
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    obs=d.get("imports");decl=d.get("declaradas");local=d.get("locais",[]);mapping=d.get("mapeamento",{});probes=d.get("runtime",{});frozen=d.get("runtime_congelado",False)
    if type(frozen) is not bool:return {"erro":"runtime_congelado"}
    if not isinstance(obs,list) or not isinstance(decl,list) or not isinstance(local,list) or len(obs)>200 or len(decl)>100 or len(local)>100 or not isinstance(mapping,dict) or not isinstance(probes,dict) or len(mapping)>200 or len(probes)>200:return {"erro":"limites"}
    if any(not isinstance(n,str) or not NAME.fullmatch(n) for n in local):return {"erro":"modulo local"}
    if any(not isinstance(k,str) or not MODULE.fullmatch(k) or not isinstance(v,str) or not DIST.fullmatch(v) for k,v in mapping.items()):return {"erro":"mapeamento"}
    if any(not isinstance(x,dict) or set(x)-{"modulo","opcional"} or not isinstance(x.get("modulo"),str) or not MODULE.fullmatch(x["modulo"]) or type(x.get("opcional",False)) is not bool for x in obs):return {"erro":"observacao"}
    known={};issues=[];unknown=[]
    for spec in decl:
        if not isinstance(spec,str) or len(spec)>160:return {"erro":"declaracao"}
        m=re.fullmatch(r"\s*([A-Za-z0-9][A-Za-z0-9_.-]{0,79})\s*(.*?)\s*",spec)
        if not m:return {"erro":"declaracao"}
        n=canonical(m[1])
        if n in known:return {"erro":"declaracao duplicada"}
        raw=m[2];clauses=[]
        if raw:
            for part in raw.split(","):
                q=SPEC.fullmatch(part.strip())
                if not q:unknown.append({"codigo":"restricao_nao_suportada","distribuicao":n});clauses=None;break
                clauses.append(q.groups())
        known[n]=clauses
    modules={}
    for o in obs:
        n=o["modulo"];modules[n]=modules.get(n,True) and o.get("opcional",False)
    for n,opt in sorted(modules.items()):
        root=n.split(".")[0]
        if n in local or root in local:continue
        if root in sys.stdlib_module_names:
            r=probes.get(n)
            if isinstance(r,dict) and r.get("importavel") is False and not opt:issues.append({"codigo":"runtime_stdlib_indisponivel","modulo":n})
            elif frozen and (not isinstance(r,dict) or type(r.get("importavel")) is not bool) and not opt:unknown.append({"codigo":"runtime_stdlib_sem_prova","modulo":n})
            continue
        dist=mapping.get(n,mapping.get(root))
        if dist is None:
            # Only exact distribution names already declared; do not guess cv2 -> opencv.
            if canonical(root) in known:dist=root
            else:unknown.append({"codigo":"import_sem_mapeamento","modulo":n,"opcional":opt});continue
        dist=canonical(dist)
        if dist not in known and not opt:issues.append({"codigo":"dependencia_nao_declarada","modulo":n,"distribuicao":dist})
        r=probes.get(n)
        if not isinstance(r,dict) or type(r.get("importavel")) is not bool:unknown.append({"codigo":"runtime_sem_prova","modulo":n});continue
        if not r["importavel"]:
            if not opt:issues.append({"codigo":"runtime_indisponivel","modulo":n})
            continue
        if dist in known and known[dist]:
            ok=test_version(r.get("versao"),known[dist])
            if ok is False:issues.append({"codigo":"versao_incompativel","modulo":n,"distribuicao":dist})
            if ok is None:unknown.append({"codigo":"versao_sem_prova","modulo":n})
    return {"resultado":{"estado":"corrigir" if issues else "abstencao" if unknown else "sem_indicio","problemas":issues,"incertos":unknown,"instalou":False,"aviso":"metadados fornecidos; não prova todas as dependências dinâmicas"}}

