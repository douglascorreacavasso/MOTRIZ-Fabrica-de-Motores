"""PRESSÁGIO: Aprende como uma máquina reage, imagina o futuro e escolhe a próxima ação."""
import numpy as np
from p_util import num, vetor, lista, arr
def symlog(x): return np.sign(x) * np.log1p(np.abs(x))
def symexp(x): return np.sign(x) * np.expm1(np.minimum(np.abs(x), 20))
class Mundo:
    """Vários modelos treinados em sorteios diferentes do histórico. Onde discordam, ninguém sabe."""
    def __init__(s, S, A, N, n=5, traços=160, sem=0):
        rng = np.random.default_rng(sem); X = np.c_[S, A]; s.mx, s.sx = X.mean(0), X.std(0) + 1e-6; D = N - S; s.sd = D.std(0) + 1e-6; Z = (X - s.mx) / s.sx; s.d = S.shape[1]; s.W = []; s.F = []; k = len(X)
        for i in range(n):
            W = rng.standard_normal((Z.shape[1], traços)) * .7; b = rng.uniform(0, 2 * np.pi, traços); s.F.append((W, b)); P = s.fi(Z, i); q = rng.integers(0, k, k); fora = np.setdiff1d(np.arange(k), q); mel = None
            for r in (1e-4, 1e-2, 1, 30):
                R = r * np.eye(P.shape[1]); R[:Z.shape[1] + 1, :Z.shape[1] + 1] *= .01; w = np.linalg.solve(P[q].T @ P[q] + R, P[q].T @ (D[q] / s.sd)); er = np.mean((P[fora] @ w - D[fora] / s.sd) ** 2)
                if mel is None or er < mel[0]: mel = (er, w)
            s.W.append(mel[1])
        s.erro = float(np.sqrt(np.mean([np.mean((s.fi(Z, i) @ s.W[i] - D / s.sd) ** 2) for i in range(n)])))
    def fi(s, Z, i): W, b = s.F[i]; return np.c_[np.ones(len(Z)), Z, np.cos(Z @ W + b)]
    def passo(s, S, A):
        Z = np.clip((np.c_[S, A] - s.mx) / s.sx, -6, 6); Q = np.stack([s.fi(Z, i) @ w for i, w in enumerate(s.W)]); return S + Q.mean(0) * s.sd, Q.std(0).mean(1)
def planejar(m, s0, alvo, peso, lo, hi, H, custo_a, medo, sem=0, pop=300, voltas=6, ini=None):
    """Imagina centenas de futuros, fica com os melhores e refina (entropia cruzada). Futuro em que os modelos discordam paga multa."""
    rng = np.random.default_rng(sem); k = len(lo); mu = np.tile((lo + hi) / 2, (H, 1)) if ini is None else ini.copy(); sd = np.tile((hi - lo) / 2, (H, 1)); mel = (np.inf, None)
    for v in range(voltas):
        A = np.clip(mu + sd * rng.standard_normal((pop, H, k)), lo, hi); A[0] = np.clip(mu, lo, hi); S = np.tile(s0, (pop, 1)); C = np.zeros(pop)
        for h in range(H): S, du = m.passo(S, A[:, h]); C += symlog(((S - alvo) ** 2 * peso)).sum(1) * (3 if h >= H * .7 else 1) + custo_a * (A[:, h] ** 2).sum(1) + medo * du
        o = np.argsort(C)[:pop // 10]; mu = A[o].mean(0); sd = A[o].std(0) + 1e-3 * (hi - lo)
        if C[o[0]] < mel[0]: mel = (float(C[o[0]]), A[o[0]].copy())
    return mel
def calcular(e, p):
    S, A, N = arr(e.get("estados"), "estados"), arr(e.get("acoes"), "acoes"), arr(e.get("proximos"), "proximos")
    if not len(S) == len(A) == len(N) or S.shape != N.shape: raise ValueError("'estados', 'acoes' e 'proximos' precisam ter o mesmo número de linhas")
    if len(S) < 30 or len(S) > 20000 or S.shape[1] > 20: raise ValueError("preciso de 30 a 20000 linhas e até 20 medidas por estado")
    ag = np.array(vetor(e.get("agora"), "agora", S.shape[1])); al = np.array(vetor(e.get("alvo"), "alvo", S.shape[1])); pe = np.array(vetor(e.get("peso", [1] * S.shape[1]), "peso", S.shape[1])); sem = num(p, "semente", 0, None, 0, True); lo, hi = A.min(0), A.max(0)
    if (hi <= lo).all(): raise ValueError("as ações do histórico nunca mudam: não dá para aprender o efeito delas")
    m = Mundo(S, A, N, sem=sem); H = num(p, "passos_a_frente", 1, 60, 15, True); c, pl = planejar(m, ag, al, pe, lo, hi, H, num(p, "custo_da_acao", 0, 100, .001), num(p, "medo_do_desconhecido", 0, 1000, 1.), sem); s = ag[None]; cam = []; du = []
    for a in pl: s, d = m.passo(s, a[None]); cam.append([round(float(x), 5) for x in s[0]]); du.append(float(d[0]))
    est = float(np.max(du)); return {"proxima_acao": [round(float(x), 5) for x in pl[0]], "plano": [[round(float(x), 5) for x in a] for a in pl], "futuro_imaginado": cam, "duvida": round(est, 4), "pode_confiar": bool(est < .5 and m.erro < .5), "erro_do_modelo": round(m.erro, 4)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
