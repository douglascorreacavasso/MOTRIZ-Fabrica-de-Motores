"""AVATAR: Megazord de personagem: acha o caminho no cenário e anda por ele com o pé preso no chão.
Montado com peças de: senda, coreografo."""
import math
import numpy as np
from p_util import num, vetor
from p_senda import caminho, malha
from p_coreografo import mundo, dois_ossos, enxugar, qm, entre
def corpo(alt):
    """Boneco de 12 juntas proporcional à altura: quadril, tronco, cabeça, braços e pernas."""
    p = alt * .245; n = ["quadril", "tronco", "cabeca", "coxa_e", "canela_e", "pe_e", "coxa_d", "canela_d", "pe_d", "braco_e", "braco_d"]; pai = [-1, 0, 1, 0, 3, 4, 0, 6, 7, 1, 1]; o = [[0, 0, 0], [0, 0, .1 * alt], [0, 0, .28 * alt], [0, .055 * alt, 0], [0, 0, -p], [0, 0, -p], [0, -.055 * alt, 0], [0, 0, -p], [0, 0, -p], [0, .11 * alt, .2 * alt], [0, -.11 * alt, .2 * alt]]; return n, pai, np.array(o, float), 2 * p
def suave(W, passo):
    """Arredonda as quinas da rota sem sair muito dela."""
    P = []
    for a, b in zip(W, W[1:]): n = max(1, int(np.linalg.norm(b - a) / passo)); P += [a + (b - a) * i / n for i in range(n)]
    return np.array(P + [W[-1]])
def andar(P, alt, vel, fps):
    n, pai, osso, perna = corpo(alt); D = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = max(2, int(D[-1] / vel * fps) + 1); pas = .42 * alt * min(1.3, .55 + .33 * vel); s = np.linspace(0, D[-1], T); em = lambda q: np.stack([np.interp(q, D, P[:, i]) for i in range(3)], -1); N = max(1, int(round(D[-1] / pas))); pas = D[-1] / N; dr = em(np.minimum(s + .25, D[-1])) - em(np.maximum(s - .25, 0)); yaw = np.unwrap(np.arctan2(dr[:, 1], dr[:, 0])); R = np.zeros((T, len(pai), 4)); R[..., 0] = 1; raiz = em(s); esq = np.zeros(T, bool); alv = np.zeros((T, 2, 3)); sol = np.zeros((T, 2), bool); yw = lambda q: np.interp(q, s, yaw)
    for pe in (0, 1):  # cada pé fica parado num ponto do chão e voa até o próximo
        lado = .055 * alt * (1 if pe == 0 else -1); c = [k * pas for k in range(N + 1) if k % 2 == pe]; c = sorted(set([0.] + c + [D[-1]])); pos = [em(np.array(q)) + lado * np.array([-math.sin(yw(q)), math.cos(yw(q)), 0]) for q in c]
        for t, q in enumerate(s):
            i = 1  # apoia 60% do ciclo; voa nos outros 40%, sempre com o corpo no meio dos dois pés
            while i < len(c) - 1 and q > c[i] + .3 * (c[i + 1] - c[i]): i += 1
            g = c[i] - c[i - 1]; fr = float(np.clip((q - c[i - 1] - .3 * g) / (.4 * g), 0, 1)); u = fr * fr * (3 - 2 * fr); alv[t, pe] = pos[i - 1] + (pos[i] - pos[i - 1]) * u; sol[t, pe] = fr <= 0 or fr >= 1
            if not sol[t, pe]: alv[t, pe, 2] += .05 * alt * math.sin(math.pi * u)
    zc = raiz[:, 2].copy(); raiz[:, 2] = np.minimum(zc, alv[:, :, 2].min(1) + .06 * alt) + perna * .94
    for t in range(T):
        # quadril desce o que for preciso para os dois pés alcançarem
        d = max(np.linalg.norm(alv[t, i, :2] - (raiz[t, :2] + (.055 * alt * (1 - 2 * i)) * np.array([-math.sin(yaw[t]), math.cos(yaw[t])]))) for i in (0, 1)); raiz[t, 2] = min(raiz[t, 2], min(alv[t, i, 2] + math.sqrt(max((perna * .999) ** 2 - d * d, (.4 * perna) ** 2)) for i in (0, 1)))
    ker = np.ones(5) / 5; m2 = raiz[:, 2].copy()
    if T > 10: m2 = np.minimum(np.convolve(np.pad(m2, 2, mode="edge"), ker, "valid"), m2)
    raiz[:, 2] = m2; pior = 0.
    for t in range(T):
        R[t, 0] = [math.cos(yaw[t] / 2), 0, 0, math.sin(yaw[t] / 2)]; f = np.array([math.cos(yaw[t]), math.sin(yaw[t]), 0]); w = math.pi * s[t] / pas; a = .45 * math.sin(w); R[t, 9] = [math.cos(a / 2), 0, math.sin(a / 2), 0]; R[t, 10] = [math.cos(a / 2), 0, -math.sin(a / 2), 0]
        for i, j in enumerate((5, 8)): Pw, Q = mundo(pai, osso, R[t:t + 1], raiz[t]); R[t], _ = dois_ossos(pai, osso, R[t], Pw[0], Q[0], j, alv[t, i], f)
        Pw, Q = mundo(pai, osso, R[t:t + 1], raiz[t]); pior = max(pior, float(np.linalg.norm(Pw[0, 5] - alv[t, 0])), float(np.linalg.norm(Pw[0, 8] - alv[t, 1])))
    return n, pai, osso, R, raiz, alv, sol, pior
def calcular(e, p):
    """SENDA acha por onde passar; COREOGRAFO faz as pernas andarem com o pé preso no chão e enxuga as chaves."""
    V, F = malha(e); alt = num(p, "altura_m", .1, 20, 1.7); vel = num(p, "velocidade_m_s", .1, 10, 1.3); fps = num(p, "quadros_por_s", 5, 60, 24, True); r, W, _ = caminho(V, F, np.array(vetor(e.get("inicio"), "inicio", 3)), np.array(vetor(e.get("fim"), "fim", 3)), num(p, "casa_m", .02, 10, .2), num(p, "raio_m", 0, 10, .3), alt * 1.05, num(p, "degrau_m", 0, 5, .3))
    if W is None: return dict(chegou=False, motivo=r["motivo"])
    if len(W) < 2: return dict(chegou=True, motivo="já está no lugar", rota=r["pontos"])
    if r["comprimento_m"] / vel * fps > 3000: raise ValueError("rota longa demais; faça em partes")
    n, pai, osso, R, raiz, alv, sol, pior = andar(suave(np.array(W), .1), alt, vel, fps); tol = num(p, "erro_max_m", 1e-4, 1, .01); tot, K, er, _ = enxugar(pai, osso, R, tol); des = 0.
    for i in (0, 1): d = np.linalg.norm(np.diff(alv[:, i], axis=0), axis=1); des = max(des, float(d[sol[1:, i] & sol[:-1, i]].max(initial=0)))
    return {"chegou": True, "rota": r["pontos"], "comprimento_m": r["comprimento_m"], "duracao_s": round((len(R) - 1) / fps, 3), "quadros": len(R), "esqueleto": [{"nome": a, "pai": int(b), "osso": [round(float(x), 5) for x in c]} for a, b, c in zip(n, pai, osso)], "raiz_m": [[round(float(x), 4) for x in q] for q in raiz], "chaves": [[[int(k)] + [round(float(v), 5) for v in R[k, j]] for k in K[j]] for j in range(len(pai))], "encolheu_vezes": round(len(R) * len(pai) / tot, 2), "erro_do_enxugar_m": round(er, 5), "pe_fora_do_alvo_m": round(pior, 6), "pe_escorrega_m": round(des, 6)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
