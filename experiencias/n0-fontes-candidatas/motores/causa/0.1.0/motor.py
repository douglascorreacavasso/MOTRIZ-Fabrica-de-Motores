"""CAUSA: Separa coincidência de causa: diz quanto uma coisa muda a outra de verdade."""
import numpy as np
from p_util import num, lista
def _anc(A, x):
    s = set(); f = [x]
    while f:
        for a, b in A:
            if b == f[-1] and a not in s and a != x: s.add(a); f.insert(0, a)
        f.pop()
    return s
def _desc(A, x): return _anc([(b, a) for a, b in A], x)
def separados(A, x, y, Z):
    """d-separação pelo grafo moral dos ancestrais."""
    V = {x, y} | set(Z); 
    for q in list(V): V |= _anc(A, q)
    E = {frozenset(a) for a in A if a[0] in V and a[1] in V}
    for v in V:
        pais = [a for a, b in A if b == v and a in V]; E |= {frozenset((a, b)) for a in pais for b in pais if a != b}
    vis = {x}; f = [x]
    while f:
        q = f.pop()
        for g in E:
            if q in g:
                o = next(iter(g - {q}))
                if o == y: return False
                if o not in vis and o not in Z: vis.add(o); f.append(o)
    return True
def ajuste(A, x, y, medidos):
    """Menor conjunto medido que fecha todos os caminhos de trás (critério backdoor)."""
    from itertools import combinations
    proib = _desc(A, x) | {x, y}; semx = [a for a in A if a[0] != x]; c = sorted(set(medidos) - proib)
    c = [v for v in c if v in _anc(A, x) | _anc(A, y) or not _desc(A, v).isdisjoint({x, y})]
    for k in range(len(c) + 1):
        for z in combinations(c, k):
            if separados(semx, x, y, z): return list(z)
    return None
def _base(Z):
    Q = [np.ones(len(Z))]
    for j in range(Z.shape[1]):
        z = Z[:, j]; z = (z - z.mean()) / (z.std() + 1e-12); Q.append(z)
        if len(np.unique(z)) > 2: Q.append(z ** 2 - 1)
    return np.stack(Q, 1)
def _log(B, t):
    w = np.zeros(B.shape[1])
    for _ in range(30): q = 1 / (1 + np.exp(-np.clip(B @ w, -30, 30))); H = (B.T * (q * (1 - q))) @ B + 1e-3 * len(t) / 100 * np.eye(len(w)); d = np.linalg.solve(H, B.T @ (t - q) - 1e-3 * len(t) / 100 * w); w += d; 
    return w
def efeito(t, y, Z, rng, dobras=5):
    """Duplamente robusto com ajuste cruzado: acerta se um dos dois modelos (quem recebe / quanto dá) estiver certo."""
    n = len(t); B = _base(Z); f = rng.permutation(n) % dobras; psi = np.empty(n); bin_ = set(np.unique(t)) <= {0., 1.}; rid = 1e-6 * n * np.eye(B.shape[1]); pp = np.empty(n)
    if bin_:
        for k in range(dobras):
            a, v = f != k, f == k; q = 1 / (1 + np.exp(-B[v] @ _log(B[a], t[a]))); q = np.clip(q, .02, .98); pp[v] = q; m = []
            for g in (0, 1): s = a & (t == g); m.append(B[v] @ np.linalg.solve(B[s].T @ B[s] + rid, B[s].T @ y[s]) if s.sum() > B.shape[1] else np.full(v.sum(), y[s].mean() if s.any() else y.mean()))
            psi[v] = m[1] - m[0] + t[v] * (y[v] - m[1]) / q - (1 - t[v]) * (y[v] - m[0]) / (1 - q)
        return psi.mean(), psi.std() / np.sqrt(n), float(((pp > .05) & (pp < .95)).mean())
    rt = np.empty(n); ry = np.empty(n)
    for k in range(dobras):
        a, v = f != k, f == k; S = np.linalg.inv(B[a].T @ B[a] + rid) @ B[a].T; rt[v] = t[v] - B[v] @ (S @ t[a]); ry[v] = y[v] - B[v] @ (S @ y[a])
    th = rt @ ry / (rt @ rt); u = rt * (ry - th * rt); return th, np.sqrt((u ** 2).sum()) / (rt @ rt), 1.
def calcular(e, p):
    D = e.get("dados")
    if not isinstance(D, dict) or not D or len({len(v) if isinstance(v, list) else -1 for v in D.values()}) != 1: raise ValueError("'dados' precisa ser um objeto com colunas do mesmo tamanho")
    x, y = e.get("causa"), e.get("efeito")
    if x not in D or y not in D or x == y: raise ValueError("'causa' e 'efeito' precisam ser colunas diferentes dos dados")
    A = [tuple(a) for a in lista(e, "setas", 1, 300)]
    if any(len(a) != 2 or not all(isinstance(q, str) for q in a) for a in A): raise ValueError("cada seta é [de, para]")
    for a, b in A:
        if a in _desc(A, a) or a == b or (a in _desc(A, b)): raise ValueError("as setas formam um círculo")
    C = {k: np.array(v, float) for k, v in D.items()}; n = len(C[x])
    if n < 40: raise ValueError("preciso de pelo menos 40 linhas")
    if C[x].std() == 0: raise ValueError("a causa não varia nos dados")
    rng = np.random.default_rng(num(p, "semente", 0, None, 0, True)); Z = ajuste(A, x, y, D); t, r = C[x], C[y]
    bruto = float(r[t == 1].mean() - r[t == 0].mean()) if set(np.unique(t)) <= {0., 1.} else float(np.cov(t, r)[0, 1] / t.var(ddof=1))
    if Z is None:
        fal = sorted(({q for a in A for q in a} - set(D)) & (_anc(A, x) | _anc(A, y)))
        return {"da_para_responder": False, "motivo": "existe uma causa em comum que não foi medida" + (": " + ", ".join(fal) if fal else ""), "diferenca_crua": round(bruto, 6)}
    M = np.stack([C[z] for z in Z], 1) if Z else np.zeros((n, 0)); th, ep, sob = efeito(t, r, M, rng)
    pl = [efeito(rng.permutation(t), r, M, rng)[0] for _ in range(20)]; ac = efeito(t, r, np.c_[M, rng.standard_normal(n)], rng)[0]; mt = [efeito(t[i], r[i], M[i], rng)[0] for i in (rng.permutation(n)[: int(.7 * n)] for _ in range(10))]
    ts = {"causa_embaralhada_da_zero": bool(abs(np.mean(pl)) < max(2 * ep, .1 * abs(th))), "variavel_inventada_nao_muda": bool(abs(ac - th) < max(ep, .1 * abs(th))), "parte_dos_dados_concorda": bool(np.std(mt) < max(2 * ep, .2 * abs(th))), "ha_comparaveis_nos_dois_grupos": bool(sob > .8)}
    ok = all(ts.values()); sig = abs(th) > 1.96 * ep
    # quanto uma causa escondida teria de explicar, dos dois lados, para apagar o efeito (valor de robustez)
    f2 = (th / ep) ** 2 / max(n - len(Z) - 2, 1); rv = .5 * (np.sqrt(f2 * f2 + 4 * f2) - f2)
    return {"da_para_responder": True, "efeito": round(float(th), 6), "faixa_95": [round(float(th - 1.96 * ep), 6), round(float(th + 1.96 * ep), 6)], "diferenca_crua": round(bruto, 6), "descontado": Z, "testes": ts, "confiavel": ok, "existe_efeito": bool(sig and ok), "para_uma_causa_escondida_apagar_pct": round(100 * float(rv), 1),
            "resumo": (f"Mudar '{x}' em 1 muda '{y}' em {th:.4g}" if sig else f"Não há sinal claro de que '{x}' mude '{y}'") + ("." if ok else ", mas algum teste de segurança falhou.")}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
