"""CAMADA: Impressora virtual: lê o G-code e diz tempo, material e onde vai sair plástico no ar."""
import math, re
import numpy as np
from p_util import num
PAL = re.compile(r"([A-Za-z])\s*(-?\d*\.?\d+)")
def ler(g):
    """Lê o G-code e devolve os trechos: x0 y0 z0 x1 y1 z1 filamento velocidade tipo. Arco vira pedacinhos."""
    if not isinstance(g, str) or not g.strip(): raise ValueError("'gcode' precisa ser um texto")
    if len(g) > 30_000_000: raise ValueError("arquivo grande demais; mande só um pedaço")
    P = np.zeros(4); ab = True; eab = True; F = 1500.; S = []; av = {}; un = 1.; tip = "?"; temp = []; larg = None; des = np.zeros(3)
    def avisa(k): av[k] = av.get(k, 0) + 1
    for l in g.splitlines():
        if ";" in l:
            l, c = l.split(";", 1); m = re.match(r"\s*(?:TYPE|FEATURE):\s*(.+)", c)
            if m: tip = m[1].strip()
        W = PAL.findall(l)
        if not W: continue
        k = W[0][0].upper() + (str(int(float(W[0][1]))) if float(W[0][1]) == int(float(W[0][1])) else W[0][1]); V = {a.upper(): float(b) for a, b in W[1:]}
        if k in ("G0", "G1", "G2", "G3"):
            F = V.get("F", F / un) * un; N = P.copy()
            for i, a in enumerate("XYZ"):
                if a in V: N[i] = V[a] * un + des[i] if ab else P[i] + V[a] * un
            if "E" in V: N[3] = V["E"] * un if eab else P[3] + V["E"] * un
            de = N[3] - P[3]
            if k in ("G2", "G3") and ("I" in V or "J" in V):
                c = P[:2] + [V.get("I", 0) * un, V.get("J", 0) * un]; r = np.linalg.norm(P[:2] - c); a0 = math.atan2(*(P[:2] - c)[::-1]); a1 = math.atan2(*(N[:2] - c)[::-1]); d = (a1 - a0) % (2 * math.pi) if k == "G3" else -((a0 - a1) % (2 * math.pi)); d = d if abs(d) > 1e-9 else 2 * math.pi * (1 if k == "G3" else -1); n = max(2, int(abs(d) * r / .5)); Q = P.copy()
                for i in range(1, n + 1): R = np.r_[c + r * np.array([math.cos(a0 + d * i / n), math.sin(a0 + d * i / n)]), P[2] + (N[2] - P[2]) * i / n]; S.append((*Q[:3], *R, de / n, F / 60, tip)); Q[:3] = R
            else:
                if k in ("G2", "G3"): avisa("arco com R: tratei como linha reta")
                S.append((*P[:3], *N[:3], de, F / 60, tip))
            P = N
        elif k == "G90": ab = True; eab = True
        elif k == "G91": ab = False; eab = False
        elif k == "M82": eab = True
        elif k == "M83": eab = False
        elif k == "G92":
            for i, a in enumerate("XYZ"):
                if a in V: des[i] = P[i] - V[a] * un
            if "E" in V: P[3] = V["E"] * un
            elif not V: des = P[:3].copy(); P[3] = 0
        elif k == "G28": P[:3] = 0; des[:] = 0
        elif k == "G20": un = 25.4
        elif k == "G21": un = 1.
        elif k in ("M104", "M109") and "S" in V: temp.append(V["S"])
    if not S: raise ValueError("não achei movimento nenhum neste G-code")
    return S, av, temp
def tempo(L, V, ace, canto=5.):
    """Tempo com aceleração: a máquina olha para a frente e para trás, como o firmware."""
    n = len(L); D = np.maximum(np.linalg.norm(L, axis=1), 1e-12); U = L / D[:, None]; vj = np.zeros(n + 1); cs = np.clip((U[1:] * U[:-1]).sum(1), -1, 1); s = np.sqrt(np.maximum((1 - cs) / 2, 1e-12)); vj[1:-1] = np.minimum(np.minimum(V[1:], V[:-1]), canto / (2 * s))
    vj = vj.tolist(); d = D.tolist(); a2 = 2 * ace
    for i in range(n): vj[i + 1] = min(vj[i + 1], math.sqrt(vj[i] ** 2 + a2 * d[i]))
    for i in range(n - 1, -1, -1): vj[i] = min(vj[i], math.sqrt(vj[i + 1] ** 2 + a2 * d[i]))
    a, b = np.array(vj[:-1]), np.array(vj[1:]); pk = np.minimum(V, np.sqrt((a2 * D + a * a + b * b) / 2)); return (pk - a) / ace + (pk - b) / ace + np.maximum(D - (2 * pk * pk - a * a - b * b) / a2, 0) / pk
def imprimir(S, bico, fil, cel, ace, densid, vazmax):
    A = np.array([s[:8] for s in S], float); D = A[:, 3:6] - A[:, :3]; dl = np.linalg.norm(D, axis=1); dE = A[:, 6]; move = dl > 1e-9; t = np.zeros(len(A)); t[move] = tempo(D[move], np.maximum(A[move, 7], .1), ace); t[~move] = np.abs(dE[~move]) / np.maximum(A[~move, 7], .1); ex = (dE > 1e-9) & (np.hypot(D[:, 0], D[:, 1]) > 1e-6); ar = math.pi * fil * fil / 4
    if not ex.any(): raise ValueError("este G-code não deposita material nenhum")
    zs = np.unique(np.round(A[ex, 5], 3)); af = np.searchsorted(zs, np.round(A[:, 5], 3)); h = np.diff(np.r_[0, zs]); lo = np.minimum(A[ex, :2], A[ex, 3:5]).min(0) - 2 * bico; hi = np.maximum(A[ex, :2], A[ex, 3:5]).max(0) + 2 * bico; n = np.ceil((hi - lo) / cel).astype(int) + 1; ap = []; info = []; cam = {}
    if n.prod() > 4_000_000: cel *= math.sqrt(n.prod() / 4e6); n = np.ceil((hi - lo) / cel).astype(int) + 1
    ant = None; soltos = 0.; tot = 0.; onde = []; vaz = np.where(ex, dE * ar / np.maximum(t, 1e-9), 0)
    for k, z in enumerate(zs):
        I = np.flatnonzero(ex & (af == k)); G = np.zeros(n, bool); sol = 0.
        for i in I:
            v = dE[i] * ar; w = min(max(v / (dl[i] * max(h[k], .02)), .1), 4 * bico); m = max(2, int(dl[i] / cel) + 1); u = np.linspace(0, 1, m)[:, None]; q = A[i, :2] + u * D[i, :2]; ij = np.rint((q - lo) / cel).astype(int)
            if ant is not None: f = 1 - float(ant[ij[:, 0], ij[:, 1]].mean()); sol += f * dl[i]; tot += dl[i]
            r = max(0, int(w / 2 / cel)); nn = np.array([-D[i, 1], D[i, 0]]) / max(np.hypot(*D[i, :2]), 1e-9)
            for o in np.arange(-r, r + 1) * cel: a = np.rint((q + nn * o - lo) / cel).astype(int); a = np.clip(a, 0, n - 1); G[a[:, 0], a[:, 1]] = True
        c = float(dl[I].sum())
        if ant is not None and sol > .3 * c and sol > 3: onde.append({"altura_mm": round(float(z), 3), "no_ar_mm": round(sol, 2), "no_ar_pct": round(100 * sol / c, 1)})
        soltos += sol; B = G.copy(); ant = B | np.roll(B, 1, 0) | np.roll(B, -1, 0) | np.roll(B, 1, 1) | np.roll(B, -1, 1); info.append((float(z), float(h[k]), float(G.sum() * cel * cel), float(t[af == k].sum()), c))
    vol = float(np.maximum(dE, 0).sum() * ar); liq = float(dE[ex].sum() * ar); return dict(A=A, t=t, ex=ex, zs=zs, info=info, onde=onde, soltos=soltos, volume=liq, filamento=float(dE.sum()), gramas=float(dE.sum()) * ar * densid / 1000, vazao=float(np.percentile(vaz[ex], 99)), recuos=int(((dE < 0) & ~ex).sum()), lo=lo + 2 * bico, hi=hi - 2 * bico, vaz=vaz, estoura=float(t[vaz > vazmax * 1.02].sum()))
def calcular(e, p):
    S, av, temp = ler(e.get("gcode")); bico = num(p, "bico_mm", .1, 2, .4); r = imprimir(S, bico, num(p, "filamento_mm", 1, 3.5, 1.75), num(p, "casa_mm", .05, 2, .2), num(p, "aceleracao", 10, 50000, 1500), num(p, "densidade_g_cm3", .5, 10, 1.24), num(p, "vazao_max_mm3_s", .5, 100, 12)); fino = [x for x in r["info"] if x[3] < num(p, "tempo_min_camada_s", 0, 100, 5)]; P = []
    if r["onde"]: P.append("há camada saindo no ar, sem nada embaixo")
    if r["estoura"] > 1: P.append("o bico não derrete tão rápido: diminua a velocidade")
    if fino: P.append("camadas rápidas demais: o plástico não esfria")
    if any(x[1] > .8 * bico for x in r["info"][1:]): P.append("camada alta demais para este bico")
    c = num(e, "custo_kg", 0, 1e6, 0); T = float(r["t"].sum()); return {"tempo_min": round(T / 60, 2), "filamento_m": round(r["filamento"] / 1000, 4), "gramas": round(r["gramas"], 3), "custo_material": round(r["gramas"] / 1000 * c, 2), "volume_mm3": round(r["volume"], 2), "camadas": len(r["info"]), "tamanho_mm": [round(float(x), 3) for x in np.r_[r["hi"] - r["lo"], r["zs"][-1]]], "vazao_pico_mm3_s": round(r["vazao"], 2), "recuos": r["recuos"], "no_ar_mm": round(r["soltos"], 2), "camadas_no_ar": r["onde"][:50], "problemas": P, "avisos": av, "temperaturas": sorted(set(temp))}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
