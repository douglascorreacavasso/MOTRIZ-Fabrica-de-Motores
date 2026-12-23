"""LASTRO: Estuda como dividir ativos para balançar menos, testando só com o que se sabia na época."""
import numpy as np
from p_util import num, arr
def encolher(R):
    """Covariância de Ledoit-Wolf: puxa para uma conta simples o que o histórico curto exagera."""
    n, k = R.shape; X = R - R.mean(0); S = X.T @ X / n; mu = np.trace(S) / k; d2 = ((S - mu * np.eye(k)) ** 2).sum(); b2 = min(((X ** 2).T @ (X ** 2) / n - S ** 2).sum() / n, d2); a = b2 / d2 if d2 > 0 else 1.; return (1 - a) * S + a * mu * np.eye(k), float(a)
def arvore(S):
    s = np.sqrt(np.maximum(np.diag(S), 1e-300)); D = np.sqrt(np.maximum(.5 * (1 - S / np.outer(s, s)), 0)); G = [[i] for i in range(len(S))]
    while len(G) > 1:
        m = min((D[np.ix_(a, b)].mean(), i, j) for i, a in enumerate(G) for j, b in enumerate(G) if i < j); a, b = G[m[1]], G[m[2]]; G = [g for i, g in enumerate(G) if i not in m[1:]] + [a + b]
    return G[0]
def hrp(S):
    o = arvore(S); w = np.ones(len(S)); p = [o]; v = lambda g: (lambda i: float(i @ S[np.ix_(g, g)] @ i))((1 / np.diag(S)[g]) / (1 / np.diag(S)[g]).sum())
    while p:
        g = p.pop()
        if len(g) < 2: continue
        a, b = g[:len(g) // 2], g[len(g) // 2:]; x, y = v(a), v(b); w[a] *= y / (x + y); w[b] *= x / (x + y); p += [a, b]
    return w
def risco_igual(S, voltas=500):
    x = 1 / np.sqrt(np.diag(S)); k = len(S)
    for _ in range(voltas):
        x0 = x.copy()
        for i in range(k): c = S[i] @ x - S[i, i] * x[i]; x[i] = (-c + np.sqrt(c * c + 4 * S[i, i] / k)) / (2 * S[i, i])
        if np.abs(x - x0).max() < 1e-10 * x.max(): break
    return x / x.sum()
def min_var(S, teto=1.):
    k = len(S); w = np.full(k, 1 / k); teto = max(teto, 1 / k); L = np.linalg.eigvalsh(S)[-1]; z = w.copy(); t = 1.
    def proj(v):
        a, b = v.min() - teto, v.max()
        for _ in range(60): m = (a + b) / 2; a, b = (m, b) if np.clip(v - m, 0, teto).sum() > 1 else (a, m)
        return np.clip(v - (a + b) / 2, 0, teto)
    for _ in range(3000):
        n = proj(z - S @ z / L); t2 = (1 + np.sqrt(1 + 4 * t * t)) / 2; z = n + (t - 1) / t2 * (n - w)
        if np.abs(n - w).max() < 1e-11: break
        w, t = n, t2
    return n
MET = {"igual": lambda S, t: np.full(len(S), 1 / len(S)), "arvore": lambda S, t: hrp(S), "risco_igual": lambda S, t: risco_igual(S), "menor_variacao": min_var}
def andar(R, met, jan, passo, custo, teto):
    """Só usa o passado: decide, espera o período seguinte e só então mede."""
    w = None; out = []; giro = 0.
    for t in range(jan, len(R), passo):
        n = MET[met](encolher(R[t - jan:t])[0], teto); g = float(np.abs(n - (w if w is not None else 0)).sum()); giro += g; w = n.copy()
        for i, r in enumerate(R[t:t + passo]): out.append(float(w @ r) - (g * custo if i == 0 else 0)); w = w * (1 + r); w /= w.sum()
    return np.array(out), giro
def medir(x, ano):
    c = np.cumprod(1 + x); topo = np.maximum.accumulate(np.r_[1, c])[1:]; s = np.sort(x); q = max(1, int(.05 * len(x))); return {"variacao_ano_pct": round(100 * float(x.std() * np.sqrt(ano)), 3), "maior_queda_pct": round(100 * float((1 - c / topo).max()), 3), "media_dos_5pct_piores_pct": round(100 * float(s[:q].mean()), 4), "retorno_ano_pct": round(100 * float(c[-1] ** (ano / len(x)) - 1), 3)}
def calcular(e, p):
    if e.get("precos") is not None:
        P = arr(e["precos"], "precos")
        if (P <= 0).any(): raise ValueError("preço precisa ser maior que zero")
        R = P[1:] / P[:-1] - 1
    else: R = arr(e.get("retornos"), "retornos")
    n, k = R.shape; nm = e.get("nomes") or [str(i + 1) for i in range(k)]; ano = num(p, "periodos_por_ano", 1, 400, 252)
    if len(nm) != k or k < 2 or k > 80: raise ValueError("preciso de 2 a 80 ativos, com um nome para cada")
    if n < 30 or (R <= -1).any(): raise ValueError("preciso de 30 ou mais períodos, e nenhuma queda de 100%")
    if (R.std(0) < 1e-12).any(): raise ValueError("há um ativo que nunca muda de preço")
    jan = num(p, "janela", 20, 5000, min(max(20, n // 3), 252), True); ps = num(p, "refazer_a_cada", 1, 1000, 21, True); cu = num(p, "custo_pct", 0, 10, .1) / 100; teto = num(p, "maximo_por_ativo", .01, 1, 1.); S, a = encolher(R[-max(jan, 20):])
    if n <= jan + 5: raise ValueError("a janela come todo o histórico; diminua 'janela'")
    out = {}
    for m in MET: w = MET[m](S, teto); x, g = andar(R, m, jan, ps, cu, teto); s = w * (S @ w); out[m] = dict(pesos={c: round(float(v), 4) for c, v in zip(nm, w)}, risco_de_cada={c: round(float(v / s.sum()), 4) for c, v in zip(nm, s)}, teste=medir(x, ano), troca_total=round(g, 3))
    b = min(out, key=lambda m: out[m]["teste"]["variacao_ano_pct"]); return {"divisoes": out, "mais_estavel_no_teste": b, "encolhimento": round(a, 4), "periodos_testados": n - jan, "aviso": "Estudo do passado, não é recomendação de investimento."}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
