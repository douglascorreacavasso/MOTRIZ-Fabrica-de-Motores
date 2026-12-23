"""ARENA: Megazord de estudo da bolsa: divide, percebe a virada do mercado e desconta quanto custa trocar.
Montado com peças de: lastro, vigilia, pregoeiro."""
import numpy as np
from p_util import num, arr
from p_lastro import encolher, MET, medir
from p_vigilia import Adwin
from p_pregoeiro import simular
def custo_real(tam, sem, mercados=6):
    """Quanto se perde só por executar, medido no mercado de mentira (em fração do preço)."""
    o = []
    for k in range(mercados):
        cfg = dict(preco=2000, passos=60, agito=.6, volta=.01, movimento=4, atraso=1); _, M, me, *_ = simular(cfg, [dict(quando=30, lado="compra", quantidade=int(tam))], np.random.default_rng([sem, k])); _, M0, *_ = simular(cfg, [], np.random.default_rng([sem, k])); q = sum(m["quantidade"] for m in me); o.append((sum(m["preco"] * m["quantidade"] for m in me) / q - M0[29]) / M0[29] if q else .01)
    return max(float(np.mean(o)), 1e-5)
def andar(R, met, jan, passo, custo, vigia, teto):
    """Decide só com o passado. Se a agitação do mercado mudou de vez, esquece o histórico velho e refaz na hora."""
    n, k = R.shape; w = None; out = []; cor = []; ini = 0; ad = Adwin(.01); prox = jan; giro = 0.; esc = np.log(np.abs(R[:jan]).mean(1) + 1e-9); m0, s0 = esc.mean(), esc.std() + 1e-9
    for t in range(jan): ad.por(float(np.clip((esc[t] - m0) / s0, -5, 5)))
    for t in range(jan, n):
        if t >= prox: a = max(ini, t - jan); a = min(a, t - max(20, k + 2)); nw = MET[met](encolher(R[a:t])[0], teto); g = float(np.abs(nw - (w if w is not None else 0)).sum()); w = nw; giro += g; prox = t + passo
        else: g = 0.
        out.append(float(w @ R[t]) - g * custo); w = w * (1 + R[t]); w /= w.sum(); z = float(np.clip((np.log(np.abs(R[t]).mean() + 1e-9) - m0) / s0, -5, 5))
        if ad.por(z) and vigia: ini = t + 1 - ad.tam(); prox = min(prox, t + 1); cor.append(t)
    return np.array(out), giro, cor
def calcular(e, p):
    """LASTRO divide, VIGILIA percebe a virada, PREGOEIRO diz quanto custa trocar. Compara com não fazer nada disso."""
    if e.get("precos") is not None:
        P = arr(e["precos"], "precos")
        if (P <= 0).any(): raise ValueError("preço precisa ser maior que zero")
        R = P[1:] / P[:-1] - 1
    else: R = arr(e.get("retornos"), "retornos")
    n, k = R.shape; jan = num(p, "janela", 30, 2000, 120, True); passo = num(p, "refazer_a_cada", 1, 1000, 21, True); ano = num(p, "periodos_por_ano", 1, 400, 252); teto = num(p, "maximo_por_ativo", .01, 1, 1.)
    if not 2 <= k <= 40 or n < jan + 30 or (R <= -1).any() or (R.std(0) < 1e-12).any(): raise ValueError("preciso de 2 a 40 ativos que mudem de preço e de pelo menos 'janela' + 30 períodos")
    cu = custo_real(num(e, "papeis_por_ordem", 1, 5000, 50, True), num(p, "semente", 0, None, 0, True)) + num(p, "taxa_pct", 0, 5, .03) / 100; T = {}; cor = []
    for m in ("arvore", "menor_variacao", "risco_igual"):
        for v in (False, True): x, g, c = andar(R, m, jan, passo, cu, v, teto); T[m + (" + vigia" if v else "")] = dict(medir(x, ano), troca_total=round(g, 2)); cor = c if v else cor
    x, g, _ = andar(R, "igual", jan, passo, cu, False, teto); T["igual"] = dict(medir(x, ano), troca_total=round(g, 2)); b = min(T, key=lambda q: T[q]["variacao_ano_pct"]); return {"placar": T, "mais_estavel": b, "ganhou_do_simples_pct": round(100 * (1 - T[b]["variacao_ano_pct"] / T["igual"]["variacao_ano_pct"]), 2), "viradas_percebidas": cor, "custo_por_troca_pct": round(100 * cu, 4), "aviso": "Estudo do passado com mercado de mentira. Não é recomendação de investimento."}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
