"""DIAFRAGMA: deterministic audit/split of declared IDs, groups and exact digests.
No files, network, processes, model training or label lookup. Time integers are
in a single user-declared unit. Conservative connected-component quarantine.
"""
import hashlib
import json
import re

PARTS = ("treino", "validacao", "teste")
ID_RE = re.compile(r"[A-Za-z0-9_.:-]{1,80}\Z")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
MAX_ROWS = 10000
MAX_TS = 10**12

def _integer(v, lo, hi, field):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError("inteiro invalido: " + field)
    return v

def _token(v, field, regex=ID_RE):
    if type(v) is not str or regex.fullmatch(v) is None:
        raise ValueError("identificador invalido: " + field)
    return v

def _validated(entrada, parametros):
    if type(entrada) is not dict or set(entrada) != {"modo","registros","cortes"}:
        raise ValueError("entrada deve conter modo, registros, cortes")
    if type(parametros) is not dict or set(parametros) - {"embargo","minimo"}:
        raise ValueError("parametros invalidos")
    embargo = _integer(parametros.get("embargo", 0), 0, 10**9, "embargo")
    minimo = _integer(parametros.get("minimo", 1), 1, 1000, "minimo")
    mode = entrada["modo"]
    if mode not in ("gerar","auditar"):
        raise ValueError("modo invalido")
    cuts = entrada["cortes"]
    if type(cuts) is not list or len(cuts) != 2:
        raise ValueError("dois cortes temporais obrigatorios")
    a, b = (_integer(t, -MAX_TS, MAX_TS, "corte") for t in cuts)
    if b-a <= 2*embargo:
        raise ValueError("cortes nao deixam faixa intermediaria")
    src = entrada["registros"]
    if type(src) is not list or not 3 <= len(src) <= MAX_ROWS:
        raise ValueError("quantidade invalida: 3..10000")
    needed = {"id","grupo","tempo","fingerprint"} | ({"particao"} if mode=="auditar" else set())
    seen = set()
    rows = []
    for r in src:
        if type(r) is not dict or set(r) != needed:
            raise ValueError("campos inesperados ou ausentes no registro")
        j = _token(r["id"],"id")
        if j in seen:
            raise ValueError("id duplicado")
        seen.add(j)
        x = {"id":j, "grupo":_token(r["grupo"],"grupo"), "tempo":_integer(r["tempo"],-MAX_TS,MAX_TS,"tempo"), "fingerprint":_token(r["fingerprint"],"fingerprint",SHA_RE)}
        if mode=="auditar":
            if r["particao"] not in PARTS+("descartado",):
                raise ValueError("particao invalida")
            x["particao"] = r["particao"]
        rows.append(x)
    rows.sort(key=lambda r:r["id"])
    return mode,rows,(a,b),embargo,minimo

def _zone(t,cuts,e):
    a,b=cuts
    if abs(t-a)<=e or abs(t-b)<=e:
        return None
    return "treino" if t<a else "validacao" if t<b else "teste"

def _components(rows):
    """Union-find on all declared group/fingerprint equalities, transitive."""
    parent=list(range(len(rows))); size=[1]*len(rows)
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]
            x=parent[x]
        return x
    def union(a,b):
        a,b=find(a),find(b)
        if a==b:return
        if size[a]<size[b]:a,b=b,a
        parent[b]=a;size[a]+=size[b]
    last={}
    for i,r in enumerate(rows):
        for k in ("grupo","fingerprint"):
            key=(k,r[k])
            j=last.get(key)
            if j is not None:union(i,j)
            else:last[key]=i
    out={}
    for i in range(len(rows)):
        out.setdefault(find(i),[]).append(i)
    return list(out.values())

def _audit(rows,assigned,cuts,e,minimo):
    counts={k:0 for k in PARTS+("descartado",)}
    group_split={}; digest_split={}; temporal=0; embargo_rows=0
    for r,s in zip(rows,assigned):
        counts[s]+=1
        if s=="descartado":continue
        z=_zone(r["tempo"],cuts,e)
        if z is None:embargo_rows+=1
        elif z!=s:temporal+=1
        group_split.setdefault(r["grupo"],set()).add(s)
        digest_split.setdefault(r["fingerprint"],set()).add(s)
    overlaps=sum(len(x)>1 for x in group_split.values())
    digest_overlaps=sum(len(x)>1 for x in digest_split.values())
    # Even when the connector row was discarded, a conservative split refuses
    # use of any member of a connected component in different partitions.
    component_overlaps=sum(len({assigned[i] for i in comp if assigned[i]!="descartado"})>1 for comp in _components(rows))
    bound_ok=all(counts[x]>=minimo for x in PARTS)
    return {"contagens":counts, "grupos_cruzados":overlaps, "hashes_cruzados":digest_overlaps, "componentes_cruzados":component_overlaps, "fora_do_tempo":temporal, "em_embargo":embargo_rows, "minimo_satisfeito":bound_ok,
            "aprovado":bound_ok and not any((overlaps,digest_overlaps,component_overlaps,temporal,embargo_rows))}

def _run(entrada,parametros):
    mode,rows,cuts,e,minimo=_validated(entrada,parametros)
    if mode=="gerar":
        assignments=["descartado"]*len(rows)
        reasons=[""]*len(rows)
        for comp in _components(rows):
            zones={_zone(rows[i]["tempo"],cuts,e) for i in comp}
            if None in zones:
                why="componente_toca_embargo"
            elif len(zones)>1:
                why="componente_cruza_corte"
            else:
                zone=next(iter(zones))
                for i in comp: assignments[i]=zone;reasons[i]="retido"
                continue
            for i in comp:reasons[i]=why
    else:
        assignments=[r["particao"] for r in rows]
        reasons=["declarado"]*len(rows)
    a=_audit(rows,assignments,cuts,e,minimo)
    fingerprint=hashlib.sha256(json.dumps({"modo":mode,"cortes":cuts,"embargo":e,"minimo":minimo,"registros":rows},sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
    result={"auditoria":a,"particoes":[{"id":r["id"],"particao":s,"motivo":w} for r,s,w in zip(rows,assignments,reasons)],"hash_manifesto":fingerprint,"modo":mode,"cortes":list(cuts),"embargo":e}
    if not a["aprovado"]:
        # Invalid scientific split is not malformed JSON. Return explicit
        # negative verdict and witnesses, not invented sample/reallocation.
        result["aviso"]="divisao_reprovada; nao_treinar"
    return {"resultado":result}

def executar(entrada,parametros):
    try:
        return _run(entrada,parametros)
    except (TypeError,ValueError,KeyError,OverflowError):
        return {"erro":"entrada_ou_parametro_invalido"}
