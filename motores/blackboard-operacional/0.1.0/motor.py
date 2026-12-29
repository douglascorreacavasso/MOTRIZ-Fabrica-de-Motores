"""BLACKBOARD OPERACIONAL 0.1.0 — proposta de transição pura e estado JSON.
Não autentica pessoas nem substitui armazenamento CAS/ACL do controlador.
Nenhuma leitura/escrita de arquivos, execução, rede ou acesso a memória privada.
"""
from __future__ import annotations
import hashlib
import json
import math
import re

SCHEMA = "motriz.blackboard-operacional/v1"
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
SHA = re.compile(r"^[0-9a-f]{64}$")
MAX_EVENTS = 96
MAX_FACTS = 64
MAX_NS = 16
MAX_STATE_BYTES = 524288
MAX_VALUE_BYTES = 4096
MAX_TICK = 1000000
OPS = {"iniciar","publicar","ler","avancar","encerrar","recibos"}
MUT = {"publicar","avancar","encerrar"}
ZERO = "0"*64

def need(cond, msg):
    if not cond:
        raise ValueError(msg)

def obj(x, label):
    need(isinstance(x,dict),f"{label}: objeto requerido")
    return x

def keys(x, required, optional=()):
    need(set(required)<=set(x) and set(x)<=set(required)|set(optional),"campos ausentes ou desconhecidos")

def ident(x, label):
    need(isinstance(x,str) and ID.fullmatch(x) is not None,f"{label}: identificador inválido")
    return x

def digest_check(x, label):
    need(isinstance(x,str) and SHA.fullmatch(x) is not None,f"{label}: SHA-256 inválido")
    return x

def integer(x, lo, hi, label):
    need(type(x) is int and lo<=x<=hi,f"{label}: inteiro fora dos limites")
    return x

def validate_json(x, depth=0):
    need(depth<=12,"JSON profundo demais")
    if x is None or type(x) in (str,bool):
        if type(x) is str: need(len(x)<=4096,"texto excede limite")
    elif type(x) is int:
        need(abs(x)<=9007199254740991,"inteiro não-portável")
    elif type(x) is float:
        need(math.isfinite(x),"número não-finito")
    elif isinstance(x,list):
        need(len(x)<=300,"lista excede limite")
        for y in x: validate_json(y,depth+1)
    elif isinstance(x,dict):
        need(len(x)<=300 and all(type(k) is str and 0<len(k)<=128 for k in x),"chave ou objeto inválido")
        for y in x.values(): validate_json(y,depth+1)
    else: raise ValueError("valor não é JSON portátil")

def canonical(x):
    validate_json(x)
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf8")

def h(x):
    return hashlib.sha256(canonical(x)).hexdigest()

def without(x,key):
    return {k:v for k,v in x.items() if k!=key}

def roles(xs):
    need(isinstance(xs,list) and len(xs)<=32,"papéis inválidos")
    a=[ident(x,"papel ACL") for x in xs]
    need(len(a)==len(set(a)),"papel ACL duplicado")
    return a

def policy(x):
    x=obj(x,"politica")
    need(1<=len(x)<=MAX_NS,"quantidade de namespaces inválida")
    out={}
    for ns,v in x.items():
        ident(ns,"namespace")
        v=obj(v,"ACL")
        keys(v,("leitura","escrita"))
        out[ns]={"leitura":sorted(roles(v["leitura"])),"escrita":sorted(roles(v["escrita"]))}
    return out

def validate_grant(d):
    p=ident(d["projeto"],"projeto");m=ident(d["missao"],"missão")
    actor=ident(d["papel"],"papel");op=d["op"]
    a=obj(d["autorizacao"],"autorizacao")
    keys(a,("projeto","missao","papel","escopos","referencia"))
    need((a["projeto"],a["missao"],a["papel"])==(p,m,actor),"autorização de outro escopo")
    esc=a["escopos"]
    need(isinstance(esc,list) and all(isinstance(x,str) and x in OPS for x in esc)
         and len(set(esc))==len(esc) and op in esc,"escopo declarado não permite operação")
    ref=ident(a["referencia"],"referência de autorização")
    return p,m,actor,ref

def diag(status, s, note=None, **extras):
    result={"status":status,"revisao":s["revisao"],"tick":s["tick"],"digest_estado":s["digest"],
            "projeto":s["projeto"],"missao":s["missao"],"encerrado":s["encerrado"],"mudanca":False}
    if note:result["motivo"]=note
    result.update(extras)
    return result

def event(s,op, actor, authref, idempotency, command_digest, ns=None, key=None, fact=None, expired=()):
    prev=s["eventos"][-1]["digest"] if s["eventos"] else ZERO
    e={"revisao":s["revisao"],"tick":s["tick"],"op":op,"papel":actor,
       "autorizacao_ref":authref,"idempotencia":idempotency,"digest_comando":command_digest,
       "namespace":ns,"chave":key,"digest_fato":fact,
       "removidos":[list(x) for x in expired],"prev":prev}
    e["digest"]=h(e)
    s["eventos"].append(e)
    return e

def seal(s):
    s["digest"]=h(without(s,"digest"))
    need(len(canonical(s))<=MAX_STATE_BYTES,"estado excedeu limite")
    return s

def allowed(s,ns,actor,action):
    return ns in s["politica"] and actor in s["politica"][ns][action]

def state_validate(s):
    s=obj(s,"estado")
    keys(s,("schema","projeto","missao","dono","politica","revisao","tick","encerrado","fatos","eventos","digest"))
    need(s["schema"]==SCHEMA,"schema não suportado")
    for k in ("projeto","missao","dono"): ident(s[k],k)
    need(policy(s["politica"])==s["politica"],"política não-canônica")
    rev=integer(s["revisao"],0,MAX_EVENTS-1,"revisão")
    tick=integer(s["tick"],0,MAX_TICK,"tick")
    need(type(s["encerrado"]) is bool,"encerrado inválido")
    events=s["eventos"]
    need(isinstance(events,list) and len(events)==rev+1 and 1<=len(events)<=MAX_EVENTS,"cadeia/revisão incoerente")
    seen=set(); prev=ZERO; last_tick=0; reconstructed={}; closed=False
    for i,e in enumerate(events):
        e=obj(e,"evento")
        keys(e,("revisao","tick","op","papel","autorizacao_ref","idempotencia","digest_comando","namespace","chave","digest_fato","removidos","prev","digest"))
        need(not closed,"evento depois do encerramento")
        need(type(e["revisao"]) is int and e["revisao"]==i,"revisão de evento incoerente")
        et=integer(e["tick"],last_tick,MAX_TICK,"tick evento")
        role=ident(e["papel"],"papel evento")
        ident(e["autorizacao_ref"],"referência evento")
        idem=ident(e["idempotencia"],"idempotência")
        need((role,idem) not in seen,"idempotência duplicada na cadeia")
        seen.add((role,idem))
        digest_check(e["digest_comando"],"comando")
        need(e["prev"]==prev and digest_check(e["digest"],"evento")==h(without(e,"digest")),"cadeia de eventos corrompida")
        op=e["op"];ns=e["namespace"];key=e["chave"]
        removed=e["removidos"]
        need(isinstance(removed,list) and len(removed)<=MAX_FACTS,"remoções evento inválidas")
        if i==0:
            need(op=="iniciar" and role==s["dono"] and et==0 and ns is None and key is None and e["digest_fato"] is None and not removed,"evento inicial inválido")
        elif op=="publicar":
            need(et==last_tick and allowed(s,ident(ns,"namespace evento"),role,"escrita"),"publicação histórica fora do ACL")
            ident(key,"chave evento")
            need(not removed,"publicação com remoções")
            reconstructed[(ns,key)]=digest_check(e["digest_fato"],"fato evento")
        elif op in ("avancar","encerrar"):
            need(role==s["dono"] and ns is None and key is None and e["digest_fato"] is None,"controle histórico inválido")
            need((op=="avancar" and et>last_tick) or (op=="encerrar" and et==last_tick),"tick de controle inválido")
            for item in removed:
                need(isinstance(item,list) and len(item)==3,"remoção inválida")
                n,k,fd=item
                need(reconstructed.get((n,k))==fd and fd is not None,"remoção histórica divergente")
                del reconstructed[(n,k)]
            if op=="encerrar":
                closed=True; need(not reconstructed,"encerramento não removeu todos os fatos")
        else:raise ValueError("operação histórica inválida")
        last_tick=et;prev=e["digest"]
    need(last_tick==tick and closed==s["encerrado"],"estado de controle divergente")
    facts=obj(s["fatos"],"fatos")
    actual={}
    for ns,kv in facts.items():
        need(ns in s["politica"],"namespace de fato desconhecido")
        kv=obj(kv,"fatos namespace");need(bool(kv),"namespace vazio não-canônico")
        for key,f in kv.items():
            ident(key,"chave fato");f=obj(f,"fato")
            keys(f,("namespace","chave","valor","autor","origem","expira_em","digest"))
            need((f["namespace"],f["chave"])==(ns,key),"fato deslocado")
            need(allowed(s,ns,ident(f["autor"],"autor fato"),"escrita"),"autor inválido")
            origem=obj(f["origem"],"origem fato");keys(origem,("motor","recibo_sha256"))
            ident(origem["motor"],"motor");digest_check(origem["recibo_sha256"],"recibo")
            integer(f["expira_em"],tick+1,MAX_TICK+100,"expiração")
            need(len(canonical(f["valor"]))<=MAX_VALUE_BYTES,"valor excedeu limite")
            fd=digest_check(f["digest"],"fato")
            need(fd==h(without(f,"digest")),"digest de fato divergente")
            actual[(ns,key)]=fd
    need(len(actual)<=MAX_FACTS and actual==reconstructed,"fatos divergentes da cadeia")
    need(digest_check(s["digest"],"estado")==h(without(s,"digest")),"digest de estado divergente")
    need(len(canonical(s))<=MAX_STATE_BYTES,"estado excedeu limite")
    return s

def command_digest(d):
    # State not bound here: original CAS revision, grant and operation remain bound.
    return h(without(d,"estado"))

def append_capacity(s):
    need(len(s["eventos"])<MAX_EVENTS,"checkpoint cheio; encerre/exporte antes do limite")
    # Reserve one event for closing, so a full board can still be safely closed.

def run(d):
    d=obj(d,"dados")
    need(isinstance(d.get("op"),str) and d["op"] in OPS,"operação desconhecida")
    op=d["op"]
    common=("op","projeto","missao","papel","autorizacao")
    fields={"iniciar":(("politica","idempotencia"),()),
            "publicar":(("estado","revisao_esperada","idempotencia","namespace","chave","valor","ttl","origem"),("digest_anterior",)),
            "ler":(("estado","namespace"),("chave",)),
            "avancar":(("estado","revisao_esperada","idempotencia","delta"),()),
            "encerrar":(("estado","revisao_esperada","idempotencia"),()),
            "recibos":(("estado",),("namespace",))}
    required,optional=fields[op];keys(d,common+required,optional)
    project,mission,actor,ref=validate_grant(d)
    if op=="iniciar":
        s={"schema":SCHEMA,"projeto":project,"missao":mission,"dono":actor,"politica":policy(d["politica"]),
           "revisao":0,"tick":0,"encerrado":False,"fatos":{},"eventos":[]}
        idem=ident(d["idempotencia"],"idempotência")
        e=event(s,op,actor,ref,idem,command_digest(d))
        seal(s)
        return diag("iniciado",s,mudanca=True,estado=s,recibo=e)
    s=state_validate(d["estado"])
    need((s["projeto"],s["missao"])==(project,mission),"estado de outra missão/projeto")
    if op=="ler":
        ns=ident(d["namespace"],"namespace")
        need(allowed(s,ns,actor,"leitura"),"ACL nega leitura")
        if "chave" in d:
            k=ident(d["chave"],"chave")
            f=s["fatos"].get(ns,{}).get(k)
            return diag("lido" if f else "ausente",s,fato=f)
        return diag("lido",s,fatos=s["fatos"].get(ns,{}))
    if op=="recibos":
        ns=d.get("namespace")
        if ns is not None:
            ident(ns,"namespace");need(allowed(s,ns,actor,"leitura"),"ACL nega recibos")
        out=[]
        for e in s["eventos"]:
            if e["namespace"] is not None:
                if ns is not None and e["namespace"]!=ns:continue
                if not allowed(s,e["namespace"],actor,"leitura") and e["papel"]!=actor:continue
                # Writer without read ACL sees its own receipt only in unfiltered own view.
                out.append({k:v for k,v in e.items() if k not in ("removidos","autorizacao_ref")})
            elif ns is None and e["papel"]==actor:
                # Control receipts never expose namespaces/facts removed from other roles.
                out.append({k:v for k,v in e.items() if k not in ("removidos","autorizacao_ref")})
        return diag("recibos",s,recibos=out,escopo="recibos filtrados, não exporta estado nem valores")
    # Mutation authorization before idempotence lookup; never grant from state.
    ns=None;key=None
    if op=="publicar":
        ns=ident(d["namespace"],"namespace");key=ident(d["chave"],"chave")
        need(allowed(s,ns,actor,"escrita"),"ACL nega publicação")
    else:need(actor==s["dono"],"controle exclusivo do dono")
    idem=ident(d["idempotencia"],"idempotência")
    expected=integer(d["revisao_esperada"],0,MAX_EVENTS-1,"revisão esperada")
    cmd=command_digest(d)
    old=next((e for e in s["eventos"] if e["papel"]==actor and e["idempotencia"]==idem),None)
    if old:
        if old["digest_comando"]!=cmd:return diag("conflito_idempotencia",s,"chave já vinculada a outro comando")
        return diag("duplicado",s,recibo=old)
    if s["encerrado"]:return diag("encerrado",s,"missão encerrada")
    if expected!=s["revisao"]:return diag("conflito_revisao",s,"CAS recusado sem sobrescrita")
    if len(s["eventos"])>=MAX_EVENTS-1 and op!="encerrar":
        return diag("limite_checkpoint",s,"reserva de um evento para encerramento")
    append_capacity(s)
    # Deep copy only after all guards; input unchanged.
    nxt=json.loads(canonical(s).decode("utf8"))
    nxt["revisao"]+=1; removed=[];fd=None
    if op=="publicar":
        ttl=integer(d["ttl"],1,100,"TTL lógico")
        o=obj(d["origem"],"origem");keys(o,("motor","recibo_sha256"))
        ident(o["motor"],"motor origem");digest_check(o["recibo_sha256"],"recibo origem")
        value=d["valor"];need(len(canonical(value))<=MAX_VALUE_BYTES,"valor excedeu limite")
        current=s["fatos"].get(ns,{}).get(key)
        if "digest_anterior" in d:digest_check(d["digest_anterior"],"digest anterior")
        if (current and d.get("digest_anterior")!=current["digest"]) or (not current and "digest_anterior" in d):
            return diag("conflito_fato",s,"substituição exige digest anterior explícito",
                        digest_fato_atual=current["digest"] if current else None)
        need(current is not None or sum(len(kv) for kv in s["fatos"].values())<MAX_FACTS,"limite de fatos")
        f={"namespace":ns,"chave":key,"valor":value,"autor":actor,"origem":o,"expira_em":s["tick"]+ttl}
        f["digest"]=h(f);fd=f["digest"]
        nxt["fatos"].setdefault(ns,{})[key]=f
    elif op=="avancar":
        delta=integer(d["delta"],1,100,"delta lógico")
        nxt["tick"]=integer(s["tick"]+delta,0,MAX_TICK,"tick futuro")
    elif op=="encerrar":
        nxt["encerrado"]=True
    if op in ("avancar","encerrar"):
        for n,kv in list(nxt["fatos"].items()):
            for k,f in list(kv.items()):
                if nxt["encerrado"] or f["expira_em"]<=nxt["tick"]:
                    removed.append((n,k,f["digest"]));del kv[k]
            if not kv:del nxt["fatos"][n]
    e=event(nxt,op,actor,ref,idem,cmd,ns,key,fd,sorted(removed))
    seal(nxt)
    return diag({"publicar":"publicado","avancar":"avancado","encerrar":"encerrado"}[op],nxt,
                mudanca=True,estado=nxt,recibo=e,removidos=len(removed))

def executar(entrada,parametros=None):
    try:
        e=obj(entrada,"entrada");keys(e,("dados",))
        result=run(e["dados"])
        return {"resultado":result,"etapas":["validacao_escopo_declarado","verificacao_estado_acl","proposta_cas_ou_consulta","recibo_deterministico"],
                }
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as e:
        return {"erro":str(e)[:300]}

