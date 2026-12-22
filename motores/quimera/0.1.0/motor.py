"""QUIMERA: Frankenstein montado de praxismotor-de-ma-physics3d, xododesgaste-modelo.
Simula o braço levando a carga, calcula quanto a garra e o motor gastam por viagem e compara com o que foi medido de verdade."""
import p_braco, p_gasto
from functools import lru_cache
simular = lru_cache(maxsize=256)(lambda m, a: p_braco.simulate(p_braco.Scenario("viagem", mass=m, friction=a)))
def calcular(e, p):
    m, a = e.get("massa_kg"), e.get("atrito")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in (m, a)): raise ValueError("'massa_kg' e 'atrito' precisam ser números")
    r = simular(float(m), float(a)); t = r["frames"][-1]["t"]; gasto = {}
    for peca in ("garra", "motor", "braco"):
        d = float(p_gasto.dano_por_minuto(p_gasto.PECAS.index(peca), p_gasto.TERRENOS["liso"][peca], 1.0, float(m) / float(p.get("capacidade_kg", 1.0)), 0, 0.0 if r["success"] else 1.0, 100, 0, 31)) * t / 60
        gasto[peca] = int(100 / d)
    out = {"levou": bool(r["success"]), "motivo": r["reason"], "tempo_simulado_s": round(t, 3), "viagens_ate_trocar": gasto, "troca_primeiro": min(gasto, key=gasto.get)}
    if isinstance(e.get("tempo_real_s"), (int, float)):
        out["fator_tempo"] = round(e["tempo_real_s"] / t, 4); out["precisa_calibrar"] = abs(out["fator_tempo"] - 1) > 0.1
    if isinstance(e.get("desvio_real_m"), (int, float)): out["desvio_a_mais_m"] = round(e["desvio_real_m"] - r["metrics"]["error_m"], 5)
    return out

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
