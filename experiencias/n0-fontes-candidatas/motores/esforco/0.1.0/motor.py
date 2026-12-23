"""ESFORÇO: Diz se a peça impressa aguenta a carga, onde quebra e em que posição imprimir."""
import numpy as np
from p_util import num, vetor, lista
def rigidez(nu):
    """Matriz de um cubinho de 8 pontos com E = 1 e lado 1."""
    C = np.zeros((6, 6)); C[:3, :3] = nu; np.fill_diagonal(C[:3, :3], 1 - nu); C[3:, 3:] = np.eye(3) * (1 - 2 * nu) / 2; C /= (1 + nu) * (1 - 2 * nu); N = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]); s = N * 2 - 1; g = np.array([-1, 1]) / np.sqrt(3); K = np.zeros((24, 24))
    def B(x):
        f = (1 + s * x) / 2; d = np.stack([s[:, 0] * f[:, 1] * f[:, 2], f[:, 0] * s[:, 1] * f[:, 2], f[:, 0] * f[:, 1] * s[:, 2]], 1); b = np.zeros((6, 24)); b[0, ::3] = d[:, 0]; b[1, 1::3] = d[:, 1]; b[2, 2::3] = d[:, 2]; b[3, ::3] = d[:, 1]; b[3, 1::3] = d[:, 0]; b[4, 1::3] = d[:, 2]; b[4, 2::3] = d[:, 1]; b[5, ::3] = d[:, 2]; b[5, 2::3] = d[:, 0]; return b
    # modos internos (Wilson): sem eles o cubinho não sabe dobrar e a peça parece dura demais
    Kui = np.zeros((24, 9)); Kii = np.zeros((9, 9))
    def Bi(x):
        b = np.zeros((6, 9))
        for a in range(3): v = -4 * x[a]; b[a, 3 * a + a] = v; b[[3, 3, 4, 4, 5, 5], :] += 0; o = {0: ((3, 1), (5, 2)), 1: ((3, 0), (4, 2)), 2: ((4, 1), (5, 0))}[a]; [b.__setitem__((l, 3 * a + c), v) for l, c in o]
        return b
    for a in g:
        for b in g:
            for c in g: x = np.array([a, b, c]); P, Q = B(x), Bi(x); K += P.T @ C @ P / 8; Kui += P.T @ C @ Q / 8; Kii += Q.T @ C @ Q / 8
    T = -np.linalg.solve(Kii, Kui.T); return K + Kui @ T, C, B(np.zeros(3)), N
def resolver(cheio, h, E, nu, preso, F, tol=1e-6, voltas=6000):
    """Gradiente conjugado sem montar a matriz gigante, com freio por bloco."""
    K, C, B, N = rigidez(nu); el = np.argwhere(cheio); d = np.array(cheio.shape) + 1; g = lambda q: q[..., 0] * d[1] * d[2] + q[..., 1] * d[2] + q[..., 2]; no = g(el[:, None] + N); nn = d.prod(); usa = np.zeros(nn, bool); usa[no] = True; ue = (E[tuple(el.T)] if isinstance(E, np.ndarray) else np.full(len(el), E)) * h; liv = usa & ~preso
    def A(u): f = (u[no].reshape(-1, 24) @ K) * ue[:, None]; f = f.reshape(-1, 8, 3); o = np.stack([np.bincount(no.ravel(), f[..., c].ravel(), nn) for c in range(3)], 1); o[~liv] = 0; return o
    kd = np.diag(K).reshape(8, 3); D = np.stack([np.bincount(no.ravel(), (ue[:, None] * kd[None, :, c]).ravel(), nn) for c in range(3)], 1); D[~liv] = 1; b = F.copy(); b[~liv] = 0; u = np.zeros_like(b); r = b.copy(); z = r / D; p = z.copy(); rz = (r * z).sum(); n0 = np.linalg.norm(b)
    if n0 == 0: raise ValueError("nenhuma força caiu em cima da peça")
    for i in range(voltas):
        q = A(p); a = rz / (p * q).sum(); u += a * p; r -= a * q
        if np.linalg.norm(r) < tol * n0: break
        z = r / D; r2 = (r * z).sum(); p = z + r2 / rz * p; rz = r2
    s = (u[no].reshape(-1, 24) @ B.T / h) @ C * (ue / h)[:, None]; return u, s, el, no, np.linalg.norm(r) / n0, usa
def von_mises(s): a, b, c, x, y, z = s.T; return np.sqrt(((a - b) ** 2 + (b - c) ** 2 + (c - a) ** 2) / 2 + 3 * (x * x + y * y + z * z))
EIX = {"x": 0, "y": 1, "z": 2}
def beirada(s, el, forma):
    """A conta sai no meio da casa; na dobra o pior fica na superfície. Estica meia casa até a beirada."""
    ix = np.full(np.array(forma) + 2, -1); ix[tuple((el + 1).T)] = np.arange(len(el)); o = s.copy()
    for a in range(3):
        d = np.zeros(3, int); d[a] = 1; mais, menos = ix[tuple((el + 1 + d).T)], ix[tuple((el + 1 - d).T)]; k = np.flatnonzero((mais < 0) & (menos >= 0)); o[k] += .5 * (s[k] - s[menos[k]]); k = np.flatnonzero((menos < 0) & (mais >= 0)); o[k] += .5 * (s[k] - s[mais[k]])
    return o
def lugar(q, cheio, h, nome):
    """'x-', 'z+'... = face inteira; ou uma caixa de até, em mm."""
    d = np.array(cheio.shape) + 1; G = np.stack(np.meshgrid(*[np.arange(n) * h for n in d], indexing="ij"), -1).reshape(-1, 3); usa = np.zeros(d, bool)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1): usa[i:i + cheio.shape[0], j:j + cheio.shape[1], k:k + cheio.shape[2]] |= cheio
    usa = usa.ravel()
    if isinstance(q, str) and len(q) == 2 and q[0] in EIX and q[1] in "+-": a = EIX[q[0]]; v = G[usa, a]; m = usa & (np.abs(G[:, a] - (v.max() if q[1] == "+" else v.min())) < h * .1)
    elif isinstance(q, dict): a, b = np.array(vetor(q.get("de"), "de", 3)), np.array(vetor(q.get("ate"), "ate", 3)); m = usa & (G >= a - h * .51).all(1) & (G <= b + h * .51).all(1)
    else: raise ValueError(f"'{nome}': use uma face como 'x-' ou uma caixa com 'de' e 'ate'")
    if not m.any(): raise ValueError(f"'{nome}' não encosta na peça")
    return m
def voxel(V, F, h):
    """Enche a malha contando quantas paredes uma linha atravessa."""
    lo = V.min(0); n = np.maximum(1, np.rint((V.max(0) - lo) / h).astype(int)); O = np.zeros(n, bool); A, B, C = (V[F[:, i]] - lo for i in range(3)); cr = [[[] for _ in range(n[1])] for _ in range(n[0])]
    for a, b, c in zip(A, B, C):
        m = np.stack([a, b, c]); i0 = np.maximum(np.floor(m[:, :2].min(0) / h - .5).astype(int), 0); i1 = np.minimum(np.ceil(m[:, :2].max(0) / h).astype(int), n[:2] - 1); d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-12: continue
        for i in range(i0[0], i1[0] + 1):
            for j in range(i0[1], i1[1] + 1):
                x, y = (i + .5) * h + 1.3e-6, (j + .5) * h + 2.7e-6; u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d
                if u >= 0 and v >= 0 and u + v <= 1: cr[i][j].append(a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]))
    z = (np.arange(n[2]) + .5) * h
    for i in range(n[0]):
        for j in range(n[1]):
            if cr[i][j]: O[i, j] = np.searchsorted(np.sort(cr[i][j]), z) % 2 == 1
    if not O.any(): raise ValueError("a peça sumiu nesta casa; diminua 'casa_mm'")
    return O
def analisar(O, h, E, nu, lim, limz, preso, forcas, orient=2):
    if O.sum() > 60000: raise ValueError("casas demais; aumente 'casa_mm'")
    from collections import deque
    vis = np.zeros_like(O); q = deque([tuple(np.argwhere(O)[0])]); vis[q[0]] = True
    while q:
        c = q.popleft()
        for a in range(3):
            for s in (-1, 1):
                k = list(c); k[a] += s; k = tuple(k)
                if 0 <= k[a] < O.shape[a] and O[k] and not vis[k]: vis[k] = True; q.append(k)
    if vis.sum() != O.sum(): raise ValueError("a peça está em pedaços soltos")
    m = lugar(preso, O, h, "preso_em"); F = np.zeros((m.size, 3)); d = np.array(O.shape) + 1; peso = np.zeros(d)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1): peso[i:i + O.shape[0], j:j + O.shape[1], k:k + O.shape[2]] += O
    peso = peso.ravel()
    for f in forcas: w = lugar(f.get("onde"), O, h, "onde") * peso; F += np.outer(w / w.sum(), vetor(f.get("newtons"), "newtons", 3))
    u, s, el, no, res, usa = resolver(O, h, E, nu, m, F); s = beirada(s, el, O.shape); vm = von_mises(s); tr = np.maximum(s[:, orient], 0); cis = {2: s[:, 4:6], 0: s[:, [3, 5]], 1: s[:, 3:5]}[orient]; sep = np.sqrt(tr ** 2 + 3 * (cis ** 2).sum(1)); q = np.maximum(vm / lim, sep / limz); return u, s, el, vm, sep, q, res
def calcular(e, p):
    h = num(e, "casa_mm", .05, 1000, 1.)
    if e.get("caixa_mm") is not None: n = np.rint(np.array(vetor(e["caixa_mm"], "caixa_mm", 3)) / h).astype(int); O = np.ones(np.maximum(n, 1), bool) if n.prod() <= 60000 else (_ for _ in ()).throw(ValueError("casas demais; aumente 'casa_mm'"))
    else:
        from p_util import arr
        V, F = arr(e.get("vertices"), "vertices"), arr(e.get("faces"), "faces").astype(int)
        if F.min() < 0 or F.max() >= len(V): raise ValueError("'faces' aponta para vértice que não existe")
        if (np.ptp(V, axis=0) / h).prod() > 400000: raise ValueError("casas demais; aumente 'casa_mm'")
        O = voxel(V, F, h)
    for f in e.get("furos", []): O[tuple(slice(max(0, int(round(a / h))), int(round(b / h))) for a, b in zip(vetor(f["de"], "de", 3), vetor(f["ate"], "ate", 3)))] = False
    E = num(p, "rigidez_mpa", 1, 1e6, 2300.); lim = num(p, "resistencia_mpa", .1, 1e5, 45.); k = num(p, "cola_entre_camadas", .05, 1, .55); ori = p.get("camadas_em", "z")
    if ori not in EIX: raise ValueError("'camadas_em' é x, y ou z")
    u, s, el, vm, sep, q, res = analisar(O, h, E, num(p, "poisson", 0, .45, .35), lim, lim * k, e.get("preso_em"), lista(e, "forcas", 1, 50), EIX[ori]); i = int(q.argmax()); seg = float(1 / max(q.max(), 1e-12)); r = {}
    for a, c in EIX.items(): t = np.maximum(s[:, c], 0); cz = {2: s[:, 4:6], 0: s[:, [3, 5]], 1: s[:, 3:5]}[c]; r[a] = round(float(1 / max(np.maximum(vm / lim, np.sqrt(t ** 2 + 3 * (cz ** 2).sum(1)) / (lim * k)).max(), 1e-12)), 3)
    return {"aguenta": seg >= num(p, "folga_de_seguranca", 1, 20, 2.), "vezes_que_aguenta": round(seg, 3), "ponto_fraco_mm": [round(float((x + .5) * h), 3) for x in el[i]], "vai_soltar_camada": bool(sep[i] / (lim * k) > vm[i] / lim), "entorta_mm": round(float(np.linalg.norm(u, axis=1).max()), 5), "esforco_max_mpa": round(float(vm.max()), 4), "vezes_por_posicao_de_impressao": r, "melhor_posicao": max(r, key=r.get), "casas": int(O.sum()), "erro_da_conta": float(f"{res:.1e}")}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
