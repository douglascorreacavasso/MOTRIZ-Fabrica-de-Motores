"""Contorno de figura (sub-ponto), retas e arcos, DXF e SVG. Numpy puro."""
import math
import numpy as np
def nivel(G, v=.5):
    """Linhas de nível fechadas de uma matriz 0..1, no meio dos pontos. Devolve listas [x, y] em pontos da imagem; por fora no sentido horário da tela."""
    G = np.pad(np.asarray(G, float), 1); D = G >= v; seg = {}
    H, W = G.shape; t = lambda a, b: min(max((v - a) / (b - a), .001), .999)
    cod = D[:-1, :-1] * 1 + D[:-1, 1:] * 2 + D[1:, 1:] * 4 + D[1:, :-1] * 8
    T = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 0), (1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)], 9: [(2, 0)], 10: [(0, 1), (2, 3)], 11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)]}
    for y, x in np.argwhere((cod > 0) & (cod < 15)).tolist():
        ar = [(0, y, x), (1, y, x + 1), (0, y + 1, x), (1, y, x)]
        for a, b in T[int(cod[y, x])]: seg[ar[a]] = ar[b]
    def pt(k):
        o, y, x = k
        return [x + t(G[y, x], G[y, x + 1]) - 1, y - 1.] if o == 0 else [x - 1., y + t(G[y, x], G[y + 1, x]) - 1]
    out = []
    while seg:
        i, j = seg.popitem(); c = [i]; 
        while j != i and j in seg: c.append(j); j = seg.pop(j)
        if len(c) > 2: out.append(np.array([pt(k) for k in c]))
    return sorted(out, key=lambda c: -abs(area(c)))
def area(p): x, y = p[:, 0], p[:, 1]; return float((x * np.roll(y, -1) - y * np.roll(x, -1)).sum() / 2)
def passo_igual(p, n):
    q = np.vstack([p, p[:1]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; u = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1)
def dist(A, B, bloco=1500):
    """distância de cada ponto de A ao mais próximo de B"""
    return np.concatenate([np.sqrt(((A[i:i + bloco, None] - B[None]) ** 2).sum(-1).min(1)) for i in range(0, len(A), bloco)])
def circulo(p):
    m = p.mean(0); q = p - m; M = np.c_[2 * q, np.ones(len(q))]; s, *_ = np.linalg.lstsq(M, (q ** 2).sum(1), rcond=None); r2 = s[2] + s[0] ** 2 + s[1] ** 2
    return (m + s[:2], math.sqrt(r2)) if r2 > 0 else (m, 1e9)
def _reta(p): d = p[-1] - p[0]; L = math.hypot(*d) or 1e-9; return np.abs((p[:, 0] - p[0, 0]) * d[1] - (p[:, 1] - p[0, 1]) * d[0]) / L
def _arco(p):
    """arco que passa nas duas pontas: só o raio varia"""
    a, b = p[0], p[-1]; L = math.hypot(*(b - a))
    if L < 1e-9: return None
    c, r = circulo(p); n = np.array([-(b - a)[1], (b - a)[0]]) / L; m = (a + b) / 2; c = m + n * ((c - m) @ n); r = math.hypot(*(a - c)); return c, r, np.abs(np.hypot(*(p - c).T) - r)
def ajustar(p, tol):
    """Curva fechada -> peças: {'tipo':'reta',...} ou {'tipo':'arco',...}, cada uma a menos de tol do traço."""
    n = len(p); c, r = circulo(p); e = np.abs(np.hypot(*(p - c).T) - r)
    if e.max() <= tol: return [{"tipo": "circulo", "centro": c.tolist(), "raio": r}]
    k = max(2, n // 60); u = p - np.roll(p, k, 0); w = np.roll(p, -k, 0) - p; vir = np.abs(np.arctan2(u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0], (u * w).sum(1))); p = np.roll(p, -int(vir.argmax()), 0); q = np.vstack([p, p[:1]]); out = []
    i = 0
    while i < n:
        def ok(j):
            s = q[i:j + 1]
            if _reta(s).max() <= tol: return "reta"
            a = _arco(s); return a if a and a[2].max() <= tol and a[1] < 1e4 * tol else None
        lo, st = i + 1, 2
        while lo + st <= n and ok(lo + st): lo += st; st *= 2
        hi = min(lo + st, n)
        if ok(hi): lo = hi
        while hi - lo > 1: m = (lo + hi) // 2; lo, hi = (m, hi) if ok(m) else (lo, m)
        s = q[i:lo + 1]; t = ok(lo) or "reta"
        if t == "reta": out.append({"tipo": "reta", "de": s[0].tolist(), "ate": s[-1].tolist()})
        else:
            c, r, _ = t; a = np.unwrap(np.arctan2(s[:, 1] - c[1], s[:, 0] - c[0])); out.append({"tipo": "arco", "centro": c.tolist(), "raio": r, "de": s[0].tolist(), "ate": s[-1].tolist(), "angulo_inicio": math.degrees(a[0]), "angulo_fim": math.degrees(a[-1])})
        out[-1]["_p"] = s; i = lo
    # canto entre duas retas: vale o cruzamento das retas ajustadas, não o ponto do traço
    fit = [(s.mean(0), np.linalg.svd(s - s.mean(0))[2][0]) if q["tipo"] == "reta" and len(s := (q["_p"][1:-1] if len(q["_p"]) > 4 else q["_p"])) > 1 else None for q in out]
    for k in range(len(out)):
        a, b = fit[k - 1], fit[k]
        if len(out) > 2 and a and b:
            D = a[1][0] * b[1][1] - a[1][1] * b[1][0]
            if abs(D) > .1:
                w = b[0] - a[0]; x = a[0] + a[1] * ((w[0] * b[1][1] - w[1] * b[1][0]) / D)
                if np.hypot(*(x - out[k]["de"])) < 4 * tol: out[k - 1]["ate"] = out[k]["de"] = x.tolist()
    for q in out: q.pop("_p", None)
    return out
def dxf(ent):
    """ent: ('L', camada, x1, y1, x2, y2) | ('C', camada, x, y, r) | ('A', camada, x, y, r, inicio, fim) | ('P', camada, [[x, y]...]) | ('T', camada, x, y, altura, texto)"""
    o = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]; f = lambda v: f"{v:.5f}"
    for e in ent:
        t, c = e[0], e[1]
        if t == "L": o += ["0", "LINE", "8", c, "10", f(e[2]), "20", f(e[3]), "11", f(e[4]), "21", f(e[5])]
        elif t == "C": o += ["0", "CIRCLE", "8", c, "10", f(e[2]), "20", f(e[3]), "40", f(e[4])]
        elif t == "A": o += ["0", "ARC", "8", c, "10", f(e[2]), "20", f(e[3]), "40", f(e[4]), "50", f(e[5] % 360), "51", f(e[6] % 360)]
        elif t == "T": o += ["0", "TEXT", "8", c, "10", f(e[2]), "20", f(e[3]), "40", f(e[4]), "1", e[5]]
        else:
            o += ["0", "POLYLINE", "8", c, "66", "1", "70", "1"]
            for x, y in e[2]: o += ["0", "VERTEX", "8", c, "10", f(x), "20", f(y)]
            o += ["0", "SEQEND"]
    return "\n".join(o + ["0", "ENDSEC", "0", "EOF", ""])
def prisma(anel, z0, z1, furo=None):
    """Sólido fechado: contorno estrelado em volta da origem, com furo redondo opcional."""
    n = len(anel); a = np.asarray(anel, float); a = a if area(a) > 0 else a[::-1]; V, F = [], []
    if furo:
        g = np.arctan2(a[:, 1], a[:, 0]); b = np.c_[np.cos(g), np.sin(g)] * furo; V = np.vstack([np.c_[c, np.full(n, z)] for z in (z0, z1) for c in (a, b)]); i = np.arange(n); j = (i + 1) % n; A, B, C, D = 0, n, 2 * n, 3 * n; q = lambda *s: [np.stack([s[0], s[1], s[2]], 1), np.stack([s[0], s[2], s[3]], 1)]
        F = np.vstack(q(A + i, A + j, C + j, C + i) + q(B + j, B + i, D + i, D + j) + q(C + i, C + j, D + j, D + i) + q(A + j, A + i, B + i, B + j))
    else:
        V = np.vstack([np.c_[a, np.full(n, z0)], np.c_[a, np.full(n, z1)], [[0, 0, z0], [0, 0, z1]]]); i = np.arange(n); j = (i + 1) % n; F = np.vstack([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1), np.stack([j, i, np.full(n, 2 * n)], 1), np.stack([n + i, n + j, np.full(n, 2 * n + 1)], 1)])
    return V, F
