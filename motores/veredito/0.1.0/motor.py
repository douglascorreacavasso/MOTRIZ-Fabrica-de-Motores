"""VEREDITO: Frankenstein montado de laboratorioesoter-estatistica, marketronutil.
Recebe vários testes de uma vez e diz quais passam do acaso, já descontando quantos testes foram olhados. Diz também quantas tentativas faltam pra poder concluir."""
import p_estat, p_ab
def calcular(e, p):
    ts = e.get("testes")
    if not isinstance(ts, list) or not ts: raise ValueError("'testes' precisa ser uma lista com pelo menos um teste")
    nivel = float(p.get("nivel", 0.05)); out = []
    for t in ts:
        if "a" in t and "b" in t:
            (na, ka), (nb, kb) = t["a"], t["b"]; r = p_ab.teste_ab(na, ka, nb, kb)
            out.append({"nome": t["nome"], "tipo": "A contra B", "p": r["p"], "ganho": r["diferenca"]})
        else:
            n, k, acaso = int(t["n"]), int(t["acertos"]), float(t["acaso"])
            if not 0 <= k <= n or n < 1: raise ValueError("acertos fora de 0..n")
            taxa = k / n
            out.append({"nome": t["nome"], "tipo": "contra o acaso", "p": p_estat.p_ao_menos_binomial(k, n, acaso), "ganho": taxa - acaso,
                        "tentativas_necessarias": p_estat.tentativas_para_ver_taxa(acaso, taxa) if acaso < taxa < 1 else None})
    for r, q in zip(out, p_estat.p_ajustado_bh([r["p"] for r in out])):
        r["p_ajustado"] = round(q, 6); r["p"] = round(r["p"], 6); r["ganho"] = round(r["ganho"], 6)
        r["veredito"] = "passa do acaso" if q <= nivel and r["ganho"] > 0 else ("pior" if q <= nivel and r["ganho"] < 0 else "não dá pra concluir")
    return {"resultado": out, "aprovados": [r["nome"] for r in out if r["veredito"] == "passa do acaso"], "olhados": len(out)}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
