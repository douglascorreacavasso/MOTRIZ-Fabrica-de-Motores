"""CHARNEIRA: contas de dobra para material com espessura (papelão, couro, plástico, chapa ou peça impressa).
Diz o menor raio que não rompe, quanto material a curva gasta, quantos cortes a dobra em lâmina rígida precisa e a folga entre camadas."""
import math
def _num(e, k, mi, ma, padrao=None):
    v = e.get(k, padrao)
    if v is None: return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not mi <= v <= ma: raise ValueError(f"'{k}' precisa ser um número de {mi} a {ma}")
    return float(v)
def calcular(e, p):
    t, g = _num(e, "espessura_mm", 0.01, 100), _num(e, "angulo_graus", 0.1, 360); al = _num(e, "alongamento_max", 1e-4, 10)
    if t is None or g is None or al is None: raise ValueError("informe 'espessura_mm', 'angulo_graus' e 'alongamento_max' (0,02 = 2%, da ficha do material)")
    k = float(p.get("linha_neutra", 0.5)); seg = float(p.get("seguranca", 1.5)); th = math.radians(g)
    # fibra de fora: alongamento = (1-k)*t / (r + k*t). O raio mínimo sai daí, com o alongamento dividido pela segurança
    rmin = max(0.0, (1 - k) * t / (al / seg) - k * t); r = _num(e, "raio_mm", 0, 1e4, None); usa = rmin if r is None else r
    alonga = (1 - k) * t / (usa + k * t); out = {"raio_minimo_mm": round(rmin, 4), "raio_usado_mm": round(usa, 4), "alongamento": round(alonga, 6), "aguenta": alonga <= al / seg + 1e-12,
           "material_na_curva_mm": round(th * (usa + k * t), 4), "folga_dobra_plana_mm": round(t * max(1, int(_num(e, "camadas_dentro", 0, 1000, 0) or 0)), 4)}
    c, f = _num(e, "corte_mm", 0.01, 50, None), _num(e, "fundo_mm", 0.01, 100, None)
    if c is not None or f is not None:
        if c is None or f is None or f >= t: raise ValueError("para cortes, informe 'corte_mm' (largura) e 'fundo_mm' (profundidade menor que a espessura)")
        cada = 2 * math.atan(c / (2 * f)); n = math.ceil(th / cada - 1e-9); vao = _num(e, "raio_corte_mm", 0.1, 1e4, None)
        out["cortes"] = {"quantidade": n, "graus_por_corte": round(math.degrees(cada), 4), "resta_mm": round(t - f, 4)}
        if vao: passo = th * vao / n; out["cortes"] |= {"distancia_entre_centros_mm": round(passo, 4), "cabe": passo > c}
    return out

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
