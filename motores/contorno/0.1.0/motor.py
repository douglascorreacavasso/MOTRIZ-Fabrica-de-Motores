"""CONTORNO: Transforma figura ou foto em desenho de verdade: retas, arcos e círculos, com medida, pronto para cortar ou modelar."""
import math
import numpy as np
import p_util as U, p_img as I, p_traco as T
def calcular(e, p):
    a = I.imagem(e.get("imagem")).astype(float); g = I.cinza(a) if a.ndim == 3 else a; esc = U.num(e, "largura_mm", 0, 1e6, 0); lim = U.num(p, "corte", 0, 254, 0); tol = U.num(p, "tolerancia_px", .05, 50, .6); esc_claro = e.get("objeto_claro")
    if lim <= 0:
        # Otsu: o corte que melhor separa claro e escuro
        h = np.bincount(np.clip(g, 0, 255).astype(int).ravel(), minlength=256).astype(float); w = np.cumsum(h); s = np.cumsum(h * np.arange(256)); den = w * (w[-1] - w); v = np.where(den > 0, (s[-1] * w - s * w[-1]) ** 2 / np.maximum(den, 1e-9), 0); k = np.flatnonzero(v >= v.max() * (1 - 1e-9)); lim = float(k.mean()) + .5
    if g.max() - g.min() < 2: raise ValueError("a imagem é de uma cor só: não há figura para traçar")
    b = np.r_[g[0], g[-1], g[:, 0], g[:, -1]]; claro = bool(esc_claro) if isinstance(esc_claro, bool) else bool(np.median(b) < lim); lo, hi = float(np.median(g[g < lim])), float(np.median(g[g >= lim])); G = np.clip((g - lo) / max(hi - lo, 1e-9), 0, 1); G = G if claro else 1 - G; meio = (lim - lo) / max(hi - lo, 1e-9) if lim else .5
    C = [c for c in T.nivel(G, .5) if abs(T.area(c)) >= U.num(p, "area_minima_px", 0, 1e9, 12)]
    if not C: raise ValueError("nenhuma figura encontrada")
    fora = np.sign(T.area(C[0])); x0, y0 = np.vstack(C).min(0); x1, y1 = np.vstack(C).max(0); k = esc / (x1 - x0) if esc else 1.; M = lambda q: (np.asarray(q) - [x0, y1]) * [k, -k]; ent, figs, svg, ar = [], [], [], 0
    for c in C[:400]:
        L = np.hypot(*(c - np.roll(c, 1, 0)).T).sum(); d = T.passo_igual(c, int(min(max(24, L), 3000))); q = T.ajustar(M(d), tol * k); s = T.area(c) * fora * k * k; ar += s; figs.append({"tipo": "furo" if s < 0 else "figura", "area": round(abs(s), 3), "perimetro": round(float(L * k), 3), "pecas": q}); cam = "FURO" if s < 0 else "CORTE"
        for r in q:
            if r["tipo"] == "circulo": ent.append(("C", cam, *r["centro"], r["raio"])); X, Y, R = *r["centro"], r["raio"]; svg.append(f"M{X - R:.3f} {-Y:.3f}a{R:.3f} {R:.3f} 0 1 0 {2 * R:.3f} 0a{R:.3f} {R:.3f} 0 1 0 {-2 * R:.3f} 0Z")
            elif r["tipo"] == "reta": ent.append(("L", cam, *r["de"], *r["ate"]))
            else: a0, a1 = r["angulo_inicio"], r["angulo_fim"]; ent.append(("A", cam, *r["centro"], r["raio"], *((a0, a1) if a1 > a0 else (a1, a0))))
        if q[0]["tipo"] != "circulo":
            z = f"M{q[0]['de'][0]:.3f} {-q[0]['de'][1]:.3f}"
            for r in q: z += f"L{r['ate'][0]:.3f} {-r['ate'][1]:.3f}" if r["tipo"] == "reta" else f"A{r['raio']:.3f} {r['raio']:.3f} 0 {int(abs(r['angulo_fim'] - r['angulo_inicio']) > 180)} {int(r['angulo_fim'] < r['angulo_inicio'])} {r['ate'][0]:.3f} {-r['ate'][1]:.3f}"
            svg.append(z + "Z")
    for f in figs:
        for r in f["pecas"]:
            for n, v in r.items(): r[n] = [round(x, 4) for x in v] if isinstance(v, list) else round(v, 4) if isinstance(v, float) else v
    w, h = (x1 - x0) * k, (y1 - y0) * k; m = np.vstack([T.passo_igual(C[0], 600)]); cx = (m[:, 0].min() + m[:, 0].max()) / 2; sim = T.dist(m * [-1, 1] + [2 * cx, 0], m).mean() / max(x1 - x0, 1); n = sum(len(f["pecas"]) for f in figs)
    return {"figuras": figs, "largura": round(w, 3), "altura": round(h, 3), "unidade": "mm" if esc else "px", "area": round(ar, 3), "pecas_total": n, "pontos_antes": sum(map(len, C)), "simetrica": bool(sim < .01), "desvio_simetria_pct": round(100 * float(sim), 2), "corte_usado": round(lim, 1),
            "svg": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {-h:.3f} {w:.3f} {h:.3f}"' + (f' width="{w:.3f}mm" height="{h:.3f}mm"' if esc else "") + f'><path fill="none" stroke="#000" stroke-width="{max(w, h) / 500:.4f}" d="{"".join(svg)}"/></svg>', "dxf": T.dxf(ent)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
