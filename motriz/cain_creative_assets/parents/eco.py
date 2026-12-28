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

def etapa_acaso(e, p):
    import random
    v = e.get("valores") or []
    if len(v) < 4: e["resultado"]["p_valor"] = 1.0; return e
    def autocorr(s):
        m = sum(s)/len(s); d = sum((x-m)**2 for x in s) or 1
        return sum((s[i]-m)*(s[i+1]-m) for i in range(len(s)-1))/d
    real = autocorr(v); r = random.Random(7); maior = 0; s = v[:]
    for _ in range(int(p["permutacoes"])):
        r.shuffle(s); maior += autocorr(s) >= real
    e["resultado"]["autocorrelacao"] = round(real, 6); e["resultado"]["p_valor"] = round((maior+1)/(int(p["permutacoes"])+1), 6)
    e["resultado"]["padrao_real"] = e["resultado"]["p_valor"] < 0.05
    return e

def etapa_filtrar(e, p):
    v = e.get("valores") or []
    if len(v) > 2:
        m = sum(v)/len(v); dp = (sum((x-m)**2 for x in v)/len(v))**.5 or 1
        e["valores"] = [x for x in v if abs(x-m) <= p["desvios_corte"]*dp] or v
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

ETAPAS = [etapa_entrada, etapa_acaso, etapa_filtrar, etapa_suavizar, etapa_estatistica]
PADRAO = {"permutacoes": 200, "desvios_corte": 3.0, "janela": 3}
def executar(entrada, parametros=None):
    p = dict(PADRAO); p.update(parametros or {})
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    e = dict(entrada); e["resultado"] = {}
    try:
        for f in ETAPAS: e = f(e, p)
    except (ValueError, TypeError) as x:
        return {"erro": str(x)}
    return {"resultado": e["resultado"], "etapas": [f.__name__.replace("etapa_", "") for f in ETAPAS]}
