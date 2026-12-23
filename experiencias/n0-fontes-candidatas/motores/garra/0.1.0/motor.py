"""GARRA: Leva a ponta do braço até o alvo sem bater em nada, por um caminho curto."""
import math
import numpy as np
from p_util import num, vetor, lista
EIX = {"x": 0, "y": 1, "z": 2}
def pontas(elos, Q):
    """Posição de cada junta e da ponta, para muitas poses de uma vez."""
    Q = np.atleast_2d(Q); n = len(Q); R = np.tile(np.eye(3), (n, 1, 1)); P = np.zeros((n, 3)); out = [P]
    for j, (ax, d, _, _) in enumerate(elos):
        c, s = np.cos(Q[:, j]), np.sin(Q[:, j]); G = np.zeros((n, 3, 3)); a, b = [(1, 2), (2, 0), (0, 1)][ax]; G[:, ax, ax] = 1; G[:, a, a] = c; G[:, b, b] = c; G[:, a, b] = -s; G[:, b, a] = s; R = R @ G; P = P + R @ d; out.append(P)
    return np.stack(out, 1)
def _seg(p1, q1, p2, q2):
    """Distância entre segmentos (vetorizado)."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2; a = (d1 * d1).sum(-1) + 1e-12; e = (d2 * d2).sum(-1) + 1e-12; b = (d1 * d2).sum(-1); c = (d1 * r).sum(-1); f = (d2 * r).sum(-1); den = a * e - b * b
    s = np.where(den > 1e-9 * a * e, np.clip((b * f - c * e) / np.where(den == 0, 1, den), 0, 1), 0); t = (b * s + f) / e; t2 = np.clip(t, 0, 1); s = np.where(t2 != t, np.clip((b * t2 - c) / a, 0, 1), s); return np.linalg.norm(p1 + s[..., None] * d1 - p2 - t2[..., None] * d2, axis=-1)
class Cena:
    def __init__(s, elos, raio, esf, cxs, chao):
        s.e, s.r, s.esf, s.cx, s.ch = elos, raio, esf, cxs, chao; s.lo = np.array([x[2] for x in elos]); s.hi = np.array([x[3] for x in elos]); s.alc = sum(np.linalg.norm(x[1]) for x in elos)
        s.pares = [(i, j) for i in range(len(elos)) for j in range(i + 2, len(elos)) if np.linalg.norm(elos[i][1]) > 1e-9 and np.linalg.norm(elos[j][1]) > 1e-9 and any(np.linalg.norm(elos[k][1]) > 1e-9 for k in range(i + 1, j))]
    def folga(s, Q):
        P = pontas(s.e, Q); A, B = P[:, :-1], P[:, 1:]; f = np.full(len(P), 9.)
        for c, r in s.esf:
            d = B - A; t = np.clip(((c - A) * d).sum(-1) / ((d * d).sum(-1) + 1e-12), 0, 1); f = np.minimum(f, (np.linalg.norm(A + t[..., None] * d - c, axis=-1) - r - s.r).min(1))
        if s.cx:
            t = np.linspace(0, 1, 9)[:, None]; M = A[:, :, None] + t * (B - A)[:, :, None]; meio = np.linalg.norm(B - A, axis=-1) / 16
            for c, h in s.cx: q = np.abs(M - c) - h; d = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0); f = np.minimum(f, (d.min(2) - s.r - meio).min(1))
        if s.ch is not None and len(s.e) > 1: f = np.minimum(f, P[:, 2:, 2].min(1) - s.ch - s.r)
        for i, j in s.pares: f = np.minimum(f, _seg(P[:, i], P[:, i + 1], P[:, j], P[:, j + 1]) - 2 * s.r)
        return f
    def livre(s, a, b, m):
        """Verificação contínua: nenhum ponto do braço anda mais que a folga entre duas poses testadas."""
        L = float(np.abs(b - a).sum()) * s.alc; n = max(2, int(math.ceil(L / .01)) + 1); Q = a + np.linspace(0, 1, n)[:, None] * (b - a); return bool((s.folga(Q) > m + L / (n - 1) / 2).all())
def alcancar(c, alvo, q0, rng, m, tent=30):
    sol = []
    for k in range(tent):
        q = q0.copy() if k == 0 else rng.uniform(c.lo, c.hi); lam = 1e-2
        for _ in range(80):
            P = pontas(c.e, np.vstack([q, q + 1e-6 * np.eye(len(q))]))[:, -1]; er = alvo - P[0]
            if np.linalg.norm(er) < 1e-5: break
            J = (P[1:] - P[0]).T / 1e-6; q = np.clip(q + np.clip(J.T @ np.linalg.solve(J @ J.T + lam ** 2 * np.eye(3), er), -.4, .4), c.lo, c.hi)
        if np.linalg.norm(alvo - pontas(c.e, q)[0, -1]) < 1e-3 and c.folga(q)[0] > m: sol.append(q)
        if len(sol) >= 6: break
    return sorted(sol, key=lambda q: np.abs(q - q0).sum())
def ligar_pontos(c, a, metas, rng, m, voltas=3000, passo=.35):
    """RRT-Connect: duas árvores crescem uma em direção à outra."""
    for g in metas:
        if c.livre(a, g, m): return [a, g], g
    Ta, Tb = [(a, -1)], [(g, -1) for g in metas]; troca = False
    def perto(T, q): X = np.array([t[0] for t in T]); return int(np.argmin(((X - q) ** 2).sum(1)))
    def crescer(T, q):
        i = perto(T, q); d = q - T[i][0]; L = np.linalg.norm(d); n = q if L <= passo else T[i][0] + d / L * passo
        if c.livre(T[i][0], n, m): T.append((n, i)); return n, L <= passo
        return None, False
    def volta(T, i):
        r = []
        while i >= 0: r.append(T[i][0]); i = T[i][1]
        return r
    for _ in range(voltas):
        n, _k = crescer(Ta, rng.uniform(c.lo, c.hi))
        if n is not None:
            while True:
                x, ch = crescer(Tb, n)
                if x is None: break
                if ch: r = volta(Ta, len(Ta) - 1)[::-1] + volta(Tb, len(Tb) - 1)[1:]; r = r[::-1] if troca else r; return r, r[-1]
        Ta, Tb = Tb, Ta; troca = not troca
    return None, None
def encurtar(c, r, rng, m, voltas=200):
    r = [np.array(x) for x in r]
    for _ in range(voltas):
        if len(r) < 3: break
        D = [0] + list(np.cumsum([np.linalg.norm(b - a) for a, b in zip(r, r[1:])])); s, t = sorted(rng.uniform(0, D[-1], 2)); i = max(0, np.searchsorted(D, s) - 1); j = max(0, np.searchsorted(D, t) - 1)
        if i == j: continue
        pa = r[i] + (r[i + 1] - r[i]) * (s - D[i]) / (D[i + 1] - D[i] + 1e-12); pb = r[j] + (r[j + 1] - r[j]) * (t - D[j]) / (D[j + 1] - D[j] + 1e-12)
        if c.livre(pa, pb, m): r = r[:i + 1] + [pa, pb] + r[j + 1:]
    return [x for k, x in enumerate(r) if k == 0 or np.linalg.norm(x - r[k - 1]) > 1e-6]
def cena(e):
    el = [];
    for x in lista(e, "elos", 1, 9):
        if x.get("eixo") not in EIX: raise ValueError("eixo de cada junta: x, y ou z")
        el.append((EIX[x["eixo"]], np.array(vetor(x["ate_o_proximo"], "ate_o_proximo", 3)), math.radians(num(x, "min", -360, 360, -180)), math.radians(num(x, "max", -360, 360, 180))))
    ob = e.get("obstaculos", []); esf = [(np.array(vetor(o["centro"], "centro", 3)), num(o, "raio", 0, 100)) for o in ob if "raio" in o]; cx = [(np.array(vetor(o["centro"], "centro", 3)), np.array(vetor(o["tamanho"], "tamanho", 3)) / 2) for o in ob if "tamanho" in o]
    if len(esf) + len(cx) != len(ob): raise ValueError("cada obstáculo precisa de centro e raio, ou centro e tamanho")
    return Cena(el, num(e, "raio_do_braco", 0, 1, .02), esf, cx, e.get("chao_z"))
def planejar(c, q0, alvo, sem=0, m=.005, vel=1.5, ace=4.):
    rng = np.random.default_rng(sem)
    if c.folga(q0)[0] <= 0: return {"conseguiu": False, "motivo": "o braço já começa encostado em algo"}
    if np.linalg.norm(alvo) > c.alc + 1e-9: return {"conseguiu": False, "motivo": "longe demais: o braço não chega"}
    G = alcancar(c, alvo, q0, rng, m)
    if not G: return {"conseguiu": False, "motivo": "não achei uma pose que chegue no alvo sem bater"}
    m0 = min(m, c.folga(q0)[0] * .5); r, _ = ligar_pontos(c, q0, G, rng, m0)
    if r is None: return {"conseguiu": False, "motivo": "há pose no alvo, mas não achei caminho livre até ela"}
    bruto = sum(np.linalg.norm(b - a) for a, b in zip(r, r[1:])); r = encurtar(c, r, rng, m0); t = 0.; T = [0.]
    for a, b in zip(r, r[1:]): L = float(np.abs(b - a).max()); t += L / vel + vel / ace if L > vel ** 2 / ace else 2 * math.sqrt(L / ace); T.append(t)
    F = min(float(c.folga(a + np.linspace(0, 1, 60)[:, None] * (b - a)).min()) for a, b in zip(r, r[1:])) if len(r) > 1 else float(c.folga(q0)[0]); fim = pontas(c.e, r[-1])[0, -1]
    return {"conseguiu": True, "caminho_graus": [[round(math.degrees(x), 3) for x in q] for q in r], "tempos_s": [round(x, 3) for x in T], "menor_folga_m": round(F, 5), "ponta_m": [round(float(x), 5) for x in fim], "giro_total_rad": round(float(sum(np.linalg.norm(b - a) for a, b in zip(r, r[1:]))), 4), "giro_antes_de_encurtar_rad": round(float(bruto), 4)}
def calcular(e, p):
    c = cena(e); n = len(c.e); q0 = np.radians(vetor(e.get("angulos_agora", [0] * n), "angulos_agora", n))
    if (q0 < c.lo - 1e-9).any() or (q0 > c.hi + 1e-9).any(): raise ValueError("'angulos_agora' está fora do limite das juntas")
    return planejar(c, q0, np.array(vetor(e.get("alvo"), "alvo", 3)), num(p, "semente", 0, None, 0, True), num(p, "margem_m", 0, .2, .005), num(p, "velocidade_rad_s", .01, 20, 1.5), num(p, "aceleracao_rad_s2", .01, 100, 4.))

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
