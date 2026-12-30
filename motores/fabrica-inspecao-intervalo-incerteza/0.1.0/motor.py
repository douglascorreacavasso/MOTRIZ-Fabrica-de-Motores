import math
def num(x):return type(x) in (int,float) and math.isfinite(x) and abs(x)<=1e9
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict) or not isinstance(d.get("caracteristicas"),list) or not 1<=len(d["caracteristicas"])<=128:return {"erro":"dados"}
    ids=set();res=[]
    for c in d["caracteristicas"]:
        if not isinstance(c,dict) or not isinstance(c.get("id"),str) or not c["id"] or c["id"] in ids:return {"erro":"identidade"}
        ids.add(c["id"]);lo,hi,m,u=[c.get(k) for k in ("minimo","maximo","medido","incerteza")]
        if not num(lo) or not num(hi) or lo>hi:return {"erro":"tolerancia"}
        if m is None:
            if u is not None:return {"erro":"incerteza sem medida"}
            item={"id":c["id"],"estado":"inconclusivo","intervalo":None}
        else:
            if not num(m) or not num(u) or u<0:return {"erro":"medida/incerteza"}
            a,b=m-u,m+u
            state="dentro" if a>=lo and b<=hi else ("fora" if b<lo or a>hi else "inconclusivo")
            item={"id":c["id"],"estado":state,"intervalo":[round(a,9),round(b,9)]}
        res.append(item)
    states=[x["estado"] for x in res]
    overall="fora" if "fora" in states else ("inconclusivo" if "inconclusivo" in states else "dentro")
    return {"resultado":{"estado":overall,"caracteristicas":res,"escopo":"comparacao_declarada_nao_liberacao_fisica"}}