"""CONVERGENCIA DE COMPETENCIAS: triagem conservadora, somente catalogo fornecido."""
import re
import unicodedata
import json
import hashlib

MAX_CAT=1024
MAX_CAP=64
MAX_PORT=64
NEG={"nao","sem","not","without","never","exclui","excluir","exceto","negado","negada","proibido","proibida"}
STOP={"de","da","do","das","dos","a","o","para","por","com","e","em","the","and","for","to","of","in"}
NATIVE={"verificado nativo","validado nativo","nativo validado","nativo verificado","verificada nativa","validada nativa","validacao nativa","execucao nativa comprovada","provado nativo","testado nativo","native verified","native validated","native tested","nativo"}
SPEC={"especificado","especificada","documentado","documentada","planejado","planejada","previsto","prevista","candidato","proposto","specified","planned"}
TYPE_ALIASES={"object":"objeto","dict":"objeto","dictionary":"objeto","string":"texto","str":"texto","text":"texto","int":"inteiro","integer":"inteiro","float":"numero","number":"numero","bool":"booleano","boolean":"booleano","array":"lista","list":"lista"}

def norm(s):
    if not isinstance(s,str): raise ValueError("texto esperado")
    return " ".join(re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKD",s.casefold()).encode("ascii","ignore").decode()))

def text(s,label,n=160):
    if not isinstance(s,str) or not s.strip() or len(s)>n:raise ValueError(label+": texto nao vazio limitado a "+str(n))
    return s.strip()

def isneg(s):
    return bool(set(norm(s).split())&NEG) or s.lstrip().startswith("!")

def name_of(x):
    for k in ("nome","capacidade","id"):
        if k in x:return x[k]
    raise ValueError("capacidade sem nome")

def aliases(data):
    if data is None:return {}
    if not isinstance(data,dict) or len(data)>128:raise ValueError("sinonimos deve ser mapa alias->termo canonico")
    out={}
    for a,b in data.items():
        a=text(a,"alias");b=text(b,"termo canonico")
        if isneg(a) or isneg(b):raise ValueError("sinonimo negado nao permitido")
        ka,kb=norm(a),norm(b)
        if not ka or not kb:raise ValueError("sinonimo vazio")
        if ka in out and out[ka]!=kb:raise ValueError("sinonimos conflitantes")
        if ka!=kb:out[ka]=kb
    if any(v in out for v in out.values()):raise ValueError("sinonimos devem apontar diretamente ao termo final; cadeia/ciclo rejeitado")
    return out

def capabilities(value,al,label):
    if not isinstance(value,list) or len(value)>MAX_CAP:raise ValueError(label+": lista de capacidades limitada")
    out=[]
    for c in value:
        if isinstance(c,str):n=text(c,label);scope=None;neg=isneg(n)
        elif isinstance(c,dict):
            n=text(name_of(c),label);scope=c.get("escopo")
            if scope is not None:scope=text(scope,"escopo")
            ne=c.get("negada",False)
            if not isinstance(ne,bool):raise ValueError("negada deve ser booleano")
            neg=ne or isneg(n)
        else:raise ValueError(label+": capacidade invalida")
        if scope is not None and isneg(scope):raise ValueError("escopo negado: use negada=true na capacidade")
        k=norm(n); sc=norm(scope) if scope else None
        if neg:k=" ".join(t for t in k.split() if t not in NEG)
        if not k:raise ValueError("capacidade sem termo")
        k=al.get(k,k)
        rec={"nome":n,"termo":k,"escopo":sc,"negada":neg}
        if (k,sc,neg) not in {(r["termo"],r["escopo"],r["negada"]) for r in out}:out.append(rec)
    return out

def lexical(a,b):
    x=set(a.split())-STOP;y=set(b.split())-STOP
    return len(x&y)/len(x|y) if x and y else 0.

def scope_match(a,b):
    if a is None and b is None:return "nao_especificado"
    if a==b:return "compativel"
    if a is None or b is None:return "a_confirmar"
    return "divergente"

def parse_ports(v,label):
    if v is None:return None
    if isinstance(v,dict):v=[{"nome":k,"tipo":t} for k,t in v.items()]
    if not isinstance(v,list) or len(v)>MAX_PORT:raise ValueError(label+": portas devem ser lista/mapa limitado")
    out={}
    for p in v:
        if not isinstance(p,dict):raise ValueError(label+": porta deve ser objeto")
        n=text(p.get("nome"),label+" nome")
        tipo=p.get("tipo")
        if tipo is not None:tipo=text(tipo,label+" tipo",80)
        t=norm(tipo) if tipo else None
        if t in {"qualquer","any","desconhecido","unknown",""}:t=None
        t=TYPE_ALIASES.get(t,t)
        req=p.get("obrigatorio",not p.get("opcional",False))
        if not isinstance(req,bool):raise ValueError(label+": obrigatorio deve ser booleano")
        k=norm(n)
        if not k or k in out:raise ValueError(label+": porta vazia ou repetida")
        out[k]={"nome":n,"tipo":t,"obrigatorio":req}
    return out

def compare_ports(pi,po,ci,co):
    details=[];bad=False;unk=False
    # Provider requirements must be satisfied by the proposal's guaranteed inputs.
    # Proposal required outputs must be guaranteed by provider output.
    for direction,required,offered in (("entrada",ci,pi),("saida",po,co)):
        if required is None or offered is None:
            unk=True;details.append({"direcao":direction,"status":"desconhecido","motivo":"portas nao declaradas"});continue
        for k,p in sorted(required.items()):
            if not p["obrigatorio"]:continue
            q=offered.get(k)
            if q is None or not q["obrigatorio"]:
                status="incompativel";reason="porta obrigatoria ausente ou nao garantida";bad=True
            elif p["tipo"] is None or q["tipo"] is None:
                status="desconhecido";reason="tipo ausente/aberto";unk=True
            elif p["tipo"]!=q["tipo"]:
                status="incompativel";reason="tipos diferentes; nenhum adaptador presumido";bad=True
            else:status="compativel";reason="tipo e obrigatoriedade coincidem"
            details.append({"direcao":direction,"porta":k,"status":status,"motivo":reason,"exigido":p["tipo"],"oferecido":q["tipo"] if q else None})
    return {"estado":"incompativel" if bad else ("desconhecido" if unk else "compativel"),"detalhes":details}

def evidence(row):
    raw=row.get("estado","desconhecido")
    st=norm(text(raw,"estado",80))
    ev=row.get("evidencia")
    refer=None;h=None
    if isinstance(ev,str):
        refer=text(ev,"evidencia",512)
    elif isinstance(ev,dict):
        refer=next((ev[k] for k in ("referencia","recibo","id","fonte","arquivo","url") if k in ev),None)
        if refer is not None:refer=text(refer,"referencia de evidencia",512)
        h=ev.get("sha256")
        if h is not None:
            if not isinstance(h,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",h):raise ValueError("sha256 de evidencia invalido")
            h=h.lower()
    elif ev is not None:raise ValueError("evidencia deve ser texto ou objeto")
    categoria="nativa_declarada_com_referencia" if st in NATIVE and (refer or h) else ("nativa_sem_referencia" if st in NATIVE else ("especificada" if st in SPEC else "desconhecida"))
    return {"estado_declarado":raw,"categoria":categoria,"referencia":refer,"sha256":h,"verificada_neste_motor":False}

def compare_caps(req,off):
    matches=[];uncertain=[];blocked=[];forbidden=[];uncovered=[]
    for q in req:
        eq=[x for x in off if x["termo"]==q["termo"]]
        if q["negada"]:
            pos=[x for x in eq if not x["negada"] and scope_match(q["escopo"],x["escopo"])!="divergente"]
            if pos:forbidden.append({"proposta":q["nome"],"catalogo":pos[0]["nome"],"motivo":"capacidade explicitamente excluida na proposta"})
            continue
        neg=[x for x in eq if x["negada"] and scope_match(q["escopo"],x["escopo"])!="divergente"]
        if neg:
            blocked.append({"proposta":q["nome"],"catalogo":neg[0]["nome"],"motivo":"negacao ou conflito impede cobertura"})
            uncovered.append(q["nome"]);continue
        pos=[x for x in eq if not x["negada"]]
        good=[x for x in pos if scope_match(q["escopo"],x["escopo"]) in ("nao_especificado","compativel")]
        if good:
            matches.append({"proposta":q["nome"],"catalogo":good[0]["nome"],"termo":q["termo"],"escopo":scope_match(q["escopo"],good[0]["escopo"]),"metodo":"termo_exato_ou_sinonimo_explicito"});continue
        if pos:
            uncertain.append({"proposta":q["nome"],"catalogo":pos[0]["nome"],"motivo":"escopo_"+scope_match(q["escopo"],pos[0]["escopo"]),"similaridade":1.})
        else:
            near=[(lexical(q["termo"],x["termo"]),x) for x in off if not x["negada"] and scope_match(q["escopo"],x["escopo"])!="divergente"]
            near.sort(key=lambda t:(-t[0],t[1]["nome"]))
            if near and near[0][0]>=.3:
                score,x=near[0]
                uncertain.append({"proposta":q["nome"],"catalogo":x["nome"],"motivo":"semelhanca_lexical_nao_comprova_equivalencia","similaridade":round(score,4)})
        uncovered.append(q["nome"])
    return matches,uncertain,blocked,forbidden,uncovered

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict):raise ValueError("entrada deve ser objeto")
        d=entrada.get("dados")
        if not isinstance(d,dict):raise ValueError("dados deve ser objeto")
        p=d.get("proposta"); cat=d.get("catalogo")
        if not isinstance(p,dict) or not isinstance(cat,list) or len(cat)>MAX_CAT:raise ValueError("proposta objeto e catalogo lista ate 1024")
        # Bound input complexity before iterating. Canonical JSON digest ties receipt to supplied data.
        blob=json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
        if len(blob)>2_000_000:raise ValueError("dados excedem 2 MB")
        pn=text(p.get("nome"),"proposta.nome")
        al=aliases(d.get("sinonimos"))
        req=capabilities(p.get("capacidades"),al,"proposta.capacidades")
        total=sum(not c["negada"] for c in req)
        if not total:raise ValueError("proposta exige pelo menos uma capacidade positiva")
        pi=parse_ports(p.get("entradas"),"proposta.entradas");po=parse_ports(p.get("saidas"),"proposta.saidas")
        all_items=[];seen=set();checked=0
        max_candidates=d.get("max_candidatos",50)
        if type(max_candidates) is not int or not 1<=max_candidates<=100:raise ValueError("max_candidatos deve ser inteiro 1..100")
        for row in cat:
            if not isinstance(row,dict):raise ValueError("item de catalogo deve ser objeto")
            cid=text(row.get("id"),"catalogo.id");name=text(row.get("nome"),"catalogo.nome")
            if cid in seen:raise ValueError("id duplicado no catalogo")
            seen.add(cid)
            off=capabilities(row.get("capacidades"),al,"catalogo.capacidades")
            ev=evidence(row)
            ci=parse_ports(row.get("entradas"),"catalogo.entradas");co=parse_ports(row.get("saidas"),"catalogo.saidas")
            checked+=1
            ma,un,bl,fo,uv=compare_caps(req,off)
            if not (ma or un or bl or fo):continue
            ports=compare_ports(pi,po,ci,co)
            score=len(ma)/total
            clear=ev["categoria"]=="nativa_declarada_com_referencia" and ports["estado"]=="compativel" and not (bl or fo)
            rec="reaproveitar" if clear and score==1 else "complementar" if clear and 0<score<1 else "auditar"
            all_items.append({"id":cid,"nome":name,"cobertura":round(score,6),"capacidade_coberta":len(ma),"capacidade_total":total,
                              "correspondencias":ma,"sinais_consultivos":un,"bloqueios_negacao":bl,"exclusoes_conflitantes":fo,
                              "lacunas_no_item":uv,"compatibilidade_tipificada":ports,"evidencia":ev,"recomendacao":rec,
                              "proveniencia":{"id_catalogo":cid,"origem":"catalogo_fornecido_pelo_chamador"}})
        priorities={"reaproveitar":0,"complementar":1,"auditar":2}
        all_items.sort(key=lambda r:(priorities[r["recomendacao"]],-r["cobertura"],r["id"]))
        recommendation=all_items[0]["recomendacao"] if all_items else "possivel_lacuna"
        warning="Triagem do catalogo fornecido; nao prova ausencia global, equivalencia semantica, nem autoriza criacao/promocao."
        counts={k:sum(x["recomendacao"]==k for x in all_items) for k in priorities}
        return {"resultado":{"schema":"motriz-convergencia-competencias/v1","proposta":pn,"itens_consultados":checked,
                 "capacidade_total":total,"resultados_encontrados":len(all_items),"contagem_recomendacoes":counts,
                 "candidatos":all_items[:max_candidates],"candidatos_truncados":max(0,len(all_items)-max_candidates),
                 "recomendacao":recommendation,"redundancia_total_candidata":counts["reaproveitar"]>0,
                 "ausencia_global_declarada":False,"criacao_automatica_autorizada":False,"promocao_automatica_autorizada":False,
                 "entrada_sha256":hashlib.sha256(blob).hexdigest(),"aviso":warning,
                 "politica_evidencia":"estado e referencia declarados pelo catalogo, nao verificados neste motor"},
                 "etapas":["validar_limites_e_catalogo","normalizar_e_preservar_negacao_escopo","confrontar_capacidades_e_portas","qualificar_evidencia_declarada","ordenar_e_recomendar_sem_criar"]}
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:return {"erro":str(exc)[:240]}
