"""BETA: Joga sua fase de todos os jeitos: diz se dá para terminar, onde o jogador trava e o que é inalcançável."""
from collections import deque
import numpy as np
from p_util import num, lista
MOV = {"direita": (1, 0), "esquerda": (-1, 0), "baixo": (0, 1), "cima": (0, -1)}
def ler(M):
    if not isinstance(M, list) or not 1 <= len(M) <= 200 or any(not isinstance(l, str) for l in M): raise ValueError("'mapa' precisa ser uma lista de linhas de texto")
    W = max(map(len, M)); return [l.ljust(W, "#") for l in M]
def fase(M, cfg):
    """# parede, S começo, F fim, . chão, * moeda, a-e chave, A-E porta, ^ perigo, B caixa, o buraco que a caixa tampa, > < v u mão única."""
    M = ler(M); H, W = len(M), len(M[0]); it = []; ini = fim = None; cx = []
    for y in range(H):
        for x in range(W):
            c = M[y][x]
            if c == "S": ini = (x, y)
            elif c == "F": fim = (x, y)
            elif c == "B": cx.append((x, y))
            elif c == "*" or c in "abcde": it.append((x, y))
    if ini is None or fim is None: raise ValueError("a fase precisa de um S (começo) e um F (fim)")
    if len(it) > 14 and cfg["todas_moedas"]: raise ValueError("até 14 itens quando é obrigatório pegar todas as moedas")
    ix = {q: i for i, q in enumerate(it)}; g = cfg["gravidade"]; pul = cfg["pulo"]; moed = 0
    for q, i in ix.items(): moed |= (M[q[1]][q[0]] == "*") << i
    kv = 0
    for q, i in ix.items(): kv |= (M[q[1]][q[0]] != "*") << i
    conta = kv | (moed if cfg["todas_moedas"] else 0)
    def ch(x, y): return M[y][x] if 0 <= x < W and 0 <= y < H else "#"
    def tem(pg, c): return any(pg >> i & 1 and M[q[1]][q[0]] == c for q, i in ix.items())
    def livre(x, y, pg, C, tp): c = ch(x, y); return c != "#" and (x, y) not in C and not (c in "ABCDE" and not tem(pg, c.lower())) and not (c == "o" and (x, y) not in tp)
    def chega(x, y, pg):
        i = ix.get((x, y)); return pg | (1 << i & conta) if i is not None else pg
    def acoes(s):
        x, y, pg, C, tp, ar = s; o = []; chao = lambda a, b: not livre(a, b + 1, pg, C, tp)
        for n, (dx, dy) in MOV.items():
            nx, ny, a2 = x + dx, y + dy, 0
            if g:
                if n == "cima":
                    if not (chao(x, y) or ar > 0): continue
                    a2 = (pul if chao(x, y) else ar) - 1
                    if a2 < 0: continue
                elif n == "baixo": 
                    if chao(x, y): continue
                else: a2 = 0 if ar <= 0 else ar
            C2, t2 = C, tp
            if (nx, ny) in C:
                bx, by = nx + dx, ny + dy; c = ch(bx, by)
                if g and n == "cima" or c in "#ABCDESF^" or (bx, by) in C: continue
                C2 = C - {(nx, ny)}
                if c == "o" and (bx, by) not in tp: t2 = tp | {(bx, by)}
                else: C2 = C2 | {(bx, by)}
            if not livre(nx, ny, pg, C2, t2): continue
            c = ch(nx, ny)
            if c in "><vu" and {">": "direita", "<": "esquerda", "v": "baixo", "u": "cima"}[c] != n and n in ("direita", "esquerda", "baixo", "cima") and {">": "esquerda", "<": "direita", "v": "cima", "u": "baixo"}[c] == n: continue
            if g and a2 == 0 and livre(nx, ny + 1, pg, C2, t2) and n in ("direita", "esquerda") and ar <= 0 and False: pass
            if g and n != "cima" and ar <= 0 and not chao(x, y) and n != "baixo": ny2 = ny + 1; ny = ny2 if livre(nx, ny2, chega(nx, ny, pg), C2, t2) else ny
            m = ch(nx, ny) == "^"; o.append((n, (nx, ny, chega(nx, ny, pg), C2, t2, max(0, a2 - (n in ("direita", "esquerda")) * (a2 > 0))), m))
        return o
    ini = (*ini, 0, frozenset(cx), frozenset(), 0); ganha = lambda s: (s[0], s[1]) == fim and (not cfg["todas_moedas"] or s[2] & moed == moed); return M, ini, acoes, ganha
def explorar(ini, acoes, ganha, limite):
    """Anda por todos os estados do jogo e depois volta do fim para o começo: o que não chega no fim é beco sem saída."""
    ix = {ini: 0}; S = [ini]; pai = [None]; dist = [0]; rev = [[]]; fila = deque([0]); mortes = set(); fins = []; cortou = False
    while fila:
        i = fila.popleft()
        if ganha(S[i]): fins.append(i); continue
        for n, s, morre in acoes(S[i]):
            if morre: mortes.add((s[0], s[1])); continue
            if s not in ix:
                if len(S) >= limite: cortou = True; continue
                ix[s] = len(S); S.append(s); pai.append((i, n)); dist.append(dist[i] + 1); rev.append([]); fila.append(ix[s])
            rev[ix[s]].append(i)
    bom = np.zeros(len(S), bool); q = deque(fins); bom[fins] = True
    while q:
        i = q.popleft()
        for j in rev[i]:
            if not bom[j]: bom[j] = True; q.append(j)
    return S, pai, dist, rev, fins, bom, mortes, cortou
def rota(pai, i):
    r = []
    while pai[i]: i, n = pai[i]; r.append(n)
    return r[::-1]
def passear(ini, acoes, ganha, bom, S, rng, vezes=200, folga=400):
    """Jogador que não sabe a fase: quantas vezes termina, trava ou morre."""
    ix = {s: i for i, s in enumerate(S)}; f = [0, 0, 0]; pas = []
    for _ in range(vezes):
        s = ini; ult = {}
        for t in range(folga):
            A = acoes(s)
            if not A: f[1] += 1; break
            w = np.array([1 / (1 + ult.get(a[1], 0)) ** 2 * (.15 if a[2] else 1) for a in A]); n, s, m = A[rng.choice(len(A), p=w / w.sum())]; ult[s] = ult.get(s, 0) + 1
            if m: f[2] += 1; break
            if ganha(s): f[0] += 1; pas.append(t + 1); break
            if s in ix and not bom[ix[s]]: f[1] += 1; break
    return f, pas
def testar(M, cfg, limite, rng, vezes=200):
    M, ini, ac, ga = fase(M, cfg); S, pai, dist, rev, fins, bom, mort, cort = explorar(ini, ac, ga, limite); o = {"da_para_terminar": bool(fins), "olhou_tudo": not cort, "situacoes_vistas": len(S)}; i = min(fins, key=lambda k: dist[k]) if fins else None; o["menor_caminho"] = rota(pai, i) if fins else None; o["passos_minimos"] = dist[i] if fins else None; vis = {(s[0], s[1]) for s in S} | mort; o["lugares_inalcancaveis"] = [[x, y] for y, l in enumerate(M) for x, c in enumerate(l) if c not in "#Bo" and (x, y) not in vis][:200]; o["itens_inalcancaveis"] = [{"item": M[y][x], "lugar": [x, y]} for x, y in o["lugares_inalcancaveis"] if M[y][x] == "*" or M[y][x] in "abcdeF"]
    bec = [k for k in np.flatnonzero(~bom) if pai[k] is None or bom[pai[k][0]]] if fins and not cort else []; o["becos_sem_saida"] = [{"como_travar": rota(pai, k), "lugar": [S[k][0], S[k][1]]} for k in sorted(bec, key=lambda k: dist[k])[:10]]; o["situacoes_travadas_pct"] = round(100 * float((~bom).mean()), 2) if fins and not cort else None
    if fins: f, ps = passear(ini, ac, ga, bom, S, rng, vezes, max(100, 25 * dist[i])); o["jogador_sem_mapa"] = {"termina_pct": round(100 * f[0] / vezes, 1), "trava_pct": round(100 * f[1] / vezes, 1), "morre_pct": round(100 * f[2] / vezes, 1), "passos_medio": round(float(np.mean(ps)), 1) if ps else None}
    return o
def calcular(e, p): return testar(e.get("mapa"), dict(gravidade=bool(p.get("gravidade", False)), pulo=num(p, "pulo", 1, 10, 2, True), todas_moedas=bool(p.get("todas_moedas", False))), num(p, "maximo_de_situacoes", 100, 500000, 60000, True), np.random.default_rng(num(p, "semente", 0, None, 0, True)), num(p, "partidas", 1, 2000, 200, True))

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
