"""BIELA: Inventa o mecanismo de quatro barras que faz a pata, a boca ou o braço passar pelo caminho ou pelas posições que você pede."""
import math
import numpy as np
import p_util as U, p_traco as T
def pos(A, D, a, b, c, th, ramo):
    """manivela a em A, balancim c em D, biela b: ponta B e C para cada ângulo"""
    B = A + a * np.stack([np.cos(th), np.sin(th)], -1); v = D - B; d = np.hypot(v[..., 0], v[..., 1]); k = (b * b - c * c + d * d) / (2 * np.maximum(d, 1e-12)); h2 = b * b - k * k; h = np.sqrt(np.maximum(h2, 0)); u = v / np.maximum(d, 1e-12)[..., None]; return B, B + u * k[..., None] + ramo * np.stack([-u[..., 1], u[..., 0]], -1) * h[..., None], h2 >= 0
def tipo(a, b, c, d):
    s = sorted([a, b, c, d]); g = s[0] + s[3] - s[1] - s[2]
    if g > 1e-9 * s[3]: return "balança dos dois lados (nada dá volta inteira)", False
    return ("dupla manivela", True) if d == s[0] else ("manivela e balancim", True) if a == s[0] else ("balancim e manivela (gire pelo outro lado)", False) if c == s[0] else ("só a biela dá a volta", False)
def calcular(e, p):
    rng = np.random.default_rng(U.num(p, "semente", 0, 2 ** 31, 1, True)); av = []
    if e.get("posicoes") is not None:
        # três posições da peça: o centro que cada pino percorre é o centro de um círculo
        Q = [U.vetor(q, "posicoes", 3) for q in U.lista(e, "posicoes", 3, 3)]; pin = [np.array(U.vetor(q, "pinos", 2)) for q in U.lista(e, "pinos", 2, 2)]; mv = []
        for u in pin: mv.append(np.array([[x + u[0] * math.cos(math.radians(g)) - u[1] * math.sin(math.radians(g)), y + u[0] * math.sin(math.radians(g)) + u[1] * math.cos(math.radians(g))] for x, y, g in Q]))
        cen = []
        for q in mv:
            M_ = 2 * (q[1:] - q[0]); 
            if abs(np.linalg.det(M_)) < 1e-6 * max(np.abs(M_).max() ** 2, 1e-12): raise ValueError("um dos pinos anda em linha reta nas três posições: mude o pino de lugar")
            cen.append(np.linalg.solve(M_, (q[1:] ** 2).sum(1) - (q[0] ** 2).sum()))
        A, D = cen; a, c = np.hypot(*(mv[0][0] - A)), np.hypot(*(mv[1][0] - D)); b = np.hypot(*(pin[0] - pin[1])); ths = np.unwrap([math.atan2(*(q - A)[::-1]) for q in mv[0]]); lado = [np.sign(np.cross(np.r_[D - B, 0], np.r_[C - B, 0])[2]) for B, C in zip(*mv)]; mesmo = len(set(lado)) == 1; ramo = lado[0]; tt = np.linspace(ths[0], ths[1], 200), np.linspace(ths[1], ths[2], 200); ordem = (ths[1] - ths[0]) * (ths[2] - ths[1]) > 0; ok = mesmo and all(pos(A, D, a, b, c, t, ramo)[2].all() for t in tt); erro = max(float(np.hypot(*(pos(A, D, a, b, c, np.array([ths[i]]), lado[i])[1][0] - mv[1][i]))) for i in range(3)); lp = (0., 0.); alvo = None
        if not mesmo: av.append("O mecanismo teria de ser desmontado entre as posições: troque os pinos.")
        elif not ok: av.append("Ele trava no caminho entre as posições.")
        if not ordem: av.append("As posições não saem na ordem pedida girando para um lado só.")
        faixa = (float(min(ths)), float(max(ths))); ap = ok and ordem
    else:
        alvo = np.array([U.vetor(q, "caminho", 2) for q in U.lista(e, "caminho", 4, 200)]); m0 = alvo.mean(0); S = float(np.sqrt(((alvo - m0) ** 2).sum(1).mean())); Y = (alvo - m0) / max(S, 1e-9); fech = bool(e.get("fechado", True)); Y = T.passo_igual(Y, 36) if fech else np.stack([np.interp(np.linspace(0, 1, 36), np.linspace(0, 1, len(Y)), Y[:, i]) for i in (0, 1)], 1)
        if S < 1e-9: raise ValueError("o caminho não sai do lugar")
        th = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        def curva(x):
            A, D = x[..., None, 0:2], x[..., None, 2:4]; a, b, c = (np.exp(x[..., i:i + 1]) for i in (4, 5, 6)); B = A + a[..., None] * np.stack([np.cos(th), np.sin(th)], -1); v = D - B; d = np.hypot(v[..., 0], v[..., 1]); k = (b * b - c * c + d * d) / (2 * np.maximum(d, 1e-9)); h2 = b * b - k * k; h = np.sqrt(np.maximum(h2, 1e-12)); u = v / np.maximum(d, 1e-9)[..., None]; w = np.stack([-u[..., 1], u[..., 0]], -1); C = B + u * k[..., None] + w * h[..., None]; q = (C - B) / b[..., None]; P = B + q * x[..., None, 7:8] + np.stack([-q[..., 1], q[..., 0]], -1) * x[..., None, 8:9]; return P, np.maximum(-h2, 0).max(-1)
        def custo(x):
            P, ruim = curva(x); a, b, c = (np.exp(x[..., i]) for i in (4, 5, 6)); g = np.hypot(x[..., 0] - x[..., 2], x[..., 1] - x[..., 3]); duro = .3 * sum(np.maximum(np.abs((b * b + c * c - (g + s * a) ** 2) / (2 * b * c)) - .82, 0) for s in (1, -1)); d = ((P[..., :, None, :] - Y[None, None]) ** 2).sum(-1); ida = d.min(-2).mean(-1); volta = d.min(-1).mean(-1) if fech else 0; return ida + volta + 5 * ruim + duro + .0005 * (np.exp(x[..., 4:7]) ** 2).sum(-1)
        n = U.num(p, "populacao", 40, 1500, 240, True); lo = np.array([-4, -4, -4, -4, -1.6, -.5, -.5, -4, -4.]); hi = np.array([4, 4, 4, 4, 1.2, 1.8, 1.8, 4, 4.]); X = lo + rng.random((n, 9)) * (hi - lo); f = custo(X)
        for it in range(U.num(p, "geracoes", 20, 2000, 150, True)):
            i = rng.integers(0, n, (3, n)); mel = X[f.argsort()[:max(4, n // 12)]][rng.integers(0, max(4, n // 12), n)]; F = rng.uniform(.4, .9, (n, 1)); V = X + F * (mel - X) + F * (X[i[0]] - X[i[1]]); V = np.where(rng.random((n, 9)) < .85, V, X); g = custo(V); k = g < f; X[k], f[k] = V[k], g[k]
        x = X[f.argmin()]; A, D = x[0:2] * S + m0, x[2:4] * S + m0; a, b, c = np.exp(x[4:7]) * S; lp = (float(x[7] * S), float(x[8] * S)); ramo = 1; P, _ = curva(x[None]); erro = float(T.dist(Y, T.passo_igual(P[0], 720)).mean() * S); faixa = (0., 2 * math.pi); d_ = np.hypot(*(D - A)); ap = erro < .05 * S and tipo(a, b, c, d_)[1]
        if not ap: av.append("O caminho pedido não saiu bem com quatro barras: simplifique o desenho ou aceite o erro.")
    d = float(np.hypot(*(D - A))); nome, volta = tipo(a, b, c, d); th = np.linspace(*faixa, 121); B, C, ok = pos(A, D, a, b, c, th, ramo); q = (C - B) / b; Pc = B + q * lp[0] + np.stack([-q[:, 1], q[:, 0]], 1) * lp[1]; v1, v2 = B - C, D - C; tr = np.degrees(np.arccos(np.clip((v1 * v2).sum(1) / (b * c), -1, 1))); tr = np.minimum(tr, 180 - tr); tm = float(tr[ok].min()) if ok.any() else 0.
    if tm < 30: av.append(f"Ângulo de transmissão chega a {tm:.0f}°: abaixo de 30° o movimento fica duro.")
    pts = np.vstack([B, C, Pc, [A, D]]); x0, y0 = pts.min(0); x1, y1 = pts.max(0); g = .08 * max(x1 - x0, y1 - y0); ln = lambda q, cor, w: f'<polyline fill="none" stroke="{cor}" stroke-width="{g * w:.3f}" points="' + " ".join(f"{x:.3f},{-y:.3f}" for x, y in q) + '"/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0 - g:.3f} {-y1 - g:.3f} {x1 - x0 + 2 * g:.3f} {y1 - y0 + 2 * g:.3f}">' + (ln(np.vstack([alvo, alvo[:1]]) if e.get("fechado", True) else alvo, "#c62828", .12) if alvo is not None else "") + ln(Pc, "#1565c0", .08) + ln([A, B[0], C[0], D], "#111", .2) + ln([B[0], Pc[0], C[0]], "#777", .1) + "</svg>"
    r = lambda v: [round(float(x), 4) for x in v]
    return {"pinos_fixos": [r(A), r(D)], "manivela_mm": round(float(a), 4), "biela_mm": round(float(b), 4), "balancim_mm": round(float(c), 4), "base_mm": round(d, 4), "ponto_na_biela": r(lp), "tipo": nome, "da_volta_inteira": volta, "erro_mm": round(erro, 4), "transmissao_minima_graus": round(tm, 2), "faixa_graus": [round(math.degrees(v), 2) for v in faixa], "percurso": np.round(Pc, 3).tolist(), "aprovado": bool(ap and tm >= 20), "avisos": av, "svg": svg}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
