"""APRENDIZ: Frankenstein montado de mnemosmotor-de-ap-core, fabricade-receita-receitas-v31, fabricade-receita-receitas-v32.
Vê exemplos de antes e depois, descobre o que cada ação exige e muda, e monta sozinho o passo a passo pra um objetivo novo."""
import p_ver, p_plano
def calcular(e, p):
    for k in ("fatos", "exemplos", "conferencia", "atual", "objetivo"):
        if not isinstance(e.get(k), list): raise ValueError(f"'{k}' precisa ser uma lista")
    F = e["fatos"]; tudo = lambda l: {f: f in l for f in F}
    def linha(pre, i, r): return {"id": f"{pre}{i}", "acao": r["acao"], "antes": tudo(r["antes"]), "sucesso": r.get("deu_certo", True), "depois": tudo(r.get("depois", []))}
    m = p_ver.aprender_acoes({"fatos": F, "treino": [linha("t", i, r) for i, r in enumerate(e["exemplos"])], "validacao": [linha("v", i, r) for i, r in enumerate(e["conferencia"])]})
    ac = [{"nome": n, "requer": x["requer"], "impede": [f for f in x["impede"] if f in x["acrescenta"]], "acrescenta": x["acrescenta"], "remove": x["remove"]} for n, x in m["modelos"].items() if x["consistente"]]
    r = p_plano.replanejar({"fatos": F, "atual": tudo(e["atual"]), "objetivo": {f: True for f in e["objetivo"]}, "acoes": ac})
    return {"aprendeu": sorted(a["nome"] for a in ac), "contraexemplos": m["contraexemplos"], "estado": r["estado"], "passos": r.get("passos", [])}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
