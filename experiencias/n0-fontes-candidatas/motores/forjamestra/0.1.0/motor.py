"""FORJAMESTRA: Megazord de impressão: escolhe a posição que aguenta a carga e gasta menos, e monta a fila das impressoras.
Montado com peças de: lapidador, esforco, escala."""
import numpy as np
from p_util import num, arr, lista
from p_esforco import analisar, voxel, EIX
from p_lapidador import simplificar, volume, fechada, desvio
from p_escala import otimizar
def calcular(e, p):
    """LAPIDADOR enxuga a malha, ESFORCO testa a peça em pé e deitada, ESCALA distribui as cópias nas impressoras."""
    V = arr(e.get("vertices"), "vertices"); F = arr(e.get("faces"), "faces").astype(int)
    if V.shape[1] != 3 or F.shape[1] != 3 or F.min() < 0 or F.max() >= len(V): raise ValueError("'faces' precisa ter 3 vértices que existem")
    if not fechada(F): raise ValueError("a malha não é fechada: conserte antes, senão não há dentro e fora")
    if volume(V, F) < 0: F = F[:, ::-1]
    nf = len(F); des = 0.; mx = num(p, "faces_max", 12, 100000, 2000, True)
    if nf > mx: W, G, _ = simplificar(V, F, mx); des = float(desvio(W, G, V[np.linspace(0, len(V) - 1, 200).astype(int)]).max()); V, F = W, G
    V = V - V.min(0); T = V.max(0); h = num(p, "casa_mm", .05, 100, float(max((T.prod() / 40000) ** (1 / 3), min(T.min() / 6, (T.prod() / 3000) ** (1 / 3))))); O = voxel(V, F, h); E = num(p, "rigidez_mpa", 1, 1e6, 2300.); lim = num(p, "resistencia_mpa", .1, 1e5, 45.); k = num(p, "cola_entre_camadas", .05, 1, .55); dens = num(p, "densidade_g_cm3", .1, 20, 1.24); vz = num(p, "vazao_mm3_s", .1, 200, 8.); cam = num(p, "camada_mm", .04, 1, .2); mesa = p.get("mesa_mm", [220, 220, 250]); v = volume(V, F); alvo = num(p, "folga_de_seguranca", 1, 20, 2.); N = V[F]; nr = np.cross(N[:, 1] - N[:, 0], N[:, 2] - N[:, 0]); A = np.linalg.norm(nr, axis=1) / 2; un = nr / np.maximum(2 * A[:, None], 1e-15); R = []
    for ax, c in EIX.items():
        u, s, el, vm, sep, q, res = analisar(O, h, E, .35, lim, lim * k, e.get("preso_em"), lista(e, "forcas", 1, 50), c); alt = T[c]; outros = [T[i] for i in range(3) if i != c]; cabe = alt <= mesa[2] and (outros[0] <= mesa[0] and outros[1] <= mesa[1] or outros[1] <= mesa[0] and outros[0] <= mesa[1])
        for sin in (1, -1):
            z = V[F][:, :, c].mean(1) * sin; base = z.min(); emc = (un[:, c] * sin < -.7071) & (z > base + cam); sup = float((A * -un[:, c] * sin * (z - base))[emc].sum()) * .15; pe = float(A[(un[:, c] * sin < -.99) & (z <= base + cam)].sum()); seg = float(1 / max(q.max(), 1e-12)); t = (v + sup) / vz / 60 + alt / cam * 4 / 60; R.append(dict(deitar=f"{ax} para {'cima' if sin > 0 else 'baixo'}", vezes_que_aguenta=round(seg, 2), aguenta=seg >= alvo, cabe_na_mesa=bool(cabe), minutos=round(t, 1), gramas=round((v + sup) * dens / 1000, 2), suporte_mm3=round(sup, 1), base_mm2=round(pe, 1), quebra="soltando camada" if (sep / (lim * k)).max() >= (vm / lim).max() else "no plástico"))
    bons = [r for r in R if r["aguenta"] and r["cabe_na_mesa"]]; m = min(bons, key=lambda r: (r["minutos"] - .02 * min(r["base_mm2"], 400), -r["vezes_que_aguenta"])) if bons else max(R, key=lambda r: (r["cabe_na_mesa"], r["vezes_que_aguenta"])); o = {"imprimir": m, "pode_fazer": bool(bons), "todas_as_posicoes": R, "faces_antes": nf, "faces_depois": len(F), "desvio_da_malha_mm": round(des, 4), "volume_mm3": round(float(v), 2)}
    if not bons: o["o_que_fazer"] = "nenhuma posição cabe na mesa" if not any(r["cabe_na_mesa"] for r in R) else f"engrosse a peça cerca de {100 * ((alvo / m['vezes_que_aguenta']) ** .5 - 1):.0f}% onde ela dobra, ou use material mais forte"
    if e.get("impressoras") is not None and bons:
        M = [dict(nome=str(x), livre=0., cor=None) for x in lista(e, "impressoras", 1, 30)]; n = num(e, "copias", 1, 300, 1, True); J = [dict(nome=f"cópia {i + 1}", d={j: m["minutos"] + num(p, "minutos_para_tirar", 0, 1000, 10) for j in range(len(M))}, prazo=None, livre=0., peso=1., cor=None, dep=[]) for i in range(n)]; P, nt, lb, _ = otimizar(M, J, 0, "terminar_logo", 200, np.random.default_rng(0)); o["fila"] = [{"peca": J[i]["nome"], "impressora": M[a]["nome"], "comeca_min": round(s, 1), "termina_min": round(f, 1)} for i, a, s, f in P]; o["tudo_pronto_em_h"] = round(nt[0] / 60, 2); o["material_total_g"] = round(m["gramas"] * n, 1)
    return o

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
