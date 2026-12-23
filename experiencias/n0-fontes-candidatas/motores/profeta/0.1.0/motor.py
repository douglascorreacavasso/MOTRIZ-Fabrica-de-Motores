"""PROFETA: Megazord de controle: aprende a máquina, planeja, e percebe quando ela mudou para esquecer o que não vale mais.
Montado com peças de: pressagio, vigilia."""
import numpy as np
from p_util import num, vetor, arr
from p_pressagio import Mundo, planejar
from p_vigilia import Adwin
def surpresa(S, A, N, lote=60):
    """Erro de prever cada linha só com o que veio antes, sem espiar o futuro."""
    n = len(S); r = np.full(n, np.nan)
    for i in range(lote, n, lote): a = max(0, i - 600); m = Mundo(S[a:i], A[a:i], N[a:i], n=2, traços=60); j = slice(i, min(n, i + lote)); r[j] = np.sqrt((((m.passo(S[j], A[j])[0] - N[j]) / m.sd) ** 2).mean(1))
    return r
def virada(S, A, N):
    """Procura o dia em que a máquina mudou: onde um modelo só explica pior do que dois."""
    r = surpresa(S, A, N); v = np.flatnonzero(np.isfinite(r)); ad = Adwin(.002); c = None; m, s = np.median(r[v]), np.percentile(r[v], 75) - np.percentile(r[v], 25) + 1e-9
    for i in v:
        if ad.por(float(np.clip((r[i] - m) / s, -8, 8))) and i > 150:
            t = i + 1 - ad.tam(); f = np.arange(max(150, t - 60), min(len(S) - 60, t + 61), 5)
            if len(f):
                q = min(f, key=lambda q: sum(resto(S[a:b], A[a:b], N[a:b]) for a, b in ((max(0, q - 300), q), (q, min(len(S), q + 300))))); a, b = max(0, q - 300), min(len(S), q + 300); k = a + int(.7 * (q - a)); m0 = Mundo(S[a:k], A[a:k], N[a:k], n=2, traços=60); er = lambda i, j: float(np.median(((m0.passo(S[i:j], A[i:j])[0] - N[i:j]) ** 2 / m0.sd ** 2).mean(1)) ** .5)
                if er(q, b) > max(2 * er(k, q), .2): c = q  # só vale se a experiência de antes passa a errar o dobro, e mais de 20% do movimento
    return (None if c is None else int(c)), r
def resto(S, A, N): X = np.c_[np.ones(len(S)), S, A]; D = (N - S) / ((N - S).std(0) + 1e-9); w = np.linalg.solve(X.T @ X + 1e-6 * np.eye(X.shape[1]), X.T @ D); return float(((D - X @ w) ** 2).sum()) * float(((N - S).std(0) ** 2).mean())
def calcular(e, p):
    """PRESSAGIO aprende a máquina e planeja; VIGILIA percebe que ela mudou e joga fora a experiência que não vale mais."""
    S, A, N = arr(e.get("estados"), "estados"), arr(e.get("acoes"), "acoes"), arr(e.get("proximos"), "proximos")
    if not len(S) == len(A) == len(N) or S.shape != N.shape or not 120 <= len(S) <= 6000 or S.shape[1] > 12: raise ValueError("preciso de 120 a 6000 linhas iguais em 'estados', 'acoes' e 'proximos', com até 12 medidas")
    d = S.shape[1]; ag, al, pe = (np.array(vetor(e.get(k, [1.] * d if k == "peso" else None), k, d)) for k in ("agora", "alvo", "peso")); lo, hi = A.min(0), A.max(0)
    if (hi <= lo).all(): raise ValueError("as ações do histórico nunca mudam")
    c, r = virada(S, A, N); a = c or 0; sem = num(p, "semente", 0, None, 0, True); m = Mundo(S[a:], A[a:], N[a:], sem=sem); H = num(p, "passos_a_frente", 1, 60, 15, True); cu, pl = planejar(m, ag, al, pe, lo, hi, H, num(p, "custo_da_acao", 0, 100, .001), num(p, "medo_do_desconhecido", 0, 1000, 1.), sem); s = ag[None]; cam = []; du = 0.
    for u in pl: s, q = m.passo(s, u[None]); cam.append([round(float(x), 5) for x in s[0]]); du = max(du, float(q[0]))
    return {"proxima_acao": [round(float(x), 5) for x in pl[0]], "plano": [[round(float(x), 5) for x in u] for u in pl], "futuro_imaginado": cam, "a_maquina_mudou": c is not None, "mudou_na_linha": c, "linhas_que_valem": len(S) - a, "erro_do_modelo": round(m.erro, 4), "duvida": round(du, 4), "pode_confiar": bool(du < .5 and m.erro < .5 and len(S) - a >= 60)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
