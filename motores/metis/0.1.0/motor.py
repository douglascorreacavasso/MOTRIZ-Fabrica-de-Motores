"""MÉTIS: Frankenstein montado de mnemosmotor-de-ap-core, fabricade-receita-receitas-v31, fabricade-receita-receitas-v32.
Faz o plano, executa em simulação, percebe a falha no meio, bloqueia o que quebrou e replaneja de onde parou."""
import p_plano, p_v31
def calcular(e, p):
    for k in ("fatos", "atual", "objetivo", "acoes"):
        if not isinstance(e.get(k), list): raise ValueError(f"'{k}' precisa ser uma lista")
    F, est, quebradas, feito, diario = e["fatos"], set(e["atual"]), set(e.get("falhas") or []), [], []; bloq = []; por = {a["nome"]: a for a in e["acoes"]}; primeiro = None
    for _ in range(len(por) + 1):
        r = p_plano.replanejar({"fatos": F, "atual": {f: f in est for f in F}, "objetivo": {f: True for f in e["objetivo"]}, "acoes": e["acoes"], "bloqueadas": bloq})
        if r["estado"] != "plano_encontrado": return {"cumpriu": False, "motivo": r["estado"], "feito": feito, "diario": diario, "replanejou": len(bloq)}
        primeiro = primeiro or r["passos"]; caiu = None
        for s in r["passos"]:
            if s in quebradas: caiu = s; diario.append(f"{s}: falhou"); bloq.append(s); break
            est = (est - set(por[s].get("remove", []))) | set(por[s].get("acrescenta", [])); feito.append(s); diario.append(f"{s}: ok")
        if not caiu: break
    d = p_v31.conformidade({"variantes": [primeiro], "observado": feito})["distancia"] if primeiro else 0
    return {"cumpriu": set(e["objetivo"]) <= est, "feito": feito, "replanejou": len(bloq), "desvio_do_plano": d, "diario": diario}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
