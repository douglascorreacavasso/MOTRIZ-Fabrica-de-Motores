"""SÓSIA: Acha cadastros repetidos escritos de jeitos diferentes, sem precisar de exemplo."""
import math, re, unicodedata
from collections import defaultdict
from functools import lru_cache
import numpy as np
from p_util import num, lista
def limpo(s): s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower(); return re.sub(r"\b(\d+) (kg|g|mm|cm|m|ml|l|v|w|a)\b", r"\1\2", " ".join(re.sub(r"[^a-z0-9]+", " ", s).split()))
@lru_cache(maxsize=200000)
def jaro(a, b):
    if a == b: return 1.
    n, m = len(a), len(b)
    if not n or not m: return 0.
    w = max(0, max(n, m) // 2 - 1); u = [False] * m; x = []
    for i, c in enumerate(a):
        for j in range(max(0, i - w), min(m, i + w + 1)):
            if not u[j] and b[j] == c: u[j] = True; x.append(c); break
    y = [b[j] for j in range(m) if u[j]]; k = len(x)
    if not k: return 0.
    t = sum(p != q for p, q in zip(x, y)) / 2; j = (k / n + k / m + (k - t) / k) / 3; l = 0
    for p, q in zip(a[:4], b[:4]):
        if p != q: break
        l += 1
    return j + l * .1 * (1 - j)
@lru_cache(maxsize=200000)
def parecido(a, b):
    """Letras trocadas ou palavras fora de ordem: vale o maior."""
    j = jaro(a, b); A, B = a.split(), b.split(); pior = 1.
    if len(A) + len(B) > 2: A, B = (A, B) if len(A) <= len(B) else (B, A); s = [max(jaro(x, y) if not (any(c.isdigit() for c in x + y)) else float(x == y) for y in B) for x in A]; pior = min(s); j = max(j, sum(s) / len(B) if len(B) - len(A) <= 1 else 0)
    # número diferente é produto diferente
    d = lambda s: sorted(re.findall(r"\d+", s))
    return min(j, .6) if d(a) != d(b) else min(j, .7) if pior < .7 else j  # uma palavra bem diferente (preto e branco) também
def nivel(a, b, tipo, folga):
    if a in (None, "") or b in (None, ""): return -1
    if tipo == "numero": d = abs(a - b) / max(abs(a), abs(b), 1e-12); return 3 if d < 1e-9 else 2 if d <= folga else 1 if d <= 4 * folga else 0
    if tipo == "codigo": return 3 if a == b else 0
    s = parecido(a, b); return 3 if s == 1 else 2 if s >= .92 else 1 if s >= .8 else 0
def pares(L, campos, tipos, teto=400000):
    """Só compara quem divide alguma pista (palavra rara, começo do código, número vizinho); pista comum demais é ignorada."""
    P = set(); n = len(L); lim = max(20, int(3 * math.sqrt(n)))
    for c in campos:
        G = defaultdict(list)
        for i, r in enumerate(L):
            v = r[c]
            if v in (None, ""): continue
            if tipos[c] == "texto":
                w = sorted({x[:3] for x in v.split()} | {x[1:4] for x in v.split() if len(x) > 4})[:12]
                for a, x in enumerate(w):
                    G[x].append(i)
                    for y in w[a + 1:]: G[x, y].append(i)
                G["#" + v.replace(" ", "")[:5]].append(i)
            elif tipos[c] == "codigo": G[v].append(i)
        for g in G.values():
            if 2 <= len(g) <= lim: P.update((a, b) for k, a in enumerate(g) for b in g[k + 1:])
            if len(P) > teto: raise ValueError("pares demais para comparar; mande em partes ou com um campo de código")
    return sorted(P)
def aprender(G, n, voltas=60):
    """Fellegi-Sunter: aprende sozinho quanto cada campo pesa, sem exemplo marcado."""
    k = G.shape[1]; M = np.tile([.03, .07, .2, .7], (k, 1)); U = np.zeros((k, 4))
    for j in range(k): c = np.bincount(G[G[:, j] >= 0, j], minlength=4) + 1.; U[j] = c / c.sum()
    lam = min(.5, n / 10 / max(len(G), 1)); w = None
    for _ in range(voltas):
        S = np.full(len(G), math.log(lam / (1 - lam)))
        for j in range(k): o = G[:, j] >= 0; S[o] += np.log(M[j] / U[j])[G[o, j]]
        w = 1 / (1 + np.exp(-np.clip(S, -50, 50))); l2 = float(np.clip(w.mean(), 1e-6, .6))
        for j in range(k):
            o = G[:, j] >= 0
            if not o.any(): continue
            a = np.bincount(G[o, j], w[o], 4) + [.03, .07, .2, .7]; b = np.bincount(G[o, j], 1 - w[o], 4) + .25; M[j] = np.maximum(a / a.sum(), 1e-4); U[j] = np.maximum(b / b.sum(), 1e-5)
            # quanto mais parecido, mais provável: evita inverter os papéis
            r = np.maximum.accumulate(M[j] / U[j]); M[j] = r * U[j] / (r * U[j]).sum()
        if abs(l2 - lam) < 1e-7: break
        lam = l2
    return w, M, U, lam
def preparar(L, campos, tipos):
    out = []
    for i, r in enumerate(L):
        if not isinstance(r, dict): raise ValueError("cada registro precisa ser um objeto com os campos")
        q = {}
        for c in campos:
            v = r.get(c)
            if v is None: q[c] = None
            elif tipos[c] == "numero":
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v): raise ValueError(f"'{c}' do registro {i} não é número")
                q[c] = float(v)
            else: q[c] = limpo(v).replace(" ", "") if tipos[c] == "codigo" else limpo(v)
        out.append(q)
    return out
def achar(L, campos, tipos, corte=.9, folga=.05):
    Q = preparar(L, campos, tipos); P = pares(Q, campos, tipos)
    if not P: return [[i] for i in range(len(L))], [], []
    G = np.array([[nivel(Q[a][c], Q[b][c], tipos[c], folga) for c in campos] for a, b in P])
    if len(campos) == 1: w = np.array([0., .5, .93, .99])[np.maximum(G[:, 0], 0)]; M = np.full((1, 4), .25); U = M  # com um campo só não há o que comparar: vale a semelhança
    else: w, M, U, lam = aprender(G, len(L))
    pai = list(range(len(L)))
    def raiz(x):
        while pai[x] != x: pai[x] = pai[pai[x]]; x = pai[x]
        return x
    prob = dict(zip(P, w)); gr = {i: [i] for i in range(len(L))}
    for k in np.argsort(-w):  # junta grupos só se a média entre eles também aprova: um par fraco não gruda dois grupos
        if w[k] < corte: break
        a, b = raiz(P[k][0]), raiz(P[k][1])
        if a == b: continue
        m = np.mean([prob.get((min(x, y), max(x, y)), 0.) for x in gr[a] for y in gr[b]])
        if m >= .5: pai[b] = a; gr[a] += gr.pop(b)
    return sorted(sorted(g) for g in gr.values()), [(a, b, float(x)) for (a, b), x in prob.items() if x >= .5], [float(np.log2(M[j, 3] / U[j, 3])) for j in range(len(campos))]
def calcular(e, p):
    L = lista(e, "registros", 2, 5000); T = e.get("campos")
    if not isinstance(T, dict) or not T or any(v not in ("texto", "codigo", "numero") for v in T.values()): raise ValueError("'campos' diz o tipo de cada um: texto, codigo ou numero")
    if all(v == "numero" for v in T.values()): raise ValueError("preciso de pelo menos um campo de texto ou código")
    g, pr, pe = achar(L, list(T), T, num(p, "certeza", .5, 1, .8), num(p, "folga_numero", 0, 1, .05)); D = [x for x in g if len(x) > 1]
    du = [{"par": [a, b], "chance": round(x, 4)} for a, b, x in sorted(pr, key=lambda q: -q[2]) if not any(a in x2 and b in x2 for x2 in D)]
    return {"grupos_iguais": D, "quantos_diferentes": len(g), "para_voce_conferir": du[:200], "peso_de_cada_campo": {c: round(x, 2) for c, x in zip(T, pe)}}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
