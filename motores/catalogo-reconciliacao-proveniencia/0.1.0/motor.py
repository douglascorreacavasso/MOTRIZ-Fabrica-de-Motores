"""Deterministic ledger reconciliation. No I/O, no trust or activation decision."""
import re
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    roles=("catalogo","pacotes","publicado"); by={}; same={}
    for role in roles:
        rows=d.get(role)
        if not isinstance(rows,list) or len(rows)>2000:return {"erro":"inventario invalido"}
        seen=set()
        for r in rows:
            if not isinstance(r,dict):return {"erro":"registro invalido"}
            s,v,h=(r.get(k) for k in ("slug","versao","sha256"))
            if not isinstance(s,str) or not re.fullmatch(r"[a-z0-9_-]{1,80}",s) or not isinstance(v,str) or not re.fullmatch(r"\d{1,5}\.\d{1,5}\.\d{1,5}",v) or not isinstance(h,str) or not re.fullmatch(r"[0-9a-f]{64}",h):return {"erro":"identidade/hash invalidos"}
            k=(s,v)
            if k in seen:return {"erro":"registro duplicado no inventario"}
            seen.add(k);by.setdefault(k,{})[role]=h;same.setdefault(h,set()).add(k)
    report=[];total={}
    for k,x in sorted(by.items()):
        if len(set(x.values()))>1:status="conflito"
        elif len(x)==3:status="sincronizado"
        elif "catalogo" not in x:status="registro_ausente"
        elif "pacotes" not in x:status="pacote_ausente"
        else:status="publicacao_ausente"
        total[status]=total.get(status,0)+1
        report.append({"slug":k[0],"versao":k[1],"estado":status,"fontes":sorted(x)})
    aliases=[{"sha256":h,"identidades":[list(k) for k in sorted(keys)]} for h,keys in sorted(same.items()) if len(keys)>1]
    return {"resultado":{"registros":report,"contagens":total,"aliases_possiveis":aliases,"autoativacao":False}}