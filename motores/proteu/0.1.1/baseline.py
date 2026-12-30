"""PROTEU: Frankenstein montado de mnemosmotor-de-ap-core, fabricade-receita-receitas-v31, fabricade-receita-receitas-v32.
Aprende uma habilidade por demonstração num programa e reescreve pro outro, trocando peças e nome das ações. Se faltar tradução, recusa."""
import p_par
def calcular(e, p):
    d = e.get("demonstracoes")
    if not isinstance(d, list) or len(d) < 3: raise ValueError("precisa de 3 demonstrações ou mais (a última fica pra conferir)")
    if not isinstance(e.get("traducao"), dict) or not isinstance(e.get("novo"), dict): raise ValueError("'traducao' e 'novo' precisam ser objetos")
    L = [{"id": f"d{i}", "vinculos": x["vinculos"], "passos": [{"acao": s[0], "args": s[1:]} for s in x["passos"]]} for i, x in enumerate(d)]
    r = p_par.parametricas({"papeis": e["papeis"], "treino": L[:-1], "validacao": L[-1:]}); m = r["modelo"]
    if m is None or r["contraexemplos"]: return {"transferiu": False, "motivo": "as demonstrações não formam uma receita só", "passos": []}
    falta = sorted({s["acao"] for s in m} - set(e["traducao"])) + sorted(set(e["papeis"]) - set(e["novo"]))
    if falta: return {"transferiu": False, "motivo": "falta traduzir: " + ", ".join(falta), "passos": []}
    return {"transferiu": True, "motivo": "candidata: precisa do teste próprio do programa de destino", "passos": [[e["traducao"][s["acao"]]] + [e["novo"][a["papel"]] if "papel" in a else a["literal"] for a in s["args"]] for s in m]}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
