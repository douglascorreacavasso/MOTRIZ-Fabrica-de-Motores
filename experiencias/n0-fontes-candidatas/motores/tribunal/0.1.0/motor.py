"""TRIBUNAL: Megazord de prova: julga se uma coisa causa a outra e procura o grupo em que a conclusão se inverte.
Montado com peças de: causa, carrasco."""
import numpy as np
from p_util import num
from p_conta import compilar
from p_causa import calcular as causa, efeito, ajuste
def calcular(e, p):
    """CAUSA separa coincidência de efeito; depois, no jeito do CARRASCO, procura o menor grupo em que a conclusão se inverte."""
    r = causa(e, p)
    if not r["da_para_responder"]: return dict(veredito="sem provas", motivo=r["motivo"], exame=r)
    D = {k: np.array(v, float) for k, v in e["dados"].items()}; x, y = e["causa"], e["efeito"]; Z = r["descontado"]; n = len(D[x]); rng = np.random.default_rng(num(p, "semente", 0, None, 0, True)); mi = max(40, 8 * (len(Z) + 1)); G = []; sin = np.sign(r["efeito"])
    for v in D:
        if v in (x, y): continue
        c = D[v]; u = np.unique(c); cor = [(f"{v} = {a:g}", c == a) for a in u] if len(u) <= 6 else [(f"{v} até {np.quantile(c, .33):.4g}", c <= np.quantile(c, .33)), (f"{v} de {np.quantile(c, .67):.4g} para cima", c >= np.quantile(c, .67))]
        for nome, m in cor:
            if m.sum() < mi or len(np.unique(D[x][m])) < 2: continue
            M = np.stack([D[z][m] for z in Z if D[z][m].std() > 0] or [np.zeros(m.sum())], 1); th, ep, _ = efeito(D[x][m], D[y][m], M, rng); G.append(dict(grupo=nome, linhas=int(m.sum()), efeito=float(th), erro=float(ep)))
    k = max(1, len(G)); lim = 1.96 + .55 * np.log(k)  # muitos grupos olhados: exige sinal mais forte
    inv = [g for g in G if g["efeito"] * sin < 0 and abs(g["efeito"]) > lim * g["erro"]]; dif = [g for g in G if abs(g["efeito"] - r["efeito"]) > lim * np.hypot(g["erro"], (r["faixa_95"][1] - r["faixa_95"][0]) / 3.92)]; ap = r["diferenca_crua"] * r["efeito"] < 0 and r["existe_efeito"]
    v = "inocente: não há efeito claro" if not r["existe_efeito"] else "culpado só em parte: num grupo o efeito se inverte" if inv else "culpado, com força diferente por grupo" if dif else "culpado"; f = lambda L: [dict(g, efeito=round(g["efeito"], 5), erro=round(g["erro"], 5)) for g in sorted(L, key=lambda g: g["efeito"])]
    o = dict(veredito=v, efeito=r["efeito"], faixa_95=r["faixa_95"], diferenca_crua=r["diferenca_crua"], a_conta_simples_enganava=bool(ap or abs(r["diferenca_crua"] - r["efeito"]) > .5 * abs(r["efeito"]) and r["existe_efeito"]), grupos_em_que_inverte=f(inv), grupos_diferentes=f(dif), grupos_olhados=k if G else 0, exame=r["testes"], para_uma_causa_escondida_apagar_pct=r["para_uma_causa_escondida_apagar_pct"])
    if e.get("regra"):
        h = compilar(e["regra"], list(D)); q = np.broadcast_to(np.asarray(h(D)), (n,)).astype(bool); b = np.flatnonzero(~q); o["regra"] = dict(vale_em_pct=round(100 * float(q.mean()), 2), quebra_nas_linhas=b[:20].tolist(), vale_sempre=bool(q.all()))
    return o

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
