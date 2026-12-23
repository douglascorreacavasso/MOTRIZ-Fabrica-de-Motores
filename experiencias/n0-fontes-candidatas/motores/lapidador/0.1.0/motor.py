"""LAPIDADOR: Diminui os triângulos de um modelo 3D sem furar a malha e sem mudar o volume."""
import heapq
import numpy as np
from p_util import num, arr
def fechada(F):
    from collections import Counter
    c = Counter((int(a), int(b)) for f in F for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))); return all(v == 1 and c.get((b, a)) == 1 for (a, b), v in c.items())
def volume(V, F): return float(np.einsum("ij,ij->", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])) / 6)
def simplificar(V, F, alvo, tol=np.inf, vol=True):
    """Junta arestas pela menor soma de distâncias aos planos originais (quádricas). Recusa dobra de face e furo novo; mantém o volume."""
    V = V.copy(); F = F.copy(); nv = len(V); viva = np.ones(len(F), bool); viz = [set() for _ in range(nv)]
    for i, f in enumerate(F):
        for v in f: viz[v].add(i)
    def pl(f): a, b, c = V[F[f]]; n = np.cross(b - a, c - a); l = np.linalg.norm(n); return n / (l + 1e-300), l / 2
    Q = np.zeros((nv, 4, 4)); ar = {}
    for i, f in enumerate(F):
        n, A = pl(i); q = np.r_[n, -n @ V[f[0]]]; K = np.outer(q, q) * A
        for v in f: Q[v] += K
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): ar.setdefault((min(a, b), max(a, b)), []).append((i, a, b))
    Wt = np.zeros(nv)
    for i, f in enumerate(F):
        A = pl(i)[1]
        for v in f: Wt[v] += A
    for (a, b), l in ar.items():
        if len(l) == 1:  # beirada: plano em pé na borda, bem pesado, para a borda não recuar
            n = pl(l[0][0])[0]; d = V[b] - V[a]; m = np.cross(d, n); m /= np.linalg.norm(m) + 1e-300; q = np.r_[m, -m @ V[a]]; K = np.outer(q, q) * (d @ d) * 100; Q[a] += K; Q[b] += K
    fn = np.array([np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) for f in F]); fh = np.array([V[f[0]] @ np.cross(V[f[1]], V[f[2]]) for f in F])
    ver = np.zeros(nv, int); morto = np.zeros(nv, bool); H = []
    def cand(a, b):
        q = Q[a] + Q[b]; A = q[:3, :3]; cs = [(V[a] + V[b]) / 2, V[a], V[b]]; B = A + 1e-9 * (np.trace(A) + 1e-300) * np.eye(3); rh = -q[:3, 3] + 1e-9 * (np.trace(A) + 1e-300) * cs[0]
        if vol:  # ponto ótimo no plano que conserva o volume (Lindstrom-Turk)
            l = list(viz[a] | viz[b]); g = fn[l].sum(0); h = fh[l].sum()
            if g @ g > 1e-24:
                M = np.zeros((4, 4)); M[:3, :3] = B; M[:3, 3] = g; M[3, :3] = g
                try: x = np.linalg.solve(M, np.r_[rh, h])[:3]; cs.insert(0, x)
                except np.linalg.LinAlgError: pass
        try: cs.insert(1 if vol else 0, np.linalg.solve(B, rh))
        except np.linalg.LinAlgError: pass
        L = np.linalg.norm(V[a] - V[b]); mel = None
        for k, x in enumerate(cs):
            if not np.isfinite(x).all() or np.linalg.norm(x - (V[a] + V[b]) / 2) > 2 * L: continue
            h = np.r_[x, 1]; c = max(float(h @ q @ h), 0.)
            if k == 0 and vol: return c, x
            if mel is None or c < mel[0]: mel = (c, x)
        return mel
    def por(a, b):
        m = cand(a, b)
        if m: heapq.heappush(H, (m[0] + 1e-12 * float((V[a] - V[b]) @ (V[a] - V[b])), int(a), int(b), int(ver[a]), int(ver[b]), tuple(m[1])))
    for a, b in ar: por(a, b)
    n = len(F); pior = 0.
    while H and n > alvo:
        c, a, b, va, vb, x = heapq.heappop(H)
        if morto[a] or morto[b] or ver[a] != va or ver[b] != vb: continue
        er = np.sqrt(c / (Wt[a] + Wt[b] + 1e-300))
        if er > tol: continue
        x = np.array(x); co = viz[a] & viz[b]; na = {int(v) for f in viz[a] for v in F[f]}; nb = {int(v) for f in viz[b] for v in F[f]}
        if len((na & nb) - {a, b}) != len(co) or not co: continue  # condição de ligação: não abre furo nem cola paredes
        ruim = False
        for v in (a, b):
            for f in viz[v] - co:
                t = V[F[f]]; n0 = np.cross(t[1] - t[0], t[2] - t[0]); t = t.copy(); t[list(F[f]).index(v)] = x; n1 = np.cross(t[1] - t[0], t[2] - t[0])
                if n1 @ n0 < .2 * np.linalg.norm(n0) * np.linalg.norm(n1) or np.linalg.norm(n1) < 1e-14: ruim = True; break
            if ruim: break
        if ruim: continue
        V[a] = x; Q[a] += Q[b]; Wt[a] += Wt[b]; morto[b] = True; pior = max(pior, float(er))
        for f in co:
            viva[f] = False; n -= 1
            for v in F[f]: viz[v].discard(f)
        for f in list(viz[b]): F[f][F[f] == b] = a; viz[a].add(f)
        viz[b] = set(); ver[a] += 1; l = list(viz[a]); T = V[F[l]]; fn[l] = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fh[l] = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2]))
        for v in {int(v) for f in viz[a] for v in F[f]} - {a}: por(min(a, v), max(a, v))
    G = F[viva]; u, inv = np.unique(G, return_inverse=True); return V[u], inv.reshape(-1, 3), pior
def desvio(V, F, P):
    """Distância de cada ponto P à superfície (até o triângulo mais perto)."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; out = np.empty(len(P)); ab, ac = B - A, C - A; n = np.cross(ab, ac); nn = (n * n).sum(1) + 1e-300
    for i, p in enumerate(P):
        ap = p - A; v = np.einsum("ij,ij->i", np.cross(ap, ac), n) / nn; w = np.einsum("ij,ij->i", np.cross(ab, ap), n) / nn; den = (v >= 0) & (w >= 0) & (v + w <= 1); d = np.where(den, np.abs((ap * n).sum(1)) / np.sqrt(nn), np.inf)
        for s, t in ((A, B), (B, C), (C, A)): e = t - s; k = np.clip(((p - s) * e).sum(1) / ((e * e).sum(1) + 1e-300), 0, 1); d = np.minimum(d, np.linalg.norm(p - s - k[:, None] * e, axis=1))
        out[i] = d.min()
    return out
def calcular(e, p):
    V = arr(e.get("vertices"), "vertices"); F = arr(e.get("faces"), "faces").astype(int)
    if V.shape[1] != 3 or F.shape[1] != 3 or F.min() < 0 or F.max() >= len(V): raise ValueError("'faces' precisa ter 3 vértices que existem")
    if len(F) > 40000: raise ValueError("até 40000 triângulos por vez")
    al = num(e, "faces_desejadas", 1, 10 ** 7, max(4, len(F) // 2), True); f0 = fechada(F); v0 = volume(V, F); tm = float(np.linalg.norm(np.ptp(V, axis=0))); W, G, er = simplificar(V, F, al, num(e, "erro_max", 0, None, 1e30)); q = V[np.linspace(0, len(V) - 1, min(len(V), 300)).astype(int)]; h = desvio(W, G, q)
    return {"vertices": [[round(float(x), 6) for x in v] for v in W], "faces": G.tolist(), "faces_antes": len(F), "faces_depois": len(G), "chegou_no_pedido": len(G) <= al, "fechada_antes": f0, "fechada_depois": fechada(G), "volume_mudou_pct": round(100 * (volume(W, G) / v0 - 1), 4) if f0 and abs(v0) > 1e-12 else None, "maior_desvio": round(float(h.max()), 6), "maior_desvio_pct_do_tamanho": round(100 * float(h.max()) / tm, 4)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
