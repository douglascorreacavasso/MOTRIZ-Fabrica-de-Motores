"""ALVORADA: Junta fotos claras e escuras da mesma cena numa só, sem estourar o céu nem perder a sombra. Alinha a mão tremida sozinha."""
import numpy as np
import p_util as U, p_img as I
def _r(a):
    k = np.array([1, 4, 6, 4, 1]) / 16
    for ax in (0, 1): q = np.pad(a, [(2, 2) if i == ax else (0, 0) for i in range(a.ndim)], "symmetric"); a = sum(c * np.take(q, range(i, i + a.shape[ax]), ax) for i, c in enumerate(k))
    return a
def _sobe(a, s):
    b = np.zeros(s[:2] + a.shape[2:]); w = np.zeros(s[:2] + (1,) * (a.ndim - 2)); b[::2, ::2] = a; w[::2, ::2] = 1; return _r(b) / _r(w)
def _melhor(c, r, q):
    """Entre os picos da correlação, fica com o que mais concorda na área comum; empate vai para o menor deslocamento."""
    H, W = c.shape; my, mx = H // 8, W // 8; ys, xs = np.unravel_index(np.argsort(c.ravel())[-12:], c.shape); K = {(0, 0)}
    for y, x in zip(ys, xs): y, x = (int(y) + H // 2) % H - H // 2, (int(x) + W // 2) % W - W // 2; K |= {(y, x), (y, 0), (0, x)}
    def nota(k):
        y, x = k; a = r[max(y, 0):H + min(y, 0), max(x, 0):W + min(x, 0)]; b = q[max(-y, 0):H + min(-y, 0), max(-x, 0):W + min(-x, 0)]; return float((a == b).mean()) - .0005 * (abs(y) + abs(x))
    return max((k for k in K if abs(k[0]) <= my and abs(k[1]) <= mx), key=nota)
def calcular(e, p):
    """Funde fotos claras e escuras da mesma cena: cada ponto vem da foto em que ele está mais nítido e bem exposto."""
    L = [I.imagem(v, f"foto {i + 1}") / 255 for i, v in enumerate(U.lista(e, "fotos", 1, 12))]
    if len({a.shape for a in L}) > 1: raise ValueError("todas as fotos precisam ter o mesmo tamanho")
    if len(L) == 1:   # uma foto só: fabrica as exposições que faltam em luz linear
        lin = L[0] ** 2.2; L = [np.clip(lin * k, 0, 1) ** (1 / 2.2) for k in (.4, 1, 2.5, 6)]
    H, W = L[0].shape[:2]; desl = []
    if len(L) > 1 and e.get("alinhar", True) and min(H, W) >= 32 and len(U.lista(e, "fotos", 1, 12)) > 1:
        ref = I.cinza(L[len(L) // 2]); jan = np.hanning(H)[:, None] * np.hanning(W); vale = lambda v: .03 < v < .97
        for i, a in enumerate(L):   # correlação de fase no mapa claro/escuro num corte que as duas fotos enxergam, que não muda com a exposição
            g = I.cinza(a); z = next((z for z in (.5, .35, .65, .2, .8, .1, .9) if vale(np.quantile(ref, z)) and vale(np.quantile(g, z))), .5); r, q = np.sign(ref - np.quantile(ref, z)), np.sign(g - np.quantile(g, z)); f = np.fft.fft2(r * jan) * np.conj(np.fft.fft2(q * jan)); c = np.fft.ifft2(f / (np.abs(f) + 1e-9)).real; y, x = _melhor(c, r, q); desl.append([x, y]); yy = np.clip(np.arange(H) - y, 0, H - 1); xx = np.clip(np.arange(W) - x, 0, W - 1); L[i] = a[yy][:, xx]
    s = U.num(p, "ponto_bom", .1, .9, .5); P = []
    for a in L: g = I.cinza(a); c = np.abs(4 * g - np.roll(g, 1, 0) - np.roll(g, -1, 0) - np.roll(g, 1, 1) - np.roll(g, -1, 1)); P.append((c + .01) * (a.std(2) + .01) * np.exp(-((a - s) ** 2).sum(2) / .08) + 1e-12)
    P = np.array(P); P /= P.sum(0); n = max(1, int(np.log2(min(H, W))) - 2); som = None
    for a, w in zip(L, P):
        G, Q, py = a, w[..., None], []
        for _ in range(n):
            g2 = _r(G)[::2, ::2]; py.append((G - _sobe(g2, G.shape)) * Q); G, Q = g2, _r(Q)[::2, ::2]
        py.append(G * Q); som = py if som is None else [x + y for x, y in zip(som, py)]
    o = som[-1]
    for l in som[-2::-1]: o = _sobe(o, l.shape) + l
    m = np.clip(o, 0, 1); q = lambda a: round(float(((I.cinza(a) > .03) & (I.cinza(a) < .97)).mean() * 100), 2)
    return {"imagem_png": I.png(m * 255), "largura": W, "altura": H, "aproveitado_pct": q(m), "melhor_foto_sozinha_pct": max(q(a) for a in L), "deslocamentos": desl, "brilho_medio": round(float(I.cinza(m).mean() * 255), 2)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
