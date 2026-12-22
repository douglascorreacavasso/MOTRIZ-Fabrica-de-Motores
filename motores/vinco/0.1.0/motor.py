"""VINCO: dobra uma folha por passos "leva este ponto até aquele" e devolve as camadas, os vincos e o quadro 3D do meio da dobra.
O vinco de cada passo é a mediatriz entre os dois pontos, e cada camada só é espelhada ou girada. Por isso o papel não estica."""
import math
EPS = 1e-9
def _area(P): return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2
def _cortar(P, Q, n, d, sinal):
    """Metade de P onde sinal*(n.p - d) >= 0. Q (a mesma face na folha aberta) é cortada nas mesmas proporções."""
    A, B = [], []; k = len(P); s = [sinal * (n[0] * p[0] + n[1] * p[1] - d) for p in P]; s = [0.0 if abs(v) < EPS else v for v in s]
    for i in range(k):
        j = (i + 1) % k
        if s[i] >= 0: A.append(P[i]); B.append(Q[i])
        if s[i] * s[j] < 0:
            t = s[i] / (s[i] - s[j])
            A.append([P[i][c] + t * (P[j][c] - P[i][c]) for c in (0, 1)]); B.append([Q[i][c] + t * (Q[j][c] - Q[i][c]) for c in (0, 1)])
    return (A, B) if len(A) >= 3 and abs(_area(A)) > EPS else None
def _segmento(P, Q, n, d):
    """Trecho do vinco que passa por dentro da face, já desenhado na folha aberta."""
    s = [n[0] * p[0] + n[1] * p[1] - d for p in P]; pts = []
    for i in range(len(P)):
        j = (i + 1) % len(P)
        if abs(s[i]) < EPS: pts.append(Q[i])
        elif abs(s[j]) >= EPS and s[i] * s[j] < 0:
            t = s[i] / (s[i] - s[j]); pts.append([Q[i][c] + t * (Q[j][c] - Q[i][c]) for c in (0, 1)])
    return pts[:2] if len(pts) >= 2 else None
def _ponto(v, nome):
    if not isinstance(v, list) or len(v) != 2 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v): raise ValueError(f"{nome} precisa ser um ponto [x, y]")
    return [float(v[0]), float(v[1])]
def _r(o, c=6):
    if isinstance(o, float): return round(o, c) + 0.0
    return [_r(x, c) for x in o] if isinstance(o, list) else o
def calcular(e, p):
    folha, passos = e.get("folha"), e.get("passos")
    if not isinstance(folha, list) or not isinstance(passos, list): raise ValueError("informe 'folha' ([largura, altura] ou lista de pontos) e 'passos'")
    if len(folha) == 2 and not isinstance(folha[0], list):
        l, a = _ponto(folha, "folha"); folha = [[0, 0], [l, 0], [l, a], [0, a]]
    F = [_ponto(q, "folha") for q in folha]
    if len(F) < 3 or _area(F) <= EPS: raise ValueError("a folha precisa ter área e os pontos no sentido anti-horário")
    for i in range(len(F)):
        a, b, c = F[i], F[(i + 1) % len(F)], F[(i + 2) % len(F)]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -EPS: raise ValueError("a folha precisa ser convexa")
    camadas = [{"forma": F, "aberta": [list(q) for q in F], "virada": False}]; vincos = []; area0 = _area(F); parte = float(p.get("progresso", 1.0)); quadro = None
    for k, s in enumerate(passos):
        if not isinstance(s, dict): raise ValueError(f"passo {k + 1} precisa ter 'de' e 'para'")
        de, para = _ponto(s.get("de"), f"passo {k + 1}: 'de'"), _ponto(s.get("para"), f"passo {k + 1}: 'para'"); L = math.dist(de, para)
        if L < 1e-7: raise ValueError(f"passo {k + 1}: os dois pontos são o mesmo")
        n = [(para[0] - de[0]) / L, (para[1] - de[1]) / L]; d = n[0] * (de[0] + para[0]) / 2 + n[1] * (de[1] + para[1]) / 2
        ficam, andam = [], []
        for c in camadas:
            f, m = _cortar(c["forma"], c["aberta"], n, d, 1), _cortar(c["forma"], c["aberta"], n, d, -1)
            if f and m:
                g = _segmento(c["forma"], c["aberta"], n, d)
                if g: vincos.append({"passo": k + 1, "linha": g, "tipo": "monte" if c["virada"] else "vale"})
            if f: ficam.append({"forma": f[0], "aberta": f[1], "virada": c["virada"]})
            if m: andam.append({"forma": m[0], "aberta": m[1], "virada": c["virada"]})
        if not andam: raise ValueError(f"passo {k + 1}: não tem papel do lado que seria dobrado")
        if not ficam: raise ValueError(f"passo {k + 1}: o vinco não passa pelo papel")
        if k == len(passos) - 1:  # quadro 3D: o lado que anda gira em volta do vinco
            ang = math.pi * min(1.0, max(0.0, parte)); quadro = [{"pontos": [[q[0], q[1], 0.0] for q in c["forma"]], "anda": False} for c in ficam]
            for c in andam:
                pts = []
                for q in c["forma"]:
                    h = n[0] * q[0] + n[1] * q[1] - d; pts.append([q[0] - n[0] * h * (1 - math.cos(ang)), q[1] - n[1] * h * (1 - math.cos(ang)), -h * math.sin(ang)])
                quadro.append({"pontos": pts, "anda": True})
        for c in andam:
            c["forma"] = [[q[0] - 2 * (n[0] * q[0] + n[1] * q[1] - d) * n[0], q[1] - 2 * (n[0] * q[0] + n[1] * q[1] - d) * n[1]] for q in c["forma"]]; c["virada"] = not c["virada"]
        camadas = ficam + andam[::-1]
        if len(camadas) > 4096: raise ValueError("passou de 4096 camadas")
    xs = [q[0] for c in camadas for q in c["forma"]]; ys = [q[1] for c in camadas for q in c["forma"]]
    return {"camadas": _r([[c["forma"], c["aberta"]] for c in camadas]), "viradas": [c["virada"] for c in camadas], "total_camadas": len(camadas),
            "vincos": [dict(v, linha=_r(v["linha"])) for v in vincos], "tamanho": _r([max(xs) - min(xs), max(ys) - min(ys)]),
            "erro_area": round(abs(sum(abs(_area(c["forma"])) for c in camadas) - area0) / area0, 9), "quadro": [dict(q, pontos=_r(q["pontos"])) for q in quadro or []]}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
