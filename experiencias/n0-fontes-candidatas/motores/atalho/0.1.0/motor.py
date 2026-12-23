"""ATALHO: Busca os itens mais parecidos em listas enormes olhando só um pedaço delas."""
import numpy as np
from p_util import num, arr
def kmeans(X, k, rng, voltas=12):
    C = X[rng.choice(len(X), k, replace=False)].copy()
    for _ in range(voltas):
        a = perto(X, C); n = np.bincount(a, minlength=k); S = np.zeros_like(C); np.add.at(S, a, X); ok = n > 0; C[ok] = S[ok] / n[ok, None]; v = np.flatnonzero(~ok)
        if len(v): g = np.argsort(-n)[:len(v)]; C[v] = C[g] * (1 + 1e-3 * rng.standard_normal(C[g].shape))
    return C
def perto(X, C):
    o = np.empty(len(X), int)
    for i in range(0, len(X), 4096): o[i:i + 4096] = (-2 * X[i:i + 4096] @ C.T + (C * C).sum(1)).argmin(1)
    return o
class Indice:
    """Gavetas + código curto por pedaço do vetor + conferência exata dos finalistas."""
    def __init__(s, X, rng, gavetas=None, pedacos=None):
        n, d = X.shape; s.X = X.astype(np.float32); g = gavetas or max(1, int(np.sqrt(n))); T = s.X[rng.choice(n, min(n, 40 * g, 40000), replace=False)]; s.C = kmeans(T, min(g, len(T)), rng); a = perto(s.X, s.C); s.o = np.argsort(a, kind="stable"); s.ini = np.r_[0, np.cumsum(np.bincount(a, minlength=len(s.C)))]; m = pedacos or max(1, d // 4); s.cor = np.array_split(np.arange(d), min(m, d)); R = s.X - s.C[a]; s.B = []; cod = []; q = rng.choice(n, min(n, 6000), replace=False)
        for c in s.cor: k = min(256 if n > 5000 else 32, len(q)); b = kmeans(R[q][:, c], k, rng, 8); s.B.append(b); cod.append(perto(R[:, c], b))
        s.cod = np.array(cod, np.uint8).T[s.o]; s.Xo = s.X[s.o]
    def buscar(s, q, k, abre, conf):
        q = q.astype(np.float32); dc = ((s.C - q) ** 2).sum(1); g = np.argpartition(dc, min(abre, len(dc)) - 1)[:abre]; I, D = [], []
        for c in g:
            a, b = s.ini[c], s.ini[c + 1]
            if a == b: continue
            r = q - s.C[c]; t = np.zeros(b - a, np.float32)
            for j, cc in enumerate(s.cor): t += ((s.B[j] - r[cc]) ** 2).sum(1)[s.cod[a:b, j]]
            I.append(np.arange(a, b)); D.append(t)
        if not I: return np.empty(0, int), np.empty(0), 0
        I, D = np.concatenate(I), np.concatenate(D); v = len(I)
        if len(I) > conf: I = I[np.argpartition(D, conf - 1)[:conf]]
        e = ((s.Xo[I] - q) ** 2).sum(1); o = np.argsort(e, kind="stable")[:k]; return s.o[I[o]], np.sqrt(e[o]), v
def exato(X, q, k): d = ((X - q) ** 2).sum(1); o = np.argsort(d, kind="stable")[:k]; return o, np.sqrt(d[o])
def regular(ix, k, meta, rng, prov=40):
    """Abre gavetas até acertar o combinado, medido contra a busca exata em itens de verdade."""
    Q = ix.X[rng.choice(len(ix.X), min(prov, len(ix.X)), replace=False)] ; Q = Q + rng.standard_normal(Q.shape).astype(np.float32) * ix.X.std(0) * .05; V = [set(exato(ix.X, q, k)[0].tolist()) for q in Q]; ab = 1; r = 0.
    while True:
        cf = max(4 * k, 64)
        while cf <= 32 * max(k, 8):
            H = [ix.buscar(q, k, ab, cf) for q in Q]; r = np.mean([len(v & set(h[0].tolist())) / len(v) for v, h in zip(V, H)])
            if r >= meta: return ab, cf, float(r), float(np.mean([h[2] for h in H]) / len(ix.X))
            cf *= 2
        if ab >= len(ix.C): return ab, len(ix.X), 1., 1.
        ab = min(len(ix.C), max(ab + 1, int(ab * 1.6)))
def calcular(e, p):
    X = arr(e.get("itens"), "itens"); Q = arr(e.get("procurar"), "procurar")
    if X.shape[1] != Q.shape[1]: raise ValueError("'itens' e 'procurar' precisam ter a mesma quantidade de números")
    k = min(num(p, "quantos", 1, 1000, 5, True), len(X)); rng = np.random.default_rng(num(p, "semente", 0, None, 0, True))
    if p.get("por_direcao", False): X, Q = (A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-12) for A in (X, Q))
    if len(X) < 2000: R = [exato(X, q, k) for q in Q]; inf = dict(modo="exato: são poucos itens", acerto_medido=1., parte_olhada=1.)
    else: ix = Indice(X, rng); a, c, r, v = regular(ix, k, num(p, "acerto_minimo", .5, 1, .95), rng); R = [ix.buscar(q, k, a, c)[:2] for q in Q]; inf = dict(modo="atalho", acerto_medido=round(r, 4), parte_olhada=round(v, 4))
    return dict(inf, achados=[[{"item": int(i), "distancia": round(float(d), 5)} for i, d in zip(*r)] for r in R])

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
