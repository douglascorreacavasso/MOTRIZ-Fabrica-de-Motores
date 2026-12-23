"""ALAVANCA: Mostra quanto cada canal de anúncio vendeu de verdade e como dividir a verba."""
import numpy as np
from p_util import num, vetor
def eco(x, a, L=12):
    """O anúncio de hoje ainda vende amanhã: soma com esquecimento (adstock), normalizada."""
    w = a ** np.arange(L); return np.convolve(x, w / w.sum())[:len(x)]
def satura(x, k, s): z = np.maximum(x, 0) ** s; return z / (z + k ** s + 1e-300)
def _base(T, ciclo, extra):
    t = np.linspace(-.5, .5, T); c = [np.ones(T), t]
    for i in range(1, 3 if ciclo >= 6 else 2):
        if ciclo > 1 and T >= 1.5 * ciclo: w = 2 * np.pi * i * np.arange(T) / ciclo; c += [np.sin(w), np.cos(w)]
    return np.stack(c + [(x - x.mean()) / (x.std() + 1e-12) for x in extra], 1)
def nnls(A, b, livres, voltas=400):
    """Mínimos quadrados em que canal nenhum pode ter efeito negativo."""
    G = A.T @ A; h = A.T @ b; d = np.diag(G) + 1e-9 * np.trace(G); x = np.zeros(len(h)); G = G + 1e-6 * np.diag(d)
    for _ in range(voltas):
        x0 = x.copy()
        for j in range(len(h)): v = x[j] + (h[j] - G[j] @ x) / G[j, j]; x[j] = v if j < livres else max(v, 0)
        if np.abs(x - x0).max() < 1e-9 * (np.abs(x).max() + 1e-12): break
    return x
def ajustar(y, X, B, rng, tiros=60, peso=None):
    n, k = X.shape; W = np.ones(n) if peso is None else np.sqrt(peso); m = np.maximum(X.mean(0), 1e-12); q, _ = np.linalg.qr(B * W[:, None]); P = lambda v: v - q @ (q.T @ v); yr = P(y * W)
    def custo(th):
        F = np.stack([satura(eco(X[:, j], th[j, 0]), th[j, 1] * m[j], th[j, 2]) for j in range(k)], 1); A = P(F * W[:, None]); b = nnls(A, yr, 0, 60); r = yr - A @ b; return float(r @ r) * (1 + .002 * ((np.log(th[:, 1])) ** 2 + (th[:, 0] - .3) ** 2 + (th[:, 2] - 1.2) ** 2).sum()), b, F
    mel = None
    for _ in range(tiros):
        th = np.stack([rng.uniform(0, .85, k), np.exp(rng.uniform(-1, 1.2, k)), rng.uniform(.7, 2.2, k)], 1); c = custo(th); mel = (c[0], th, c) if mel is None or c[0] < mel[0] else mel
    sd = np.array([.2, .4, .4])
    for i in range(tiros * 4):
        th = mel[1].copy(); j = rng.integers(k); th[j] += rng.normal(0, 1, 3) * sd * .985 ** i + 0; th[:, 0] = np.clip(th[:, 0], 0, .9); th[:, 1] = np.clip(th[:, 1], .1, 8); th[:, 2] = np.clip(th[:, 2], .5, 3); c = custo(th)
        if c[0] < mel[0]: mel = (c[0], th, c)
    _, th, (_, b, F) = mel; g = np.linalg.lstsq(B * W[:, None], (y - F @ b) * W, rcond=None)[0]; return th, b, F, F @ b + B @ g
def dividir(tot, f, lo, hi, passos=400):
    """Põe cada real onde ele rende mais naquele momento; testa também saltos grandes, por causa da curva em S."""
    x = lo.copy(); k = len(lo); h = (tot - x.sum()) / passos
    if h < 0: raise ValueError("o orçamento não cobre os mínimos")
    r = passos
    while r > 0:
        mel = None
        for j in range(k):
            for s in (1, 5, 20, 60, 150):
                if s <= r and x[j] + s * h <= hi[j] + 1e-9: g = (f(j, x[j] + s * h) - f(j, x[j])) / s; mel = (g, j, s) if mel is None or g > mel[0] + 1e-15 else mel
        if mel is None or mel[0] <= 0: break
        x[mel[1]] += mel[2] * h; r -= mel[2]
    return x
def calcular(e, p):
    y = np.array(vetor(e.get("vendas"), "vendas")); C = e.get("gastos"); T = len(y)
    if not isinstance(C, dict) or not 1 <= len(C) <= 8: raise ValueError("'gastos' precisa ter de 1 a 8 canais, cada um com sua lista")
    if T < 20 or T > 1500: raise ValueError("preciso de 20 a 1500 períodos")
    nm = list(C); X = np.array([vetor(C[c], c, T) for c in nm]).T
    if (X < 0).any() or (X.sum(0) == 0).any(): raise ValueError("gasto não pode ser negativo nem todo zero")
    ex = [np.array(vetor(v, k, T)) for k, v in e.get("outros", {}).items()]; B = _base(T, num(p, "ciclo", 0, 400, 52, True), ex); rng = np.random.default_rng(num(p, "semente", 0, None, 0, True)); th, b, F, yh = ajustar(y, X, B, rng); r2 = 1 - ((y - yh) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-12); m = X.mean(0); N = num(p, "repeticoes", 5, 200, 30, True); A = [(th, b)]
    for _ in range(N): t2, b2, *_x = ajustar(y, X, B, rng, 14, np.repeat(rng.exponential(1, T // 4 + 1), 4)[:T]); A.append((t2, b2))
    cont = np.array([[bb[j] * satura(eco(X[:, j], t[j, 0]), t[j, 1] * m[j], t[j, 2]).sum() for j in range(len(nm))] for t, bb in A]); roi = cont / X.sum(0); lo, hi = np.percentile(roi, [5, 95], 0); med = lambda j, x, ps=A: float(np.mean([bb[j] * satura(x, t[j, 1] * m[j], t[j, 2]) for t, bb in ps])); o = {}
    for j, c in enumerate(nm): v = X[:, j].std() / (m[j] + 1e-12); o[c] = {"retorno_por_real": round(float(np.median(roi[:, j])), 4), "faixa_90": [round(float(lo[j]), 4), round(float(hi[j]), 4)], "vendas_que_trouxe": round(float(np.median(cont[:, j])), 2), "proximo_real_rende": round((med(j, m[j] * 1.05) - med(j, m[j])) / (m[j] * .05), 4), "lembranca_por_periodo": round(float(th[j, 0]), 3), "da_para_confiar": bool(v > .15 and hi[j] - lo[j] < max(float(np.median(roi[:, j])), 1e-9) * 1.2)}
    tot = num(e, "orcamento", 0, None, float(m.sum())); x = dividir(tot, med, np.zeros(len(nm)), np.maximum(X.max(0) * 1.2, 0)); return {"canais": o, "dividir_assim": {c: round(float(v), 2) for c, v in zip(nm, x)}, "sobra_sem_uso": round(float(tot - x.sum()), 2), "ganho_esperado_por_periodo": round(sum(med(j, x[j]) - med(j, m[j]) for j in range(len(nm))), 3), "explica_pct": round(100 * float(r2), 1)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
