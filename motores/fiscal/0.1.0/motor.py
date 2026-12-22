"""FISCAL: confere uma dobra pronta. Compara as faces da folha aberta com as mesmas faces dobradas em 3D e acusa
papel esticado, rasgado ou atravessado."""
import math
def _p(v, n, onde):
    if not isinstance(v, list) or len(v) != n or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v): raise ValueError(f"{onde}: cada ponto precisa ter {n} números")
    return [float(x) for x in v]
def _s(a, b): return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
def _x(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def _e(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _normal(P):
    n = [0.0, 0.0, 0.0]
    for i in range(1, len(P) - 1): n = [u + v for u, v in zip(n, _x(_s(P[i], P[0]), _s(P[i + 1], P[0])))]
    l = math.sqrt(_e(n, n)); return [v / l for v in n] if l > 1e-12 else None
def _intervalo(P, da, o, dire, folga):
    """Trecho da reta (o + t*dire), comum aos dois planos, que fica dentro da face convexa P. da: distâncias dos vértices ao outro plano."""
    ts = []
    for i in range(len(P)):
        j = (i + 1) % len(P)
        if abs(da[i]) <= folga: ts.append(_e(_s(P[i], o), dire))
        elif abs(da[j]) > folga and da[i] * da[j] < 0:
            k = da[i] / (da[i] - da[j]); ts.append(_e(_s([P[i][c] + k * (P[j][c] - P[i][c]) for c in range(3)], o), dire))
    return (min(ts), max(ts)) if len(ts) >= 2 else None
def _atravessa(A, B, na, nb, folga):
    """As duas faces têm papel dos DOIS lados uma da outra, num trecho maior que a folga."""
    da = [_e(_s(q, B[0]), nb) for q in A]; db = [_e(_s(q, A[0]), na) for q in B]
    if min(da) >= -folga or max(da) <= folga or min(db) >= -folga or max(db) <= folga: return None
    dire = _x(na, nb); l = math.sqrt(_e(dire, dire))
    if l < 1e-9: return None
    dire = [v / l for v in dire]; o = None
    for P, ds in ((A, da),):
        for i in range(len(P)):
            j = (i + 1) % len(P)
            if ds[i] * ds[j] < 0: k = ds[i] / (ds[i] - ds[j]); o = [P[i][c] + k * (P[j][c] - P[i][c]) for c in range(3)]; break
    if o is None: return None
    ia, ib = _intervalo(A, da, o, dire, folga), _intervalo(B, db, o, dire, folga)
    if not ia or not ib: return None
    t = min(ia[1], ib[1]) - max(ia[0], ib[0]); return t if t > folga else None
def calcular(e, p):
    ab, do = e.get("aberta"), e.get("dobrada")
    if not isinstance(ab, list) or not isinstance(do, list) or not ab or len(ab) != len(do): raise ValueError("'aberta' e 'dobrada' precisam ter as mesmas faces, na mesma ordem")
    if len(ab) > 600: raise ValueError("limite de 600 faces")
    A, D = [], []
    for i, (a, d) in enumerate(zip(ab, do)):
        if not isinstance(a, list) or not isinstance(d, list) or len(a) != len(d) or len(a) < 3: raise ValueError(f"face {i}: número de pontos diferente ou menor que 3")
        A.append([_p(q, 2, f"face {i}") for q in a]); D.append([_p(q, 3, f"face {i}") for q in d])
    tam = max(max(q[c] for f in A for q in f) - min(q[c] for f in A for q in f) for c in (0, 1))
    if tam <= 0: raise ValueError("a folha aberta não tem tamanho")
    folga = float(p.get("tolerancia", 1e-6)) * tam; probs = []; pior = 0.0
    for i, (a, d) in enumerate(zip(A, D)):
        m = max((abs(math.dist(d[x], d[y]) - math.dist(a[x], a[y])) for x in range(len(a)) for y in range(x)), default=0); pior = max(pior, m)
        if m > folga: probs.append({"erro": "esticou", "faces": [i], "quanto": round(m, 6)})
    juntos = {}
    for i, a in enumerate(A):
        for k, q in enumerate(a): juntos.setdefault((round(q[0] / tam, 6), round(q[1] / tam, 6)), []).append((i, k))
    for L in juntos.values():
        m, par = max(((math.dist(D[i][k], D[j][l]), [j, i]) for x, (i, k) in enumerate(L) for j, l in L[:x]), default=(0, None))
        if m > folga: probs.append({"erro": "rasgou", "faces": par, "quanto": round(m, 6)})
    N = [_normal(d) for d in D]; cx = [([min(q[c] for q in d) for c in range(3)], [max(q[c] for q in d) for c in range(3)]) for d in D]
    for i in range(len(D)):
        for j in range(i):
            if not N[i] or not N[j] or any(cx[i][0][c] > cx[j][1][c] + folga or cx[j][0][c] > cx[i][1][c] + folga for c in range(3)): continue
            t = _atravessa(D[i], D[j], N[i], N[j], folga)
            if t: probs.append({"erro": "atravessou", "faces": [j, i], "quanto": round(t, 6)})
    cont = {k: sum(x["erro"] == k for x in probs) for k in ("esticou", "rasgou", "atravessou")}
    return {"aprovada": not probs, "contagem": cont, "problemas": probs[:200], "maior_esticada": round(pior, 9), "faces": len(D)}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
