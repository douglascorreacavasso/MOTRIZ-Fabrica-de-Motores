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

def etapa_paleta(e, p):
    import colorsys
    v = e.get("valores") or [210.0]
    h = v[0] % 360
    def cor(hh, l):
        r, g, b = colorsys.hls_to_rgb((hh % 360)/360, l, p["saturacao"]); return "#%02x%02x%02x" % (round(r*255), round(g*255), round(b*255))
    e["resultado"]["paleta"] = [cor(h, .16), cor(h, .4), cor(h, .62), cor(h+30, .55), cor(h+180, .6)]
    return e

ETAPAS = [etapa_entrada, etapa_paleta]
PADRAO = {"saturacao": 0.7}
def executar(entrada, parametros=None):
    p = dict(PADRAO); p.update(parametros or {})
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    e = dict(entrada); e["resultado"] = {}
    try:
        for f in ETAPAS: e = f(e, p)
    except (ValueError, TypeError) as x:
        return {"erro": str(x)}
    return {"resultado": e["resultado"], "etapas": [f.__name__.replace("etapa_", "") for f in ETAPAS]}
