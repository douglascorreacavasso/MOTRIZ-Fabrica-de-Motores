"""CARDUME: Acha muitas soluções boas e diferentes entre si, em vez de uma só."""
import numpy as np
from p_util import num, lista
from p_conta import compilar
class CMA:
    """Estratégia evolutiva que aprende a forma da região boa (CMA-ES)."""
    def __init__(s, x0, sigma, rng, lam=None):
        n = s.n = len(x0); s.rng = rng; s.lam = lam or 4 + int(3 * np.log(n)); s.m = np.array(x0, float); s.sig = sigma; s.C = np.eye(n); s.pc = np.zeros(n); s.ps = np.zeros(n); s.fim = False; s.g = 0
    def pedir(s):
        w, B = np.linalg.eigh(s.C); s.D = np.sqrt(np.maximum(w, 1e-20)); s.B = B
        return s.m + s.sig * (s.rng.standard_normal((s.lam, s.n)) * s.D) @ B.T
    def contar(s, X, ordem, pais):
        mu = max(1, min(pais, len(ordem))); w = np.log(mu + .5) - np.log(np.arange(1, mu + 1)); w /= w.sum(); me = 1 / (w ** 2).sum(); n = s.n; s.g += 1
        cs = (me + 2) / (n + me + 5); ds = 1 + 2 * max(0, np.sqrt((me - 1) / (n + 1)) - 1) + cs; cc = (4 + me / n) / (n + 4 + 2 * me / n); c1 = 2 / ((n + 1.3) ** 2 + me); cm = min(1 - c1, 2 * (me - 2 + 1 / me) / ((n + 2) ** 2 + me)); cm = max(cm, 0)
        Y = (X[ordem[:mu]] - s.m) / s.sig; y = w @ Y; s.m = s.m + s.sig * y
        s.ps = (1 - cs) * s.ps + np.sqrt(cs * (2 - cs) * me) * (s.B @ ((s.B.T @ y) / s.D)); en = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
        h = np.linalg.norm(s.ps) / np.sqrt(1 - (1 - cs) ** (2 * s.g)) < (1.4 + 2 / (n + 1)) * en
        s.pc = (1 - cc) * s.pc + h * np.sqrt(cc * (2 - cc) * me) * y; s.C = (1 - c1 - cm) * s.C + c1 * np.outer(s.pc, s.pc) + cm * (Y.T * w) @ Y
        s.sig *= np.exp(min(1, (cs / ds) * (np.linalg.norm(s.ps) / en - 1))); s.C = (s.C + s.C.T) / 2; s.fim = s.sig * np.sqrt(np.max(np.diag(s.C))) < 1e-9 or not np.isfinite(s.C).all() or s.sig > 1e6
def cobrir(fun, lo, hi, mlo, mhi, casas, avaliacoes, semente=0, alfa=.1, modo="cma"):
    """fun(X)->(valor, medidas[n,k]). Cada casa guarda o melhor; a régua de cada casa sobe devagar (ideia do CMA-MAE), para insistir no que ainda rende."""
    rng = np.random.default_rng(semente); n = len(lo); k = len(mlo); tot = casas ** k; V = np.full(tot, -np.inf); S = np.zeros((tot, n)); M = np.zeros((tot, k)); T = None; feitas = 0
    esc = hi - lo; em = [CMA(np.full(n, .5), .25, np.random.default_rng([semente, i]), max(16, 4 + int(3 * np.log(n)))) for i in range(4)] if modo == "cma" else []; i = 0
    while feitas < avaliacoes:
        if modo == "cma": e = em[i % len(em)]; U = e.pedir(); i += 1
        elif modo == "acaso": U = rng.random((36, n))
        else:
            ok = np.flatnonzero(np.isfinite(V)); U = rng.random((36, n)) if len(ok) < 5 else (S[rng.choice(ok, 36)] - lo) / esc + rng.normal(0, .08, (36, n))
        U = U[:avaliacoes - feitas]; fora = np.sum((U - np.clip(U, 0, 1)) ** 2, 1); X = lo + np.clip(U, 0, 1) * esc; v, m = fun(X); feitas += len(X); v = np.where(np.isfinite(v), v, -1e9)
        if T is None: piso = float(np.min(v)); T = np.full(tot, piso)
        piso = min(piso, float(np.min(v))); c = np.clip(((m - mlo) / (mhi - mlo) * casas), 0, casas - 1e-9).astype(int); c = np.where(np.isfinite(m), c, 0); id_ = np.ravel_multi_index(c.T, (casas,) * k); ganho = np.empty(len(X))
        for j in range(len(X)):
            q = id_[j]; ganho[j] = v[j] - T[q] - 10 * fora[j] * (abs(v[j]) + 1)
            if v[j] > T[q]: T[q] = (1 - alfa) * T[q] + alfa * v[j]
            if v[j] > V[q]: V[q] = v[j]; S[q] = X[j]; M[q] = m[j]
        if modo == "cma" and len(U) == e.lam:
            pais = int((ganho > 0).sum())
            if pais == 0 or e.fim or e.g > 150:
                ok = np.flatnonzero(np.isfinite(V)); e.__init__((S[rng.choice(ok)] - lo) / esc, .15, e.rng, e.lam)
            else: e.contar(U, np.argsort(-ganho), pais)
    return V, S, M, piso
def calcular(e, p):
    vs = e.get("variaveis")
    if not isinstance(vs, dict) or not 1 <= len(vs) <= 20: raise ValueError("'variaveis' precisa ser um objeto nome: [mínimo, máximo]")
    nomes = list(vs); L = np.array([[float(a) for a in vs[n]] for n in nomes])
    if L.shape[1] != 2 or (L[:, 1] <= L[:, 0]).any(): raise ValueError("cada variável precisa de mínimo menor que máximo")
    md = lista(e, "medidas", 1, 2); f = compilar(e.get("nota"), nomes); g = [compilar(m["conta"], nomes) for m in md]; ml = np.array([[float(m["min"]), float(m["max"])] for m in md]); casas = num(p, "casas", 2, 60, 15, True); av = num(p, "avaliacoes", 100, 60000, 6000, True); sem = num(p, "semente", 0, None, 0, True)
    if (ml[:, 1] <= ml[:, 0]).any(): raise ValueError("cada medida precisa de min menor que max")
    def fun(X):
        d = {n: X[:, i] for i, n in enumerate(nomes)}; z = np.zeros(len(X))
        with np.errstate(all="ignore"): return f(d) + z, np.stack([q(d) + z for q in g], 1)
    V, S, M, piso = cobrir(fun, L[:, 0], L[:, 1], ml[:, 0], ml[:, 1], casas, av, sem); ok = np.flatnonzero(np.isfinite(V)); o = ok[np.argsort(-V[ok])]
    sol = [{"nota": round(float(V[i]), 6), "medidas": [round(float(x), 5) for x in M[i]], "valores": {n: round(float(x), 6) for n, x in zip(nomes, S[i])}} for i in o[:num(p, "mostrar", 1, 2000, 30, True)]]
    return {"melhor": sol[0], "casas_preenchidas": int(len(ok)), "casas_total": int(len(V)), "cobertura_pct": round(100 * len(ok) / len(V), 1), "solucoes": sol}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
