"""SENDA: Acha por onde um personagem consegue passar em qualquer cenário 3D."""
import heapq, math
import numpy as np
from p_util import num, vetor, lista, arr
def chao(V, F, cel, incl, alt, degrau):
    """Corta o cenário em colunas e guarda todos os pisos de cada uma: anda em cima e embaixo da ponte."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; N = np.cross(B - A, C - A); L = np.linalg.norm(N, axis=1); ok = L > 1e-12; A, B, C, N = A[ok], B[ok], C[ok], N[ok] / L[ok, None]; lo = V.min(0); n = np.ceil((V.max(0) - lo)[:2] / cel).astype(int) + 1
    if n.prod() > 250000: raise ValueError("cenário grande demais para esta casa; aumente 'casa_m'")
    S = {}
    for a, b, c, nn in zip(A, B, C, N):
        if abs(nn[2]) < 1e-9:
            z = [a[2], b[2], c[2]]; P = np.array([a, b, c])[:, :2]; m = max(2, int(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / cel * 2) + 1)
            for k in set(tuple(np.rint((p + (q - p) * t - lo[:2]) / cel).astype(int)) for p, q in ((P[0], P[1]), (P[1], P[2]), (P[2], P[0])) for t in np.linspace(0, 1, m)): S.setdefault(k, []).append((max(z), min(z), False))
            continue
        i0 = np.maximum(np.ceil((np.minimum(np.minimum(a, b), c)[:2] - lo[:2]) / cel - 1e-9).astype(int), 0); i1 = np.floor((np.maximum(np.maximum(a, b), c)[:2] - lo[:2]) / cel + 1e-9).astype(int); X, Y = np.meshgrid(np.arange(i0[0], i1[0] + 1), np.arange(i0[1], i1[1] + 1), indexing="ij"); x, y = lo[0] + X * cel, lo[1] + Y * cel; s = np.sign(nn[2]); D = np.ones(X.shape, bool)
        for p, q in ((a, b), (b, c), (c, a)): D &= s * ((q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0])) >= -1e-9
        z = a[2] - (nn[0] * (x - a[0]) + nn[1] * (y - a[1])) / nn[2]
        for i, j in zip(*np.nonzero(D)): S.setdefault((int(X[i, j]), int(Y[i, j])), []).append((float(z[i, j]), float(z[i, j]), abs(nn[2]) >= incl))
    P = {}
    for k, v in S.items():
        v.sort(); r = []
        for i, (z, _, an) in enumerate(v):
            teto = min((q[1] if q[1] > z + 1e-6 else z + 1e-6 for q in v[i + 1:] if q[0] > z + 1e-6), default=1e9)
            if an and teto - z >= alt and not (r and z - r[-1] < 1e-6): r.append(z)
        if r: P[k] = r
    return P, lo
VIZ = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1)]
def vizinho(P, k, z, d, degrau):
    r = P.get((k[0] + d[0], k[1] + d[1]))
    if not r: return None
    q = min(r, key=lambda a: abs(a - z)); return q if abs(q - z) <= degrau else None
def emagrecer(P, raio, cel, degrau):
    """Tira do chão tudo que fica a menos de um raio da beira ou da parede."""
    if raio <= 0: return P
    n = raio / cel; dist = {}; f = []
    for k, r in P.items():
        for z in r:
            if any(vizinho(P, k, z, d, degrau) is None for d in VIZ[:4]): dist[k, z] = .5; f.append((.5, k, z))
    heapq.heapify(f)
    while f:
        d, k, z = heapq.heappop(f)
        if d > dist[k, z] or d > n: continue
        for v in VIZ:
            q = vizinho(P, k, z, v, degrau); o = (k[0] + v[0], k[1] + v[1])
            if q is not None and d + math.hypot(*v) < dist.get((o, q), 9e9): dist[o, q] = d + math.hypot(*v); heapq.heappush(f, (dist[o, q], o, q))
    out = {}
    for k, r in P.items():
        g = [z for z in r if dist.get((k, z), 9e9) >= n]
        if g: out[k] = g
    return out
def achar(P, a, b, degrau, cel):
    h = lambda k: cel * (max(abs(k[0] - b[0][0]), abs(k[1] - b[0][1])) + .41421356 * min(abs(k[0] - b[0][0]), abs(k[1] - b[0][1]))); g = {a: 0.}; pai = {}; f = [(h(a[0]), a)]; feito = set()
    while f:
        _, c = heapq.heappop(f)
        if c == b: break
        if c in feito: continue
        feito.add(c); k, z = c
        for d in VIZ:
            q = vizinho(P, k, z, d, degrau)
            if q is None or d[0] and d[1] and (vizinho(P, k, z, (d[0], 0), degrau) is None or vizinho(P, k, z, (0, d[1]), degrau) is None): continue
            o = ((k[0] + d[0], k[1] + d[1]), q); cu = g[c] + math.hypot(cel * math.hypot(*d), q - z)
            if cu < g.get(o, 9e18): g[o] = cu; pai[o] = c; heapq.heappush(f, (cu + h(o[0]), o))
    if b not in g: return None, len(feito)
    r = [b]
    while r[-1] != a: r.append(pai[r[-1]])
    return r[::-1], len(feito)
def visivel(P, a, b, degrau):
    (x0, y0), z = a; (x1, y1), zf = b; n = max(abs(x1 - x0), abs(y1 - y0)) * 2; kx = (x0, y0)
    for i in range(1, n + 1):
        k = (int(math.floor(x0 + (x1 - x0) * i / n + .5)), int(math.floor(y0 + (y1 - y0) * i / n + .5)))
        if k == kx: continue
        d = (k[0] - kx[0], k[1] - kx[1])
        if d[0] and d[1] and (vizinho(P, kx, z, (d[0], 0), degrau) is None or vizinho(P, kx, z, (0, d[1]), degrau) is None): return False
        z = vizinho(P, kx, z, d, degrau)
        if z is None: return False
        kx = k
    return abs(z - zf) < 1e-6
def esticar(P, r, degrau):
    s = [r[0]]; i = 0
    while i < len(r) - 1:
        j = len(r) - 1
        while j > i + 1 and not visivel(P, r[i], r[j], degrau): j -= 1
        s.append(r[j]); i = j
    return s
def caminho(V, F, ini, fim, cel=.2, raio=.3, alt=1.8, degrau=.4, graus=45):
    P, lo = chao(V, F, cel, math.cos(math.radians(graus)), alt, degrau); Q = emagrecer(P, raio, cel, degrau)
    def pegar(p):
        k = np.rint((p[:2] - lo[:2]) / cel).astype(int); m = None; R = int(raio / cel) + 3
        for i in range(-R, R + 1):
            for j in range(-R, R + 1):
                for z in Q.get((int(k[0]) + i, int(k[1]) + j), []):
                    d = math.hypot(i, j) * cel + 2 * abs(z - p[2])
                    if m is None or d < m[0]: m = (d, ((int(k[0]) + i, int(k[1]) + j), z))
        return m and m[1]
    a, b = pegar(ini), pegar(fim); area = sum(map(len, Q.values())) * cel * cel
    if a is None or b is None: return {"achou": False, "motivo": ("o começo" if a is None else "o fim") + " não está em cima de um chão onde o personagem cabe", "area_que_da_para_andar_m2": round(area, 2)}, None, None
    r, vis = achar(Q, a, b, degrau, cel)
    if r is None: return {"achou": False, "motivo": "não existe passagem para esse tamanho de personagem", "area_que_da_para_andar_m2": round(area, 2)}, None, None
    s = esticar(Q, r, degrau); w = lambda c: np.array([lo[0] + c[0][0] * cel, lo[1] + c[0][1] * cel, c[1]]); W = [w(c) for c in s]; bru = sum(np.linalg.norm(w(u) - w(v)) for u, v in zip(r, r[1:]))
    return {"achou": True, "pontos": [[round(float(x), 4) for x in q] for q in W], "comprimento_m": round(float(sum(np.linalg.norm(v - u) for u, v in zip(W, W[1:]))), 4), "comprimento_na_grade_m": round(float(bru), 4), "area_que_da_para_andar_m2": round(area, 2)}, W, [w(c) for c in r]
def malha(e):
    V = arr(e.get("vertices"), "vertices"); F = arr(e.get("faces"), "faces").astype(int)
    if V.shape[1] != 3 or F.shape[1] != 3 or F.min() < 0 or F.max() >= len(V): raise ValueError("'vertices' tem 3 números por ponto e 'faces' aponta para vértices que existem")
    return V, F
def calcular(e, p):
    V, F = malha(e)
    if len(F) > 60000: raise ValueError("até 60000 triângulos")
    return caminho(V, F, np.array(vetor(e.get("inicio"), "inicio", 3)), np.array(vetor(e.get("fim"), "fim", 3)), num(p, "casa_m", .001, 100, .2), num(p, "raio_m", 0, 100, .3), num(p, "altura_m", 0, 100, 1.8), num(p, "degrau_m", 0, 100, .4), num(p, "ladeira_max_graus", 1, 89, 45))[0]

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
