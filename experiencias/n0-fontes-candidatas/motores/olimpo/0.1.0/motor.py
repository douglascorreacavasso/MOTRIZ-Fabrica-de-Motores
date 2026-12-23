"""OLIMPO: Megazord de fases: inventa fases diferentes, joga cada uma e entrega na dificuldade certa para a pessoa.
Montado com peças de: cardume, escada, beta."""
import zlib
import numpy as np
from p_util import num
from p_beta import testar
from p_cardume import cobrir
from p_escada import propor
def desenhar(x, W, H, sem):
    """Quatro botões (paredes, chaves, perigos, caixas) viram uma fase; o sorteio é preso à semente."""
    r = np.random.default_rng(sem); M = np.full((H, W), "."); M[[0, -1]] = "#"; M[:, [0, -1]] = "#"; L = [(a, b) for a in range(1, H - 1) for b in range(1, W - 1)]; n = len(L); k = int(round(x[1] * 3))
    # paredes que dividem salas, uma por chave, com porta
    cor = sorted(r.choice(np.arange(3, W - 3), min(k, max(0, (W - 6))), replace=False).tolist()) if k and W > 7 else []; cor = [c for i, c in enumerate(cor) if i == 0 or c - cor[i - 1] > 2]
    for i in r.permutation(n)[:int(x[0] * .45 * n)]: M[L[i]] = "#"
    for i, c in enumerate(cor): M[1:-1, c] = "#"; M[r.integers(1, H - 1), c] = "ABC"[i]
    M[r.integers(1, H - 1), 1] = "S"; M[r.integers(1, H - 1), W - 2] = "F"
    for i, c in enumerate(cor):
        a = 1 if i == 0 else cor[i - 1] + 1; q = [p for p in L if a <= p[1] < c and M[p] in ".#"]
        if q: M[q[r.integers(len(q))]] = "abc"[i]
    for t, c in ((int(x[2] * .12 * n), "^"), (int(x[3] * 3), "B")):
        q = [p for p in L if M[p] == "."]
        for i in r.permutation(len(q))[:t]: M[q[i]] = c
    return ["".join(l) for l in M]
def julgar(x, W, H, sem, partidas=24):
    M = desenhar(x, W, H, sem); r = testar(M, dict(gravidade=False, pulo=2, todas_moedas=False), 4000, np.random.default_rng(0), partidas)
    if not r["da_para_terminar"] or not r["olhou_tudo"]: return None, M, r
    j = r["jogador_sem_mapa"]; return 1 - j["termina_pct"] / 100, M, r
def torneio(W, H, avaliacoes, sem):
    """CARDUME procura fases diferentes entre si (tamanho do caminho x risco); BETA joga cada uma; só entra a que tem saída."""
    G = {}
    def fun(X):
        v, m = [], []
        for x in X:
            s = int(zlib.crc32(np.round(x, 4).tobytes())); d, M, r = julgar(x[:4], W, H, s)
            if d is None: v.append(-5.); m.append([0, 0]); continue
            pm = r["passos_minimos"]; dif = min(1., .6 * d + .4 * min(1, pm / (W + H) / 1.5)); trava = (r["situacoes_travadas_pct"] or 0) / 100; q = pm / (W + H) - .7 * trava - .01 * len(r["lugares_inalcancaveis"]); v.append(q); m.append([pm / (W + H), d]); G[tuple(x)] = (dif, M, r)
        return np.array(v), np.array(m)
    V, S, Me, _ = cobrir(fun, np.zeros(5), np.ones(5), np.array([.3, 0.]), np.array([2.2, 1.]), 8, avaliacoes, sem); return [G[tuple(S[i])] for i in np.flatnonzero(np.isfinite(V)) if tuple(S[i]) in G]
def calcular(e, p):
    W, H = num(e, "largura", 8, 24, 13, True), num(e, "altura", 5, 16, 8, True); n = num(e, "fases", 1, 50, None, True); sem = num(p, "semente", 0, None, 0, True); F = torneio(W, H, num(p, "avaliacoes", 60, 5000, 120, True), sem)
    if not F: raise ValueError("nenhuma fase com saída; aumente 'avaliacoes'")
    F.sort(key=lambda f: f[0]); hi = e.get("historico", []); d = np.array([f[0] for f in F])
    if hi:  # ESCADA: escolhe pela pessoa, onde ela ainda está melhorando
        T = np.array([[num(h, "dificuldade", 0, 1)] for h in hi]); r = np.array([num(h, "nota", 0, 1) for h in hi]); alvo = np.sort(propor(T, r, n, np.random.default_rng(sem), .1)[0][:, 0])
    else: alvo = np.linspace(d[0], d[-1], n)
    us = set(); out = []
    for a in alvo:
        k = [i for i in np.argsort(abs(d - a)) if i not in us]
        if not k: break
        i = int(k[0]); us.add(i); f, M, r = F[i]; out.append((f, {"mapa": M, "dificuldade": round(f, 3), "passos_minimos": r["passos_minimos"], "solucao": r["menor_caminho"], "jogador_sem_mapa": r["jogador_sem_mapa"], "trava_pct": r["situacoes_travadas_pct"]}))
    return {"fases": [q for _, q in sorted(out, key=lambda q: q[0])], "fases_encontradas": len(F), "modo": "sob medida para o histórico" if hi else "da mais fácil para a mais difícil"}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
