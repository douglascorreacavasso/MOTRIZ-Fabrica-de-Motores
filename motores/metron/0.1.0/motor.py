"""MÉTRON: Frankenstein montado de marketronutil, fabricametacognic-fabrica.
Transforma número, texto ou grafo na mesma ficha de medidas, pra o MRC e o MRCF lerem tudo igual. Foto, som e 3D ainda não."""
import math, p_num, p_grafo
def calcular(e, p):
    t, d = e.get("tipo"), e.get("dado")
    if t == "numeros":
        if not isinstance(d, list) or len(d) < 2 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in d): raise ValueError("'dado' precisa ser lista de números")
        m = {"n": len(d), "media": p_num.media(d), "mediana": p_num.mediana(d), "desvio": p_num.desvio_padrao(d), "inclinacao": p_num.inclinacao(d), "minimo": min(d), "maximo": max(d)}
    elif t == "texto":
        if not isinstance(d, str) or not d.strip(): raise ValueError("'dado' precisa ser texto")
        k = p_num.tokens(d); f = {x: k.count(x) for x in k}; m = {"n": len(k), "vocabulario": len(f), "riqueza": len(f) / max(1, len(k)), "tamanho_medio": p_num.media([len(x) for x in k]), "entropia": -sum(v / len(k) * math.log2(v / len(k)) for v in f.values()) if k else 0.0}
    elif t == "grafo":
        if not isinstance(d, dict): raise ValueError("'dado' precisa ser um grafo")
        m = {k: v for k, v in p_grafo.graph_profile(d).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    else: raise ValueError("'tipo' precisa ser numeros, texto ou grafo")
    return {"tipo": t, "medidas": {k: round(float(v), 6) for k, v in sorted(m.items())}}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
