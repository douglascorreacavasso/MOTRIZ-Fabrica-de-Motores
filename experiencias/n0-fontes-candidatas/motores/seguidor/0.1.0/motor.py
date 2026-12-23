"""SEGUIDOR: Marque o objeto no primeiro quadro e ele é recortado no vídeo inteiro."""
import numpy as np
from p_util import num, arr
def cinza(q, nome):
    a = np.asarray(q, float) if isinstance(q, list) else None
    if a is None or a.ndim not in (2, 3) or not np.isfinite(a).all() or min(a.shape[:2]) < 8 or a.shape[0] * a.shape[1] > 250000: raise ValueError(f"'{nome}' precisa ser uma imagem (linhas x colunas, com 1 ou 3 cores), de 8x8 até 250 mil pontos")
    a = a[..., None] if a.ndim == 2 else a[..., :3]; return a / 255 if a.max() > 1.5 else a
def borrar(a, r):
    for ax in (0, 1):
        p = np.concatenate([np.repeat(np.take(a, [0], ax), r + 1, ax), a, np.repeat(np.take(a, [-1], ax), r, ax)], ax); c = np.cumsum(p, ax); n = a.shape[ax]; a = (np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), ax) - np.take(c, np.arange(n), ax)) / (2 * r + 1)
    return a
def histo(q, m, B=8):
    i = np.minimum((q * B).astype(int), B - 1); k = i[..., 0]
    for c in range(1, q.shape[2]): k = k * B + i[..., c]
    h = np.bincount(k[m], minlength=B ** q.shape[2]) + 1e-3; return k, h / h.sum()
def corr(P, Mk, Q):
    """Onde o recorte se encaixa melhor: correlação normalizada, só dentro da máscara, por Fourier."""
    H, W = Q.shape[:2]; h, w = Mk.shape; s = (H + h, W + w); n = Mk.sum(); F = np.fft.rfft2; I = lambda x: np.fft.irfft2(x, s)[:H, :W]; fm = np.conj(F(Mk, s)); N = np.zeros((H, W)); D = np.zeros((H, W)); T = 0.
    for c in range(Q.shape[2]): t = (P[..., c] - (P[..., c] * Mk).sum() / n) * Mk; q = Q[..., c]; fq = F(q, s); N += I(fq * np.conj(F(t, s))); D += I(F(q * q, s) * fm) - I(fq * fm) ** 2 / n; T += (t * t).sum()
    r = N / np.sqrt(np.maximum(D, 1e-9) * T + 1e-9 * n * n); r[max(1, H - h // 2):] = -1; r[:, max(1, W - w // 2):] = -1; return r
def recorte(a, m, folga=0):
    y, x = np.nonzero(m); y0, y1, x0, x1 = max(0, y.min() - folga), y.max() + 1 + folga, max(0, x.min() - folga), x.max() + 1 + folga; return a[y0:y1, x0:x1] * 1., m[y0:y1, x0:x1] * 1., (int(y0), int(x0))
def maior(m, perto=None):
    """Fica com a mancha ligada mais importante."""
    H, W = m.shape; r = np.where(m, np.arange(1, H * W + 1).reshape(H, W), 0)
    for _ in range(H + W):
        a = r.copy(); q = np.pad(r, 1); r = np.where(m, np.maximum.reduce([r, q[2:, 1:-1], q[:-2, 1:-1], q[1:-1, 2:], q[1:-1, :-2]]), 0); r = np.where(m, r.ravel()[np.maximum(r - 1, 0)], 0)
        if (a == r).all(): break
    if not m.any(): return m
    c = np.bincount(r.ravel(), None if perto is None else perto.ravel() + 1e-3); c[0] = 0; return r == c.argmax()
def seguir(Q, M0, raio=40, memoria=6, corte=.35):
    """Lembra do objeto em vários momentos, acha onde ele foi e redesenha o contorno pela cor. Se sumiu, avisa e continua procurando."""
    B = 8 if Q[0].shape[2] > 1 else 16; m = M0.copy(); Mem = [recorte(Q[0], m)]; _, hf = histo(Q[0], m, B); per = borrar(m * 1., 6) > .02; _, hb = histo(Q[0], per & ~m, B); y, x = np.nonzero(m); pos = np.array([y.mean(), x.mean()]); vel = np.zeros(2); area = m.sum(); out = [dict(m=m, visto=True, conf=1.)]; perd = 0
    for t in range(1, len(Q)):
        q = Q[t]; mel = None; prev = pos + vel
        for P, Mk, o in Mem:
            r = corr(P, Mk, q); y, x = np.nonzero(Mk > .5); dy, dx = y.mean(), x.mean(); gy, gx = np.ogrid[:r.shape[0], :r.shape[1]]; d = np.hypot(gy + dy - prev[0], gx + dx - prev[1]); s = r - .15 * np.minimum(d / raio, 3) if perd == 0 else r; i = np.unravel_index(int(s.argmax()), s.shape)
            if mel is None or s[i] > mel[0]: mel = (float(s[i]), float(r[i]), i, Mk, (dy, dx))
        _, cf, (a, b), Mk, (dy, dx) = mel; h, w = Mk.shape; mv = np.zeros(m.shape); H, W = m.shape; hh, ww = min(h, H - a), min(w, W - b); mv[a:a + hh, b:b + ww] = Mk[:hh, :ww]; k, _z = histo(q, mv > .5, B); cor = float(np.minimum(np.bincount(k[mv > .5], minlength=len(hf)) / max((mv > .5).sum(), 1), hf).sum())
        if cf < corte - (.12 if cor > .6 else 0) or cor < .3: perd += 1; vel *= .5; out.append(dict(m=np.zeros_like(m), visto=False, conf=round(max(cf, 0.), 3))); continue
        pr = np.clip(borrar(mv, 2), .02, .98); viz = borrar(mv, 5) > .02; L = np.log(hf / hb)[k]; L = borrar(np.clip(L, -4, 4), 1); mm = viz & (np.log(pr / (1 - pr)) * 1.2 + L > 0); mm = maior(mm, mv)
        if not .4 * area < mm.sum() < 2.5 * area: mm = mv > .5
        m = mm; y, x = np.nonzero(m); p2 = np.array([y.mean(), x.mean()]); vel = .5 * vel + .5 * (p2 - pos) if perd == 0 else np.zeros(2); pos = p2; perd = 0; area = .9 * area + .1 * m.sum(); out.append(dict(m=m, visto=True, conf=round(cf, 3)))
        if cf > .6:
            _, h1 = histo(q, m, B); hf = .95 * hf + .05 * h1; _, h2 = histo(q, (borrar(m * 1., 6) > .02) & ~m, B); hb = .8 * hb + .2 * h2
            if cf < .97: Mem.append(recorte(q, m)); Mem = Mem[:1] + Mem[1:][-(memoria - 1):] if memoria > 1 else Mem[:1]
    return out
def faixas(m):
    """Máscara enxuta: [linha, começo, fim] de cada trecho cheio."""
    o = []
    for i in np.flatnonzero(m.any(1)): d = np.diff(np.r_[0, m[i].astype(int), 0]); o += [[int(i), int(a), int(b)] for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1))]
    return o
def calcular(e, p):
    L = e.get("quadros")
    if not isinstance(L, list) or not 1 <= len(L) <= 200: raise ValueError("'quadros' precisa ter de 1 a 200 imagens")
    Q = [cinza(q, "quadros") for q in L]
    if any(q.shape != Q[0].shape for q in Q): raise ValueError("todos os quadros precisam ter o mesmo tamanho")
    H, W = Q[0].shape[:2]
    if e.get("mascara") is not None:
        m = arr(e["mascara"], "mascara") > .5
        if m.shape != (H, W): raise ValueError("a máscara precisa ter o tamanho da imagem")
    else:
        c = e.get("caixa")
        if not isinstance(c, list) or len(c) != 4: raise ValueError("marque o objeto no primeiro quadro: 'mascara' ou 'caixa' [x, y, largura, altura]")
        x, y, w, h = (int(num({"c": v}, "c", 0, 1e5)) for v in c); m = np.zeros((H, W), bool); m[y:y + h, x:x + w] = True
    if m.sum() < 12 or m.all(): raise ValueError("a marcação está vazia, pequena demais ou cobre a imagem toda")
    R = seguir(Q, m, num(p, "passo_maximo", 1, 2000, 40), num(p, "memoria", 1, 30, 6, True), num(p, "certeza_minima", 0, 1, .35)); o = []
    for t, r in enumerate(R):
        d = dict(quadro=t, visto=r["visto"], certeza=r["conf"])
        if r["visto"]: y, x = np.nonzero(r["m"]); d.update(centro=[round(float(x.mean()), 2), round(float(y.mean()), 2)], caixa=[int(x.min()), int(y.min()), int(np.ptp(x)) + 1, int(np.ptp(y)) + 1], area=int(r["m"].sum()), faixas=faixas(r["m"]))
        o.append(d)
    return {"quadros": o, "sumiu_em": [d["quadro"] for d in o if not d["visto"]]}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
