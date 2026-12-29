"""FOLHA: vira a página dobrando de verdade. Devolve, quadro a quadro, a curva da folha em tiras e o giro de cada tira,
pronto para animação que usa só transform (a parte barata da tela)."""
import math
def _num(e, k, mi, ma):
    v = e.get(k)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not mi <= v <= ma: raise ValueError(f"'{k}' precisa ser um número de {mi} a {ma}")
    return v
def _integer(e, k, mi, ma):
    v = _num(e, k, mi, ma)
    if int(v) != v: raise ValueError(f"'{k}' precisa ser inteiro")
    return int(v)
def _maciez(p):
    if not isinstance(p, dict): raise ValueError("parametros precisa ser objeto")
    return float(_num({"maciez": p.get("maciez", 0.6)}, "maciez", 0, 2))
def calcular(e, p):
    L = float(_num(e, "largura", 1e-3, 1e5)); n = _integer(e, "tiras", 1, 60); q = _integer(e, "quadros", 2, 240); atraso = _maciez(p); ds = L / n
    mole = lambda x: x * x * (3 - 2 * x); quadros = []; css = [[] for _ in range(n)]; baixo = 0.0; estica = 0.0
    for f in range(q):
        u = f / (q - 1)
        # a ponta sai depois da lombada; o ângulo fica sempre entre 0 e 180 graus, então a folha nunca entra na mesa
        ang = [math.pi * mole(min(1.0, max(0.0, u * (1 + atraso) - atraso * (i + .5) / n))) for i in range(n)]
        x = z = 0.0; pts = [[0.0, 0.0]]
        for a in ang: x += ds * math.cos(a); z += ds * math.sin(a); pts.append([x, z])
        baixo = min(baixo, min(b[1] for b in pts)); estica = max(estica, max(abs(math.dist(pts[i], pts[i + 1]) - ds) for i in range(n)))
        quadros.append({"t": round(u, 5), "curva": pts})
        for i in range(n): css[i].append(-math.degrees(ang[i] - (ang[i - 1] if i else 0)) + 0.0)
    offsets = [round(f / (q - 1), 5) for f in range(q)]
    translate = f"translateX({ds:.15f}px) "
    tiras = [{"tira": i, "deslocar_px": round(ds, 15) if i else 0.0, "keyframes": [{"offset": offsets[f], "transform": (translate if i else "") + f"rotateY({g:.15f}deg)"} for f, g in enumerate(css[i])]} for i in range(n)]
    return {"quadros": quadros, "tiras": tiras, "largura_da_tira": round(ds, 15), "ponto_mais_baixo": round(baixo, 9), "erro_comprimento": round(estica, 9),
            "como_usar": "cada tira fica DENTRO da anterior, com transform-origin: 0 50% e transform-style: preserve-3d; o palco leva perspective"}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, {} if parametros is None else parametros)
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
