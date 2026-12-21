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

def etapa_tokenizar(e, p):
    import re
    e["tokens"] = re.findall(r"[a-zà-ú0-9]+", (e.get("texto") or "").lower())
    e["resultado"]["palavras"] = len(e["tokens"])
    return e

def etapa_contar(e, p):
    itens = e.get("tokens") or e.get("valores") or []
    f = {}
    for x in itens: f[str(x)] = f.get(str(x), 0) + 1
    e["resultado"]["frequencias"] = dict(sorted(f.items(), key=lambda kv: -kv[1])[:20])
    return e

POS = set("bom boa otimo otima feliz alegre amor gostei excelente lindo forte ganho sucesso".split())
NEG = set("ruim pessimo triste raiva odio medo fraco perda erro problema dor".split())
def etapa_sentimento(e, p):
    t = e.get("tokens") or (e.get("texto") or "").lower().split()
    s = sum(w in POS for w in t) - p["peso_negativo"]*sum(w in NEG for w in t)
    e["resultado"]["sentimento"] = round(s/(len(t) or 1), 6)
    e["resultado"]["humor"] = "positivo" if s > 0 else ("negativo" if s < 0 else "neutro")
    return e

ETAPAS = [etapa_entrada, etapa_tokenizar, etapa_contar, etapa_sentimento]
PADRAO = {"peso_negativo": 1.0}
def executar(entrada, parametros=None):
    p = dict(PADRAO); p.update(parametros or {})
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    e = dict(entrada); e["resultado"] = {}
    try:
        for f in ETAPAS: e = f(e, p)
    except (ValueError, TypeError) as x:
        return {"erro": str(x)}
    return {"resultado": e["resultado"], "etapas": [f.__name__.replace("etapa_", "") for f in ETAPAS]}
