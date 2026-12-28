"""Motor gerado pelo MOTRIZ (modo automático). Edite à vontade: a fábrica prova cada versão antes de ativar."""

def etapa_entrada(e, p):
    v = e.get("valores"); t = e.get("texto")
    if v is None and t is None: raise ValueError("informe 'valores' (lista de números) ou 'texto'")
    if v is not None:
        if not isinstance(v, list) or not v or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
            raise ValueError("'valores' precisa ser uma lista de números")
        e["valores"] = [float(x) for x in v]
    if t is not None and not isinstance(t, str): raise ValueError("'texto' precisa ser texto")
    return e

def etapa_normalizar(e, p):
    v = e.get("valores") or []
    if v:
        a, b = min(v), max(v); e["valores"] = [(x-a)/(b-a) if b > a else 0.0 for x in v]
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

ETAPAS = [etapa_entrada, etapa_normalizar, etapa_estatistica, etapa_classificar]
PADRAO = {"limiar": 0.5}
def executar(entrada, parametros=None):
    p = dict(PADRAO); p.update(parametros or {})
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    e = dict(entrada); e["resultado"] = {}
    try:
        for f in ETAPAS: e = f(e, p)
    except (ValueError, TypeError) as x:
        return {"erro": str(x)}
    return {"resultado": e["resultado"], "etapas": [f.__name__.replace("etapa_", "") for f in ETAPAS]}
