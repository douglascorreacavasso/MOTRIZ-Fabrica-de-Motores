"""VERNIZ: Descobre cor, aspereza e metal de um material por fotos, e gera o material pronto para programas 3D."""
import math
from xml.sax.saxutils import quoteattr
import numpy as np
from p_util import num, vetor, lista
def brilho(nl, nv, nh, vh, cor, rug, met, F0=.04):
    """Reflexo de superfície real (GGX, Smith, Fresnel): o mesmo dos motores de jogo."""
    a2 = np.maximum(rug, .03) ** 4; D = a2 / (math.pi * (nh * nh * (a2 - 1) + 1) ** 2); G = .5 / (nl * np.sqrt(nv * nv * (1 - a2) + a2) + nv * np.sqrt(nl * nl * (1 - a2) + a2) + 1e-9); f0 = F0 * (1 - met) + np.asarray(cor) * met; F = f0 + (1 - f0) * (1 - vh)[..., None] ** 5; return ((1 - F) * (1 - met) * np.asarray(cor) / math.pi + F * (D * G)[..., None]) * nl[..., None]
def angulos(L, V, N):
    u = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12); L, V, N = u(L), u(V), u(N); H = u(L + V); d = lambda a, b: np.clip((a * b).sum(-1), 1e-4, 1); return d(N, L), d(N, V), d(N, H), d(V, H)
def ajustar(A, Y, W, forca=math.pi):
    """Para cada par aspereza/metal acha a cor na hora; o par é escolhido por varredura e depois por passos menores."""
    def tenta(r, m):
        c = np.full(3, .5)
        z = brilho(*A, np.zeros(3), r, m) * forca; u = brilho(*A, np.ones(3), r, m) * forca - z
        c = np.clip((W * u * (Y - z)).sum(0) / np.maximum((W * u * u).sum(0), 1e-12), 0, 1); return float((W * (z + u * c - Y) ** 2).sum() / W.sum()), c
    # quase linear na cor: a mistura (1-F) com cor muda pouco; confere no fim com a conta cheia
    def cheio(r, m, c): return float((W * (brilho(*A, c, r, m) * forca - Y) ** 2).sum() / W.sum())
    S = [(tenta(r, m)[0], r, m) for r in np.linspace(.05, 1, 20) for m in np.linspace(0, 1, 6)]; S.sort(); mel = None
    for e0, r, m in S[:4]:
        c = tenta(r, m)[1]; x = np.r_[r, m, c]; f = lambda x: cheio(x[0], x[1], x[2:]); v = f(x); h = .12
        while h > 2e-4:
            ok = False
            for i in range(5):
                for s in (h, -h):
                    y = x.copy(); y[i] = np.clip(y[i] + s, .03 if i == 0 else 0, 1)
                    if i < 2: y[2:] = tenta(y[0], y[1])[1]
                    q = f(y)
                    if q < v - 1e-15: x, v, ok = y, q, True
            if not ok: h /= 2
        if mel is None or v < mel[0]: mel = (v, x)
    return mel
lin = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def mtlx(nome, cor, r, m):
    n = "".join(q if q.isalnum() else "_" for q in nome) or "material"; c = ", ".join(f"{x:.4f}" for x in cor); return f'<?xml version="1.0"?>\n<materialx version="1.38" colorspace="lin_rec709">\n  <standard_surface name={quoteattr("SR_" + n)} type="surfaceshader">\n    <input name="base" type="float" value="1.0" />\n    <input name="base_color" type="color3" value="{c}" />\n    <input name="metalness" type="float" value="{m:.4f}" />\n    <input name="specular_roughness" type="float" value="{r:.4f}" />\n    <input name="specular_IOR" type="float" value="1.5" />\n  </standard_surface>\n  <surfacematerial name={quoteattr(n)} type="material">\n    <input name="surfaceshader" type="surfaceshader" nodename={quoteattr("SR_" + n)} />\n  </surfacematerial>\n</materialx>\n'
def bola(cor, r, m, n=48, luz=(-.5, .6, .7)):
    y, x = np.mgrid[1:-1:n * 1j, -1:1:n * 1j]; z = np.sqrt(np.maximum(1 - x * x - y * y, 0)); N = np.stack([x, y, z], -1); q = brilho(*angulos(np.broadcast_to(np.array(luz, float), N.shape), np.broadcast_to(np.array([0, 0, 1.]), N.shape), N), cor, r, m) * math.pi * ((N @ np.array(luz)) > 0)[..., None] + .04 * np.asarray(cor); return np.where((x * x + y * y < 1)[..., None], np.clip(srgb(q), 0, 1), .12)
def calcular(e, p):
    if e.get("medidas") is not None:
        Z = lista(e, "medidas", 4, 20000); L, V, N = (np.array([vetor(z.get(k, d), k, 3) for z in Z]) for k, d in (("luz", None), ("camera", None), ("lado", [0, 0, 1]))); C = np.array([vetor(z.get("cor"), "cor", 3) for z in Z]); C = lin(C / 255 if C.max() > 1.5 else C) if not p.get("cor_linear", False) else C; A = angulos(L, V, N)
        if len(np.unique(np.round(A[2], 3))) < 4: raise ValueError("as medidas têm todas o mesmo ângulo; mova a luz ou a câmera")
        W = (1 / (C.mean(1, keepdims=True) + .05)); v, x = ajustar(A, C, W, num(p, "forca_da_luz", .01, 1000, 1.) * math.pi); r, m, c = float(x[0]), float(x[1]), x[2:]; er = math.sqrt(max(v, 0)); o = {"erro": round(er, 5), "viu_o_brilho": bool(A[2].max() > .97), "encaixou": er < .1}
    else: c = np.array(vetor(e.get("cor"), "cor", 3)); c = lin(c / 255 if c.max() > 1.5 else c); r = num(e, "aspereza", 0, 1, .5); m = num(e, "metal", 0, 1, 0); o = {}
    o.update(cor=[round(float(q), 4) for q in srgb(c)], cor_linear=[round(float(q), 4) for q in c], aspereza=round(r, 4), metal=round(m, 4), tipo="metal" if m > .6 else "plástico brilhante" if r < .35 else "acetinado" if r < .6 else "fosco", arquivo_mtlx=mtlx(str(e.get("nome", "material"))[:60], c, r, m)); n = num(p, "previa", 0, 256, 0, True)
    if n: o["bola"] = np.rint(bola(c, r, m, n) * 255).astype(int).tolist()
    return o

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
