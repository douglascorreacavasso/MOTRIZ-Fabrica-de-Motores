"""PREGOEIRO: Bolsa de mentira com fila de ordens, para ver quanto custa comprar com pressa ou esperar."""
import heapq
from collections import OrderedDict
import numpy as np
from p_util import num, lista
class Livro:
    """Preço primeiro, depois quem chegou antes. Preço em centavos inteiros, para não errar conta."""
    def __init__(s): s.q = {1: {}, -1: {}}; s.h = {1: [], -1: []}; s.on = {}; s.n = 0; s.neg = []
    def topo(s, l):
        h = s.h[l]
        while h:
            p = -h[0] * l
            if s.q[l].get(p): return p
            heapq.heappop(h); s.q[l].pop(p, None)
        return None
    def por(s, t, dono, lado, preco, qt, soagora=False):
        """lado 1 compra, -1 vende; preco None = a mercado. Devolve id e quanto executou."""
        s.n += 1; i = s.n; r = qt; ex = []
        while r > 0:
            m = s.topo(-lado)
            if m is None or preco is not None and (m - preco) * lado > 0: break
            f = s.q[-lado][m]; k = next(iter(f)); o = f[k]; q = min(r, o[1]); r -= q; o[1] -= q; ex.append((o[0], m, q, k)); s.neg.append((t, m, q, lado, dono, o[0]))
            if o[1] == 0: del f[k]; del s.on[k]
        if r > 0 and preco is not None and not soagora:
            if preco not in s.q[lado]: s.q[lado][preco] = OrderedDict(); heapq.heappush(s.h[lado], -preco * lado)
            s.q[lado][preco][i] = [dono, r]; s.on[i] = (lado, preco)
        return i, ex
    def tirar(s, i):
        if i not in s.on: return 0
        l, p = s.on.pop(i); return s.q[l][p].pop(i)[1]
    def frente(s, i):
        """Quantos papéis estão na sua frente na fila."""
        if i not in s.on: return None
        l, p = s.on[i]; t = 0
        for k, o in s.q[l][p].items():
            if k == i: return t
            t += o[1]
    def fundo(s, l, n=5): return [(p, sum(o[1] for o in s.q[l][p].values())) for p in sorted((p for p, f in s.q[l].items() if f), reverse=l > 0)[:n]]
def simular(cfg, minhas, rng):
    """Mercado de mentira: apressados, gente que olha o valor justo, seguidores de tendência e um formador de preço."""
    L = Livro(); T = cfg["passos"]; justo = cfg["preco"]; v0 = justo; M = []; vol = []; meu = []; fila = sorted((float(o["quando"]) + cfg["atraso"], k, o) for k, o in enumerate(minhas)); ab = {}; ult = justo; caixa = 0; pos = 0; vivos = []; fm = []; ema = justo
    for d in range(1, 11):
        for l in (1, -1): L.por(0, "outros", l, int(justo - l * d), int(rng.integers(5, 30)))
    def contar(t, ex, passivo):
        for k, m, q, i in ex:
            if k == "eu": a = ab.get(i); caixa_(-a[0], m, q); meu.append(dict(ordem=a[1], quando=t, preco=m, quantidade=q, modo="esperou na fila"))
    def caixa_(l, m, q):
        nonlocal caixa, pos
        caixa += l * m * q; pos -= l * q
    for t in range(1, T + 1):
        justo += rng.normal(0, cfg["agito"]); justo += cfg["volta"] * (v0 - justo); b, a = L.topo(1), L.topo(-1); md = (b + a) / 2 if b and a else ult; ema += .05 * (md - ema)
        while fila and fila[0][0] <= t:
            _, k, o = heapq.heappop(fila); l = 1 if o["lado"] == "compra" else -1; pr = None if o.get("preco") is None else int(round(o["preco"] * 100)); i, ex = L.por(t, "eu", l, pr, int(o["quantidade"])); ab[i] = (l, k)
            for q in ex: caixa_(-l, q[1], q[2]); meu.append(dict(ordem=k, quando=t, preco=q[1], quantidade=q[2], modo="pegou na hora"))
        for _ in range(rng.poisson(cfg["movimento"])):
            u = rng.random(); q = int(rng.geometric(.12)); l = 1 if rng.random() < .5 else -1
            if u < .12: _, ex = L.por(t, "outros", l, None, q)
            elif u < .45: l = 1 if justo + rng.normal(0, 3) > md else -1; _, ex = L.por(t, "outros", l, int(round(justo - l * abs(rng.normal(0, 2)))), q)
            elif u < .55 and abs(md - ema) > 2: l = 1 if md > ema else -1; _, ex = L.por(t, "outros", l, None, q)
            else: i, ex = L.por(t, "outros", l, int(round(md - l * (1 + rng.exponential(4)))), q); vivos.append((t, i))
            contar(t, ex, 1)
        if t % 5 == 0:
            for i in fm: L.tirar(i)
            fm = []
            for l in (1, -1): i, ex = L.por(t, "formador", l, int(round((md + justo) / 2 - l * 2)), 12); fm.append(i); contar(t, ex, 1)
        while vivos and vivos[0][0] < t - 80: L.tirar(vivos.pop(0)[1])
        b, a = L.topo(1), L.topo(-1); ult = (b + a) / 2 if b and a else ult; M.append(ult)
    return L, np.array(M), meu, caixa, pos, ab
def calcular(e, p):
    pr = num(e, "preco", .5, 1e6); T = num(p, "passos", 10, 5000, 500, True); O = e.get("ordens", [])
    if not isinstance(O, list) or len(O) > 500: raise ValueError("'ordens' precisa ser uma lista de até 500")
    for o in O:
        if o.get("lado") not in ("compra", "venda"): raise ValueError("lado é compra ou venda")
        num(o, "quando", 0, T); num(o, "quantidade", 1, 1e6, None, True)
        if o.get("preco") is not None: num(o, "preco", .01, 1e7)
    cfg = dict(preco=round(pr * 100), passos=T, agito=num(p, "agito_centavos", 0, 1000, .6), volta=num(p, "volta_ao_valor", 0, 1, .01), movimento=num(p, "ordens_por_passo", 0, 50, 4), atraso=num(p, "atraso_passos", 0, 1000, 1)); sem = num(p, "semente", 0, None, 0, True); N = num(p, "mercados", 1, 100, 12, True); tax = num(p, "taxa_pct", 0, 5, .03) / 100; res = []; ex0 = None
    for k in range(N):
        L, M, me, cx, pos, ab = simular(cfg, O, np.random.default_rng([sem, k])); L0, M0, *_ = simular(cfg, [], np.random.default_rng([sem, k])); vol = sum(m["preco"] * m["quantidade"] for m in me); r = (cx + pos * M[-1] - vol * tax) / 100; ped = sum(o["quantidade"] for o in O); q = sum(m["quantidade"] for m in me); des = [(m["preco"] - M0[max(0, min(T - 1, int(O[m["ordem"]]["quando"]) - 1))]) * (1 if O[m["ordem"]]["lado"] == "compra" else -1) * m["quantidade"] for m in me]; res.append((r, q / ped if ped else 0, sum(des) / q if q else 0.))
        if k == 0: ex0 = (L, M, me, ab)
    L, M, me, ab = ex0; R = np.array(res); o = {"resultado_medio": round(float(R[:, 0].mean()), 4), "resultado_faixa": [round(float(x), 4) for x in np.percentile(R[:, 0], [5, 95])], "executou_pct": round(100 * float(R[:, 1].mean()), 1), "pagou_a_mais_centavos": round(float(R[:, 2].mean()), 3), "execucoes": [dict(m, preco=m["preco"] / 100) for m in me[:300]], "na_fila": [{"ordem": k, "na_frente": L.frente(i)} for i, (l, k) in ab.items() if L.frente(i) is not None], "precos": [round(float(x) / 100, 4) for x in M[::max(1, T // 200)]], "livro": {"compra": [[a / 100, b] for a, b in L.fundo(1)], "venda": [[a / 100, b] for a, b in L.fundo(-1)]}, "aviso": "Mercado de mentira, para estudar. Não é recomendação de investimento."}; return o

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
