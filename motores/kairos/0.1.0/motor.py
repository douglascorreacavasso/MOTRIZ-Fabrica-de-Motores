"""KAIRÓS: Frankenstein montado de fabricade-regras-signals.
Acha período e mudança de regime numa série e compara com a mesma série embaralhada. Se o embaralhado também acha, responde que não tem."""
import random, numpy as np, p_sinais
def calcular(e, p):
    v = e.get("valores")
    if not isinstance(v, list) or len(v) < 40 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v): raise ValueError("'valores' precisa de 40 números ou mais")
    x = np.array(v, float); per = p_sinais.period_candidates(x); mud = p_sinais.changepoint_candidate(x)
    rng = random.Random(2026); falsos = 0; n = int(p.get("embaralhadas", 19))
    if per:
        W = np.array([rng.sample(v, len(v)) for _ in range(n)], float); t = np.arange(len(v), dtype=float); t -= t.mean()
        D = W - W.mean(1, keepdims=True); D -= (D @ t / (t @ t))[:, None] * t; corte = int(len(v) * .6); suspeitas = set()
        for k in range(2, min(32, len(v) // 6) + 1):  # triagem rápida: só passa pela conta completa quem já empata no treino
            a, b = D[:, :corte - k], D[:, k:corte]; a = a - a.mean(1, keepdims=True); b = b - b.mean(1, keepdims=True)
            r = (a * b).sum(1) / np.sqrt((a * a).sum(1) * (b * b).sum(1) + 1e-30); suspeitas |= set(np.nonzero(r >= per[0]["score"] - 1e-3)[0].tolist())
        for i in suspeitas:
            c = p_sinais.period_candidates(W[i]); falsos += bool(c and c[0]["score"] >= per[0]["score"])
    pv = (1 + falsos) / (1 + n) if per else 1.0
    base = min((c["period"] for c in per), default=None)
    return {"periodo": base if pv <= 0.05 else None, "p_embaralhado": round(pv, 4), "mudanca_em": mud["index"] if mud else None,
            "resposta": f"repete a cada {base}" if base and pv <= 0.05 else "não tem período"}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
