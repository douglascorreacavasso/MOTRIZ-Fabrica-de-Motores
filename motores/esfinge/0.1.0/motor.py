"""ESFINGE: Frankenstein montado de fabricade-formula-engine.
Ajusta várias fórmulas concorrentes aos dados e escolhe o próximo ponto a testar: aquele onde elas mais discordam."""
import numpy as np, p_formula
FAMILIAS = {"reta": ["1", "x"], "parabola": ["1", "x", "x**2"], "cubica": ["1", "x", "x**2", "x**3"], "seno": ["1", "sin(x)"], "raiz": ["1", "sqrt(x)"], "exponencial": ["1", "exp(x)"], "inverso": ["1", "1/(x+1)"]}
def calcular(e, p):
    for k in ("x", "y", "candidatos"):
        if not isinstance(e.get(k), list) or not e[k]: raise ValueError(f"'{k}' precisa ser uma lista de números")
    if len(e["x"]) != len(e["y"]): raise ValueError("x e y precisam ter o mesmo tamanho")
    X = np.array(e["x"], float)[:, None]; y = np.array(e["y"], float); C = np.array(e["candidatos"], float)[:, None]; vivas = []
    for nome, termos in FAMILIAS.items():
        f = p_formula._fit(termos, ["x"], X, y)
        if not f: continue
        m = p_formula.metrics(p_formula.evaluate(f, ["x"], X), y)
        if m["mae"] is not None: vivas.append((m["mae"], len(termos), nome, f))
    if not vivas: raise ValueError("nenhuma fórmula coube: faltam pontos")
    escala = max(float(np.std(y)), 1e-9); vivas.sort(key=lambda t: (round(t[0] / escala, 6), t[1])); corte = max(vivas[0][0] * 4, escala * 0.25)
    rivais = [v for v in vivas if v[0] <= corte]; certas = vivas[0][0] / escala < 1e-6
    P = np.array([p_formula.evaluate(v[3], ["x"], C) for v in rivais]); ok = np.isfinite(P).all(0)
    d = np.where(ok, P.max(0) - P.min(0), -1.0) if len(rivais) > 1 else np.zeros(len(C))
    return {"melhor": vivas[0][2], "formula": vivas[0][3], "rivais": [v[2] for v in rivais], "encaixe_exato": bool(certas),
            "proximo_teste": float(C[int(np.argmax(d)), 0]) if len(rivais) > 1 else None, "discordancia": round(float(d.max()), 6)}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
