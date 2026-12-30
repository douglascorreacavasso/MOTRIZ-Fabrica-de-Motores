def etapa_filtrar(e, p):
    v = e.get("valores") or []
    if len(v) > 2:
        m = sum(v)/len(v); dp = (sum((x-m)**2 for x in v)/len(v))**.5 or 1
        e["valores"] = [x for x in v if abs(x-m) <= p["desvios_corte"]*dp] or v
    return e

def etapa_normalizar(e, p):
    v = e.get("valores") or []
    if v:
        a, b = min(v), max(v); e["valores"] = [(x-a)/(b-a) if b > a else 0.0 for x in v]
    return e

def etapa_suavizar(e, p):
    v = e.get("valores") or []; j = max(1, int(p["janela"]))
    e["valores"] = [sum(v[max(0,i-j+1):i+1])/len(v[max(0,i-j+1):i+1]) for i in range(len(v))]
    return e

def etapa_estatistica(e, p):
    v = e.get("valores") or []
    if v:
        m = sum(v)/len(v)
        e["resultado"].update(media=round(m, 6), minimo=min(v), maximo=max(v), desvio=round((sum((x-m)**2 for x in v)/len(v))**.5, 6), n=len(v))
    return e

def etapa_classificar(e, p):
    v = e.get("valores") or []
    base = e["resultado"].get("media", sum(v)/len(v) if v else 0)
    e["resultado"]["classe"] = "alto" if base >= p["limiar"] else "baixo"
    e["resultado"]["classes"] = ["alto" if x >= p["limiar"] else "baixo" for x in v]
    return e

ETAPAS=[etapa_filtrar,etapa_normalizar,etapa_suavizar,etapa_estatistica,etapa_classificar]
PADRAO={'desvios_corte': 1.5, 'janela': 4, 'limiar': 0.65}

def executar(entrada,parametros=None):
    import math
    v=entrada.get("valores") if isinstance(entrada,dict) else None
    if not isinstance(v,list) or not 1<=len(v)<=10000 or not all(type(x) in (int,float) and math.isfinite(x) and abs(x)<=1e12 for x in v):
        return {"erro":"serie invalida"}
    if parametros:
        return {"erro":"parametros fixados na receita"}
    e={"valores":[float(x) for x in v],"resultado":{}}
    for f in ETAPAS: e=f(e,dict(PADRAO))
    return {"resultado":e["resultado"]}
