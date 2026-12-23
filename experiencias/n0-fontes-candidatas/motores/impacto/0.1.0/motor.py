"""IMPACTO: Simula coisas caindo, batendo, escorregando e empilhando, com atrito de verdade."""
import math
import numpy as np
from p_util import num, vetor, lista
class Corpo:
    def __init__(s, d, i):
        s.nome = str(d.get("nome", i + 1)); s.fixo = bool(d.get("fixo", False)); s.p = np.array(vetor(d.get("lugar"), "lugar", 2)); s.a = math.radians(num(d, "graus", -1e6, 1e6, 0)); s.v = np.array(vetor(d.get("velocidade", [0, 0]), "velocidade", 2)); s.w = math.radians(num(d, "giro_graus_s", -1e6, 1e6, 0)); s.mu = num(d, "atrito", 0, 10, .5); s.q = num(d, "quique", 0, 1, .1); de = num(d, "densidade", 1e-6, 1e6, 1000)
        if d.get("raio") is not None: s.r = num(d, "raio", 1e-4, 1e4); s.L = None; ar = math.pi * s.r ** 2; I = ar * s.r ** 2 / 2; s.R = s.r
        else:
            if d.get("tamanho") is not None: w, h = np.array(vetor(d["tamanho"], "tamanho", 2)) / 2; P = np.array([[-w, -h], [w, -h], [w, h], [-w, h]])
            else: P = np.array([vetor(x, "pontos", 2) for x in lista(d, "pontos", 3, 12)])
            x, y = P.T; c = x * np.roll(y, -1) - np.roll(x, -1) * y; ar = c.sum() / 2
            if ar < 0: P = P[::-1]; x, y = P.T; c = x * np.roll(y, -1) - np.roll(x, -1) * y; ar = -ar
            if ar < 1e-12: raise ValueError(f"'{s.nome}' tem área zero")
            g = np.array([((x + np.roll(x, -1)) * c).sum(), ((y + np.roll(y, -1)) * c).sum()]) / 6 / ar; P = P - g; s.p = s.p + (g if d.get("pontos") is not None else 0); q = np.roll(P, -1, 0) - P; q2 = np.roll(q, -1, 0)
            if (q[:, 0] * q2[:, 1] - q[:, 1] * q2[:, 0] < -1e-12).any(): raise ValueError(f"'{s.nome}' precisa ser um polígono sem reentrância; divida em pedaços")
            x, y = P.T; c = x * np.roll(y, -1) - np.roll(x, -1) * y; I = (c * (x * x + x * np.roll(x, -1) + np.roll(x, -1) ** 2 + y * y + y * np.roll(y, -1) + np.roll(y, -1) ** 2)).sum() / 12; s.L = P; s.r = 0.; e = np.roll(P, -1, 0) - P; s.n = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1)[:, None]; s.R = float(np.linalg.norm(P, axis=1).max())
        s.m = ar * de; s.im = 0. if s.fixo else 1 / s.m; s.iI = 0. if s.fixo or d.get("nao_gira") else 1 / (I * de); s.I = I * de
        if s.fixo: s.v[:] = 0; s.w = 0.
        s.at()
    def at(s): c, z = math.cos(s.a), math.sin(s.a); s.M = np.array([[c, z], [-z, c]]); s.P = None if s.L is None else s.L @ s.M + s.p; s.N = None if s.L is None else s.n @ s.M
def toque(A, B, mg):
    """Onde dois corpos se tocam: normal de A para B e até dois pontos, cada um com um nome que não muda."""
    if A.L is None and B.L is None: d = B.p - A.p; D = math.hypot(*d); n = d / D if D > 1e-12 else np.array([0, 1.]); f = D - A.r - B.r; return [(n, A.p + n * (A.r + f / 2), f, 0)] if f < mg else []
    if A.L is None: return [(-n, p, f, k) for n, p, f, k in toque(B, A, mg)]
    if B.L is None:
        s = ((B.p - A.P) * A.N).sum(1); i = int(s.argmax())
        if s[i] - B.r > mg: return []
        a, b = A.P[i], A.P[(i + 1) % len(A.P)]; e = b - a; t = (B.p - a) @ e / (e @ e)
        if s[i] > 0 and not 0 <= t <= 1: q = a if t < 0 else b; d = B.p - q; D = math.hypot(*d); n = d / max(D, 1e-12); f = D - B.r; return [(n, q, f, i)] if f < mg else []
        return [(A.N[i], B.p - A.N[i] * B.r, s[i] - B.r, i)]
    def sep(X, Y): S = (Y.P @ X.N.T).min(0) - (X.P * X.N).sum(1); i = int(S.argmax()); return S[i], i
    sa, ia = sep(A, B)
    if sa > mg: return []
    sb, ib = sep(B, A)
    if sb > mg: return []
    tr = sb > sa + 1e-4 * min(A.R, B.R); X, Y, i = (B, A, ib) if tr else (A, B, ia); n = X.N[i]; j = int((Y.N @ n).argmin()); s0, s1 = Y.P[j], Y.P[(j + 1) % len(Y.P)]; a, b = X.P[i], X.P[(i + 1) % len(X.P)]; t = (b - a) / np.linalg.norm(b - a); S = [s0, s1]
    for o, c in ((-(t @ a), -t), (t @ b, t)):
        q = []; d = [c @ x - (o if c is t else o) for x in S]
        if d[0] <= 0: q.append(S[0])
        if d[1] <= 0: q.append(S[1])
        if d[0] * d[1] < 0: q.insert(1 if d[0] <= 0 else 0, S[0] + (S[1] - S[0]) * d[0] / (d[0] - d[1]))
        if len(q) < 2: return []
        S = q[:2]
    return [((-n if tr else n), x - n * f / 2, f, (i, j, k, tr)) for k, x in enumerate(S) if (f := (x - a) @ n) < mg]
def acertar(K, com):
    for c in K:
        A, B, n, t, an, bn, at, bt, kn, kt, ln, lt, ali, bias, mu, _k = c; d = B.v - A.v; vt = d @ t + bt * B.w - at * A.w; q = min(max(lt - vt / kt, -mu * ln), mu * ln); J = q - lt; c[11] = q; A.v -= t * J * A.im; A.w -= at * J * A.iI; B.v += t * J * B.im; B.w += bt * J * B.iI; d = B.v - A.v; vn = d @ n + bn * B.w - an * A.w; q = max(ln - (vn - ali + (bias if not ali and (com or bias > 0) else 0)) / kn, 0.); J = q - ln; c[10] = q; A.v -= n * J * A.im; A.w -= an * J * A.iI; B.v += n * J * B.im; B.w += bn * J * B.iI
def simular(C, T, dt, g, voltas=12, sub=4, gravar=None, medir=None):
    """Contato com atrito por impulsos em sequência, guardando a força do passo anterior e com passos pequenos."""
    h = dt / sub; mem = {}; out = []; bat = []; k2 = 0; pares = [(i, j) for i in range(len(C)) for j in range(i + 1, len(C)) if C[i].im + C[j].im > 0]; vm = 2 * h * np.linalg.norm(g)
    for k in range(int(round(T / dt)) + 1):
        if gravar is None or k % gravar == 0: out.append((k * dt, [(c.p.copy(), c.a) for c in C]))
        if medir: medir(k * dt, C, mem, h)
        for _ in range(sub):
            for c in C:
                if c.im: c.v += g * h
            K = []; R = np.array([c.R for c in C]); P = np.array([c.p for c in C])
            for i, j in pares:
                A, B = C[i], C[j]; rr = R[i] + R[j] + .02
                if (A.fixo and A.L is not None and not B.fixo or B.fixo and B.L is not None) is False and ((P[i] - P[j]) ** 2).sum() > rr * rr: continue
                if ((P[i] - P[j]) ** 2).sum() > rr * rr: continue
                mg = .002 * min(A.R, B.R) + h * np.linalg.norm(A.v - B.v) * 1.5
                for n, p, f, idd in toque(A, B, mg):
                    ra, rb = p - A.p, p - B.p; t = np.array([-n[1], n[0]]); x = lambda r, u: r[0] * u[1] - r[1] * u[0]; an, bn, at, bt = x(ra, n), x(rb, n), x(ra, t), x(rb, t); kn = A.im + B.im + an * an * A.iI + bn * bn * B.iI; kt = A.im + B.im + at * at * A.iI + bt * bt * B.iI; vr = (B.v - A.v) @ n + bn * B.w - an * A.w; key = (i, j, idd); l = mem.get(key, [0., 0.]); novo = key not in mem; e = max(A.q, B.q); ali = -e * vr if vr < -max(vm, .05) and f < -vr * h * 1.5 + 1e-6 else 0.
                    if novo and vr < -.2: bat.append((k * dt, A.nome, B.nome, -vr / kn, p.copy()))
                    bias = f / h if f > 0 else max(.15 / h * min(f + .002 * min(A.R, B.R), 0), -2.); c = [A, B, n, t, an, bn, at, bt, kn, kt, l[0], l[1], ali, bias, math.sqrt(A.mu * B.mu), key]; K.append(c)
            for A, B, n, t, an, bn, at, bt, _a, _b, ln, lt, *_c in K: J = n * ln + t * lt; A.v -= J * A.im; A.w -= (an * ln + at * lt) * A.iI; B.v += J * B.im; B.w += (bn * ln + bt * lt) * B.iI  # recomeça da força do passo anterior
            for it in range(voltas): acertar(K, True)
            for c in C:
                if c.im: c.p += c.v * h; c.a += c.w * h; c.at()
            acertar(K, False); acertar(K, False)  # tira a velocidade que só servia para desgrudar
            mem = {c[15]: [c[10], c[11]] for c in K}
    return out, bat, mem, h
def calcular(e, p):
    C = [Corpo(d, i) for i, d in enumerate(lista(e, "corpos", 1, 60))]; T = num(e, "segundos", .01, 60, 2); dt = num(p, "passo_s", .001, .05, 1 / 60); g = np.array(vetor(p.get("gravidade", [0, -9.80665]), "gravidade", 2))
    if len({c.nome for c in C}) != len(C): raise ValueError("há dois corpos com o mesmo nome")
    if T / dt * len(C) > 40000: raise ValueError("conta longa demais; diminua o tempo ou os corpos")
    n = max(1, int(T / dt / num(p, "quadros", 1, 600, 30, True))); o, b, mem, h = simular(C, T, dt, g, num(p, "voltas", 1, 100, 12, True), 4, n); F = {}
    for (i, j, _), l in mem.items():
        for k in (i, j): F[C[k].nome] = F.get(C[k].nome, 0) + l[0] / h
    return {"fim": [{"nome": c.nome, "lugar": [round(float(x), 5) for x in c.p], "graus": round(math.degrees(c.a), 3), "velocidade": round(float(np.hypot(*c.v)), 4), "parado": bool(np.hypot(*c.v) < .02 and abs(c.w) < .05)} for c in C], "tudo_parado": bool(all(np.hypot(*c.v) < .02 and abs(c.w) < .05 for c in C)), "quadros": [{"t": round(t, 4), "corpos": [[round(float(q[0]), 4), round(float(q[1]), 4), round(math.degrees(a), 2)] for q, a in s]} for t, s in o], "batidas": [{"t": round(t, 3), "entre": [x, y], "forca_do_tranco_N_s": round(float(i), 4)} for t, x, y, i, _ in b[:200]], "aperto_final_N": {k: round(float(v), 3) for k, v in F.items()}}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
