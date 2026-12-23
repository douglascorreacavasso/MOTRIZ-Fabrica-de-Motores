"""COREÓGRAFO: Enxuga animação de esqueleto sem o corpo sair do lugar, mistura duas animações e prende o pé no chão."""
import math
import numpy as np
from p_util import num, vetor, lista, arr
def qm(a, b): w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0); return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)
def qv(q, v): u = q[..., 1:]; t = 2 * np.cross(u, v); return v + q[..., :1] * t + np.cross(u, t)
def slerp(a, b, t):
    d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.clip(np.abs(d), 0, 1); th = np.arccos(d); s = np.sin(th); perto = s < 1e-6; s = np.where(perto, 1, s); q = np.where(perto, a * (1 - t) + b * t, (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / s); return q / np.linalg.norm(q, axis=-1, keepdims=True)
def entre(a, b):
    """Rotação mais curta que leva a em b."""
    a = a / (np.linalg.norm(a) + 1e-15); b = b / (np.linalg.norm(b) + 1e-15); d = float(a @ b)
    if d < -.999999: x = np.cross(a, [1, 0, 0]) if abs(a[0]) < .9 else np.cross(a, [0, 1, 0]); return np.r_[0, x / np.linalg.norm(x)]
    q = np.r_[1 + d, np.cross(a, b)]; return q / np.linalg.norm(q)
def mundo(pai, osso, R, raiz=None):
    """R[t,j,4] locais. Devolve posição e giro de cada junta no mundo."""
    T, J = R.shape[:2]; P = np.zeros((T, J, 3)); Q = np.zeros((T, J, 4))
    for j in range(J):
        if pai[j] < 0: Q[:, j] = R[:, j]; P[:, j] = osso[j] + (0 if raiz is None else raiz)
        else: Q[:, j] = qm(Q[:, pai[j]], R[:, j]); P[:, j] = P[:, pai[j]] + qv(Q[:, pai[j]], osso[j])
    return P, Q
def _amostra(t, ks, R): i = np.clip(np.searchsorted(ks, t, side="right") - 1, 0, len(ks) - 2); k = np.array(ks); a, b = k[i], k[i + 1]; return slerp(R[a], R[b], ((t - a) / np.maximum(b - a, 1))[:, None])
def _rdp(R, tol, raio):
    n = len(R); t = np.arange(n); ks = {0, n - 1}; pl = [(0, n - 1)]
    while pl:
        a, b = pl.pop()
        if b - a < 2: continue
        s = np.arange(a + 1, b); q = slerp(R[a][None], R[b][None], ((s - a) / (b - a))[:, None]); c = np.clip(np.abs((q * R[s]).sum(1)), 0, 1); d = 2 * np.sqrt(1 - c * c) * raio; k = int(np.argmax(d))
        if d[k] > tol: ks.add(int(s[k])); pl += [(a, int(s[k])), (int(s[k]), b)]
    return sorted(ks)
def enxugar(pai, osso, R, tol):
    """Tira quadros-chave sem a ponta do corpo sair do lugar mais que tol. A distância é medida no corpo inteiro, não por junta."""
    J = len(pai); alc = np.full(J, .02)
    for j in range(J - 1, -1, -1):
        if pai[j] >= 0: alc[pai[j]] = max(alc[pai[j]], alc[j] + np.linalg.norm(osso[j]))
    P0 = mundo(pai, osso, R)[0]; t = np.arange(len(R)); f = np.full(J, .6); mel = None
    for _ in range(12):
        K = [_rdp(R[:, j], tol * f[j], alc[j]) for j in range(J)]; Q = np.stack([_amostra(t, K[j], R[:, j]) for j in range(J)], 1); D = np.linalg.norm(mundo(pai, osso, Q)[0] - P0, axis=2); er = float(D.max()); n = sum(map(len, K))
        if er <= tol and (mel is None or n < mel[0]): mel = (n, K, er, Q)
        if er <= tol: f *= 1.35
        else:
            j = int(D.max(0).argmax())
            while j >= 0: f[j] *= .7; j = pai[j]
    if mel is None: K = [list(range(len(R)))] * J; mel = (len(R) * J, K, 0., R)
    return mel
def dois_ossos(pai, osso, r, P, Q, pe, alvo, joelho=None):
    """Dobra coxa e canela para o pé chegar no alvo, sem virar o joelho para trás (lei dos cossenos)."""
    m = pai[pe]; c = pai[m]; A, B, C = P[c], P[m], P[pe]; l1, l2 = np.linalg.norm(B - A), np.linalg.norm(C - B); d = np.clip(np.linalg.norm(alvo - A), abs(l1 - l2) + 1e-6, (l1 + l2) * .99999); u = (alvo - A) / (np.linalg.norm(alvo - A) + 1e-12); po = (joelho if joelho is not None else B - A) ; po = po - u * (po @ u)
    if np.linalg.norm(po) < 1e-6: po = np.cross(u, [0, 1, 0]) if abs(u[1]) < .9 else np.cross(u, [1, 0, 0])
    po /= np.linalg.norm(po); ca = np.clip((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1); B2 = A + l1 * (u * ca + po * math.sqrt(1 - ca * ca)); C2 = A + u * d; inv = lambda q: q * [1, -1, -1, -1]; g1 = entre(B - A, B2 - A); Qc = qm(g1, Q[c]); C1 = B2 + qv(g1, C - B); g2 = entre(C1 - B2, C2 - B2); Qm = qm(g2, qm(g1, Q[m])); r = r.copy(); r[c] = qm(inv(Q[pai[c]]), Qc) if pai[c] >= 0 else Qc; r[m] = qm(inv(Qc), Qm); r[pe] = qm(inv(Qm), Q[pe]); return r, bool(np.linalg.norm(alvo - C2) < 1e-4)
def corpo(e):
    J = lista(e, "esqueleto", 1, 200); pai = [int(j.get("pai", -1)) for j in J]; osso = np.array([vetor(j["osso"], "osso", 3) for j in J])
    if any(p >= i or p < -1 for i, p in enumerate(pai)): raise ValueError("cada junta precisa vir depois do pai dela")
    return pai, osso
def giros(x, nome, J):
    R = arr(x, nome, 3); 
    if R.shape[1:] != (J, 4): raise ValueError(f"'{nome}' precisa ser quadros x juntas x 4 (w, x, y, z)")
    n = np.linalg.norm(R, axis=2, keepdims=True)
    if (n < 1e-6).any(): raise ValueError("há um giro zerado")
    return R / n
def calcular(e, p):
    pai, osso = corpo(e); R = giros(e.get("quadros"), "quadros", len(pai))
    if len(R) < 2: raise ValueError("preciso de pelo menos 2 quadros")
    if e.get("misturar_com") is not None:
        B = giros(e["misturar_com"], "misturar_com", len(pai)); n = num(p, "quadros_da_mistura", 1, 1000, 10, True); n = min(n, len(R), len(B)); t = np.linspace(0, 1, n); s = (t * t * (3 - 2 * t))[:, None, None]; R = np.concatenate([R[:len(R) - n], slerp(R[len(R) - n:], B[:n], s), B[n:]])
    pes = []
    for x in e.get("pes", []):
        j = int(x["junta"]); al = np.array(vetor(x["alvo"], "alvo", 3))
        if not 0 <= j < len(pai) or pai[j] < 0 or pai[pai[j]] < 0: raise ValueError("o pé precisa ter canela e coxa acima dele")
        for q in range(int(x.get("de", 0)), min(int(x.get("ate", len(R) - 1)) + 1, len(R))): P, Q = mundo(pai, osso, R[q:q + 1]); R[q], ok = dois_ossos(pai, osso, R[q], P[0], Q[0], j, al); pes.append(ok)
    tol = num(p, "erro_max_m", 1e-6, 10, .005); n, K, er, _ = enxugar(pai, osso, R, tol); tot = len(R) * len(pai); P = mundo(pai, osso, R)[0]
    return {"chaves": [[[int(k)] + [round(float(v), 6) for v in R[k, j]] for k in K[j]] for j in range(len(pai))], "chaves_antes": tot, "chaves_depois": int(n), "encolheu_vezes": round(tot / n, 2), "erro_na_ponta_m": round(er, 6), "pes_no_lugar": bool(all(pes)) if pes else None, "ultima_pose_m": [[round(float(v), 5) for v in q] for q in P[-1]]}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
