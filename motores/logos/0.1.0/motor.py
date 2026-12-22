"""LOGOS: Frankenstein montado de ccscria-chat-stud-analisador, marketronutil.
Confere se um texto reescrito manteve os fatos do original: preço, contato e horário. Mede também quanto do vocabulário mudou."""
import re, p_ccs, p_txt
def fatos(t):
    precos = sorted({p_ccs.para_numero(x) for x in p_ccs.RE_PRECO.findall(t)} - {None})
    return {"precos": precos, "emails": sorted(set(x.lower().rstrip(".") for x in p_ccs.RE_EMAIL.findall(t))),
            "telefones": sorted({re.sub(r"\D", "", x) for x in p_ccs.RE_TEL.findall(t)}), "horas": sorted({f"{int(a):02d}:{b or '00'}" for a, b in p_ccs.RE_HORA.findall(t)})}
def calcular(e, p):
    a, b = e.get("original"), e.get("reescrito")
    if not isinstance(a, str) or not isinstance(b, str) or not a.strip() or not b.strip(): raise ValueError("'original' e 'reescrito' precisam ser textos")
    fa, fb = fatos(a), fatos(b); sumiu = {k: [x for x in fa[k] if x not in fb[k]] for k in fa}; inventou = {k: [x for x in fb[k] if x not in fa[k]] for k in fa}
    ok = not any(sumiu.values()) and not any(inventou.values()); s = p_txt.similaridade(a, b)
    return {"fiel": ok, "sumiu": {k: v for k, v in sumiu.items() if v}, "inventou": {k: v for k, v in inventou.items() if v}, "semelhanca": round(s, 4),
            "quase_igual": s > 0.8, "produtos": [{"nome": x["nome"], "preco": x["preco"]} for x in p_ccs.analisar(a)["produtos"]]}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
