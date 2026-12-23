"""VIVEIRO: Megazord de vida: caça criaturas vivas e diferentes e entrega cada uma pronta para imprimir ou animar.
Montado com peças de: bioma, cardume."""
import numpy as np
from p_util import num
from p_bioma import viver, semear, julgar, relevo
from p_cardume import cobrir
AN = [(1.,), (.5, 1.), (1., .5), (1., 1 / 3)]
def nascer(x, n, passos):
    """Seis botões viram um bicho: raio, centro, largura, anéis, semente e enchimento."""
    R = 8 + 5 * x[0]; mu = .1 + .25 * x[1]; si = mu * (.09 + .09 * x[2]); an = AN[min(3, int(x[3] * 4))]; s = int(x[4] * 997); A = semear(n, R, np.random.default_rng(s), .3 + .7 * x[5]); A, ms, cs, _ = viver(A, R, mu, si, .1, passos, an); return A, julgar(A, ms, cs, passos, .1), dict(raio=round(float(R), 3), centro=round(float(mu), 5), largura=round(float(si), 6), aneis=[round(a, 4) for a in an], semente_do_corpo=s, cheio=round(float(.3 + .7 * x[5]), 4))
def calcular(e, p):
    """CARDUME procura bichos diferentes entre si no mundo do BIOMA: um para cada mistura de tamanho e velocidade."""
    quantos = num(e, "quantos", 1, 60, None, True); n = num(p, "tamanho", 40, 128, 64, True); passos = num(p, "passos", 40, 1000, 120, True); av = num(p, "avaliacoes", 60, 20000, 500, True); viu = [0, 0]
    def fun(X):
        v, m = [], []
        for x in X:
            A, j, _ = nascer(x, n, passos); viu[0] += 1; vivo = j["tipo"] in ("anda", "vivo no lugar"); viu[1] += vivo; v.append(j["estabilidade"] + (1 + j["junto"] if vivo else -.5 * (j["tipo"] == "morreu"))); m.append([np.log10(max(j["ocupacao"], 1e-4)), min(j["velocidade"], 1.99)] if vivo else [-2.5, 0.])
        return np.array(v), np.array(m)
    V, S, M, _ = cobrir(fun, np.zeros(6), np.ones(6), np.array([-2.5, 0.]), np.array([-.3, 2.]), num(p, "casas", 2, 20, 8, True), av, num(p, "semente", 0, None, 0, True)); o = []
    for i in np.argsort(-V):
        if not np.isfinite(V[i]) or V[i] < 1 or len(o) >= quantos: break
        A, j, g = nascer(S[i], n, 3 * passos)  # confirma: tem de continuar vivo três vezes mais tempo
        if j["tipo"] not in ("anda", "vivo no lugar"): continue
        d = dict(tipo=j["tipo"], velocidade=j["velocidade"], ocupacao=j["ocupacao"], estabilidade=j["estabilidade"], receita=g)
        if num(p, "altura_mm", 0, 500, 0): d["relevo_mm"] = relevo(A, num(p, "altura_mm", 0, 500, 0), num(p, "base_mm", 0, 100, 1.2))
        else: d["desenho"] = [[round(float(q), 2) for q in l] for l in A]
        o.append(d)
    return {"bichos": o, "encontrados": len(o), "testados": viu[0], "vivos_no_caminho_pct": round(100 * viu[1] / max(1, viu[0]), 1)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
