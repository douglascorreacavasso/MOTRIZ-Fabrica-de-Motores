"""JANUS: Frankenstein montado de escribariscos-estaveis, marketronutil.
Compara a lista de peças do original com a da cópia e diz o que faltou, sobrou, saiu do lugar, mudou de texto ou de cor."""
import p_caixa, p_txt
def calcular(e, p):
    a, b = e.get("original"), e.get("copia")
    if not isinstance(a, list) or not isinstance(b, list) or not a: raise ValueError("'original' e 'copia' precisam ser listas de peças")
    pares = sorted(((p_caixa.iou(x["caixa"], y["caixa"]), i, j) for i, x in enumerate(a) for j, y in enumerate(b)), key=lambda t: (-t[0], t[1], t[2])); ua, ub, dif = {}, set(), []
    for v, i, j in pares:
        if v < float(p.get("sobreposicao", 0.3)): break
        if i in ua or j in ub: continue
        ua[i] = j; ub.add(j)
    for i, x in enumerate(a):
        if i not in ua: dif.append({"peca": x["id"], "erro": "faltou"}); continue
        y = b[ua[i]]; desv = max(abs(m - n) for m, n in zip(x["caixa"], y["caixa"]))
        if desv > float(p.get("tolerancia_px", 2)): dif.append({"peca": x["id"], "erro": "fora do lugar", "px": desv})
        if p_txt.normalizar(x.get("texto", "")) != p_txt.normalizar(y.get("texto", "")): dif.append({"peca": x["id"], "erro": "texto", "semelhanca": round(p_txt.similaridade(x.get("texto", ""), y.get("texto", "")), 3)})
        if str(x.get("cor", "")).lower() != str(y.get("cor", "")).lower(): dif.append({"peca": x["id"], "erro": "cor"})
    dif += [{"peca": y["id"], "erro": "sobrou"} for j, y in enumerate(b) if j not in ub]
    return {"diferencas": dif, "total": len(dif), "igual": not dif}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
