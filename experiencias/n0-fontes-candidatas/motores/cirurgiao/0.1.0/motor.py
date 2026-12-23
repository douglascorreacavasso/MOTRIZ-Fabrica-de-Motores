"""CIRURGIÃO: Megazord de robô: aprende o gesto mostrado, muda onde pega e onde solta, e desvia do que estiver no meio.
Montado com peças de: garra, mestre."""
import math
import numpy as np
from p_util import num, vetor, lista, arr
from p_garra import cena, pontas, alcancar, ligar_pontos, encurtar
from p_mestre import alinhar, tirar_ruins, generalizar
def seguir(c, q, X):
    """Acompanha o gesto ponto a ponto, usando a sobra de juntas para se afastar do que está perto."""
    Q = [q]; pior = 0.; n = len(q)
    for x in X:
        for it in range(25):
            P = pontas(c.e, np.vstack([q, q + 1e-5 * np.eye(n)]))[:, -1]; er = x - P[0]
            if it > 1 and np.linalg.norm(er) < 2e-4: break
            J = (P[1:] - P[0]).T / 1e-5; Ji = J.T @ np.linalg.inv(J @ J.T + 1e-5 * np.eye(3)); f = c.folga(np.vstack([q, q + 1e-4 * np.eye(n)])); g = (f[1:] - f[0]) / 1e-4 * max(0., .06 - f[0]) * 8 - .01 * (q - (c.lo + c.hi) / 2) / (c.hi - c.lo); q = np.clip(q + np.clip(Ji @ er + (np.eye(n) - Ji @ J) @ g, -.15, .15), c.lo, c.hi)
        pior = max(pior, float(np.linalg.norm(x - pontas(c.e, q)[0, -1]))); Q.append(q)
    return np.array(Q[1:]), pior
def calcular(e, p):
    """MESTRE aprende o gesto mostrado; GARRA diz se o braço bate; onde bate, só aquele pedaço é replanejado."""
    c = cena(e); D = [arr(x, "demonstracoes") for x in lista(e, "demonstracoes", 1, 50)]
    if any(x.shape[1] != 3 or len(x) < 3 for x in D): raise ValueError("cada demonstração é uma lista de pontos x, y, z em metros")
    T = num(p, "pontos", 10, 300, 40, True); X = alinhar(D, T); ok = tirar_ruins(X); Y = X[ok]; ini = np.array(vetor(e.get("pegar_em", Y[:, 0].mean(0).tolist()), "pegar_em", 3)); fim = np.array(vetor(e.get("levar_para", Y[:, -1].mean(0).tolist()), "levar_para", 3)); G, _ = generalizar(Y, ini, fim); rng = np.random.default_rng(num(p, "semente", 0, None, 0, True)); m = num(p, "margem_m", 0, .1, .005); q0 = np.radians(vetor(e.get("angulos_agora", [0] * len(c.e)), "angulos_agora", len(c.e))); desc = [int(i) for i in np.flatnonzero(~ok)]
    for nome, x in (("pegar_em", ini), ("levar_para", fim)):
        if np.linalg.norm(x) > c.alc: return {"conseguiu": False, "motivo": f"o braço não chega em '{nome}'", "demonstracoes_descartadas": desc}
    S = alcancar(c, ini, q0, rng, m)
    if not S: return {"conseguiu": False, "motivo": "não há pose livre para pegar", "demonstracoes_descartadas": desc}
    mel = None
    for s in S[:4]:
        Q, er = seguir(c, s, G); B = np.array([c.livre(a, b, m) for a, b in zip(Q, Q[1:])]); n = int((~B).sum()) + 100 * (er > .01)
        if mel is None or n < mel[0]: mel = (n, Q, er, B)
        if n == 0: break
    _, Q, er, B = mel; L = c.folga(Q) > m; i = 0; saida = [Q[0]]; des = []; T = len(Q)
    if not L[0]: return {"conseguiu": False, "motivo": "a pose de pegar encosta em algo", "demonstracoes_descartadas": desc}
    while i < T - 1:
        if B[i]: saida.append(Q[i + 1]); i += 1; continue
        J = [k for k in range(i + 2, T) if L[k] and (k == T - 1 or B[k])]; J = J[::max(1, len(J) // 5)][:5] + [T - 1]; r = None
        for j in J:  # tenta voltar ao gesto o quanto antes; se não der, volta mais adiante
            metas = ([Q[j]] if L[j] else []) + (alcancar(c, fim, saida[-1], rng, m) if j == T - 1 else [])
            if metas: r, _g = ligar_pontos(c, saida[-1], metas, rng, m, 700 if j < T - 1 else 3000)
            if r is not None: break
        if r is None: return {"conseguiu": False, "motivo": "há um obstáculo no gesto e não achei desvio", "demonstracoes_descartadas": desc}
        r = encurtar(c, r, rng, m, 120); R = []
        for a, b in zip(r, r[1:]): k = max(1, int(np.abs(b - a).max() / .12)); R += [a + (b - a) * u / k for u in range(1, k + 1)]
        des.append([i, j]); saida += R; i = j
    S = np.array(saida); F = min(float(c.folga(a + np.linspace(0, 1, 12)[:, None] * (b - a)).min()) for a, b in zip(S, S[1:])); P = pontas(c.e, S)[:, -1]; d = np.sqrt(((P[:, None] - G[None]) ** 2).sum(2)).min(1); cam = []; r0 = None
    if (np.abs(S[0] - q0) > 1e-6).any() and c.folga(q0)[0] > 0: r0, _g = ligar_pontos(c, q0, [S[0]], rng, min(m, c.folga(q0)[0] / 2)); r0 = encurtar(c, r0, rng, min(m, c.folga(q0)[0] / 2)) if r0 else None
    g = lambda q: [round(math.degrees(x), 3) for x in q]; return {"conseguiu": True, "aproximar_graus": [g(q) for q in r0] if r0 else None, "gesto_graus": [g(q) for q in S], "ponta_m": [[round(float(x), 5) for x in q] for q in P], "desvios": des, "menor_folga_m": round(F, 5), "longe_do_gesto_max_m": round(float(d.max()), 5), "erro_no_fim_m": round(float(np.linalg.norm(P[-1] - fim)), 5), "demonstracoes_descartadas": desc}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
