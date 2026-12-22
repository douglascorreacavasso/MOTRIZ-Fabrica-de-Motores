"""CADÊNCIA: mede a fluidez de verdade. Recebe a hora de cada quadro (requestAnimationFrame no aparelho) e diz quantos quadros por
segundo saíram, quantos se perderam, a maior travada e se piorou com o tempo (sinal de aquecimento)."""
import math
def calcular(e, p):
    T = e.get("tempos_ms")
    if not isinstance(T, list) or len(T) < 10 or not all(isinstance(t, (int, float)) and not isinstance(t, bool) and math.isfinite(t) for t in T): raise ValueError("'tempos_ms' precisa de 10 ou mais horários em milissegundos")
    D = [b - a for a, b in zip(T, T[1:])]
    if min(D) <= 0: raise ValueError("os horários precisam crescer")
    alvo = float(p.get("alvo_fps", 60)); q = 1000 / alvo; tot = T[-1] - T[0]; S = sorted(D)
    perd = sum(max(0, round(d / q) - 1) for d in D); fps = len(D) * 1000 / tot; p95 = S[min(len(S) - 1, math.ceil(.95 * len(S)) - 1)]
    m = len(D) // 3; f = lambda L: len(L) * 1000 / sum(L); ini, fim = f(D[:m]), f(D[-m:]); cai = 1 - fim / ini
    v = "lisa" if fps >= .95 * alvo and S[-1] < 50 else "aceitável" if fps >= .75 * alvo and p95 <= 34 else "travando"
    return {"fps": round(fps, 2), "quadros_perdidos": perd, "perdidos_pct": round(100 * perd / (perd + len(D)), 2), "quadro_p95_ms": round(p95, 3), "maior_travada_ms": round(S[-1], 3), "travadas": sum(d >= 50 for d in D),
            "fps_no_comeco": round(ini, 2), "fps_no_fim": round(fim, 2), "piorou": cai > .15, "veredito": v}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
