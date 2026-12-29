"""ARIADNE: Frankenstein montado de mnemosmotor-de-ap-core, fabricade-receita-receitas-v31, fabricade-receita-receitas-v32, pesquisadorde-mar-receitas.
Pega uma peça pronta e volta até todas as fontes, apontando qual está sem licença ou com endereço ruim."""
import p_grafo, p_url
def calcular(e, p):
    peca, itens, lig = e.get("peca"), e.get("itens"), e.get("feito_de")
    if not isinstance(peca, str) or not isinstance(itens, list) or not isinstance(lig, list): raise ValueError("informe 'peca', 'itens' e 'feito_de'")
    por = {i["id"]: i for i in itens}
    if peca not in por: raise ValueError("a peça não está em 'itens'")
    g = p_grafo.grafo_receita({"nos": list(por), "arestas": lig}); pais = {}
    for a, b in lig: pais.setdefault(b, []).append(a)
    fila, vistos = [peca], []
    while fila:
        k = fila.pop()
        if k in vistos: continue
        vistos.append(k); fila += pais.get(k, [])
    fontes, problemas = {}, []
    for k in sorted(k for k in vistos if not pais.get(k)):
        i = por[k]; u = None
        if not i.get("licenca"): problemas.append(f"{k}: sem licença")
        try: u = p_url.canonical_url(i.get("url"))
        except ValueError as x: problemas.append(f"{k}: {x}")
        if u: fontes.setdefault(u, []).append(k)
    return {"fontes": fontes, "problemas": problemas, "pode_publicar": not problemas, "ordem": [k for k in g["ordem"] if k in vistos]}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
