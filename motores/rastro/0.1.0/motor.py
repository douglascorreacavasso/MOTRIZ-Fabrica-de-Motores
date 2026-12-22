"""RASTRO: recebe um movimento gravado quadro a quadro e devolve a animação com o menor número de pontos que segue o original
dentro da tolerância, usando só transform e opacity."""
import math
PAD = {"x": 0.0, "y": 0.0, "escala": 1.0, "giro": 0.0, "opacidade": 1.0}
def calcular(e, p):
    Q = e.get("quadros")
    if not isinstance(Q, list) or len(Q) < 2 or not all(isinstance(q, dict) for q in Q): raise ValueError("'quadros' precisa de 2 ou mais quadros com 't'")
    if len(Q) > 20000: raise ValueError("limite de 20000 quadros")
    M = []
    for i, q in enumerate(Q):
        l = [q.get("t")] + [q.get(k, v) for k, v in PAD.items()]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in l): raise ValueError(f"quadro {i}: 't', x, y, escala, giro e opacidade precisam ser números")
        M.append([float(v) for v in l])
    if any(b[0] <= a[0] for a, b in zip(M, M[1:])): raise ValueError("'t' precisa crescer de um quadro pro outro")
    px, gr = float(p.get("tolerancia_px", 0.5)), float(p.get("tolerancia_graus", 0.5)); tam = float(p.get("tamanho_px", 100))
    T = [px, px, 2 * px / tam, gr, float(p.get("tolerancia_opacidade", 0.01))]
    def erro(a, b, i):
        k = (M[i][0] - M[a][0]) / (M[b][0] - M[a][0]); return max(abs(M[i][c + 1] - (M[a][c + 1] + k * (M[b][c + 1] - M[a][c + 1]))) / T[c] for c in range(5))
    fica = {0, len(M) - 1}; pilha = [(0, len(M) - 1)]
    while pilha:
        a, b = pilha.pop()
        if b - a < 2: continue
        v, i = max((erro(a, b, i), -i) for i in range(a + 1, b)); i = -i
        if v > 1: fica.add(i); pilha += [(a, i), (i, b)]
    I = sorted(fica); dur = M[-1][0] - M[0][0]; pior = max([erro(a, b, i) for a, b in zip(I, I[1:]) for i in range(a + 1, b)], default=0.0)
    f = lambda x: f"{x:.4f}".rstrip("0").rstrip(".") if f"{x:.4f}".strip("-0.") else "0"
    ks = [{"offset": round((M[i][0] - M[0][0]) / dur, 6), "transform": f"translate({f(M[i][1])}px, {f(M[i][2])}px) rotate({f(M[i][4])}deg) scale({f(M[i][3])})", "opacity": round(M[i][5], 4)} for i in I]
    nome = str(p.get("nome", "rastro")); css = f"@keyframes {nome} {{ " + " ".join(f"{f(k['offset'] * 100)}% {{ transform: {k['transform']}; opacity: {f(k['opacity'])}; }}" for k in ks) + " }"
    return {"keyframes": ks, "duracao_ms": round(dur, 3), "pontos": len(I), "quadros_lidos": len(M), "erro_da_tolerancia": round(pior, 4), "ritmo": "linear", "css": css}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
