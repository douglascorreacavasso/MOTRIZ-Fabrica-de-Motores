"""Leitura segura das entradas, comum aos motores deste lote."""
import math
def num(e, k, lo=None, hi=None, padrao=None, inteiro=False):
    v = e.get(k)
    if v is None: v = padrao
    if v is None: raise ValueError(f"falta '{k}'")
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v): raise ValueError(f"'{k}' precisa ser um número")
    if lo is not None and v < lo or hi is not None and v > hi: raise ValueError(f"'{k}' precisa ficar entre {lo} e {hi}")
    if inteiro and v != int(v): raise ValueError(f"'{k}' precisa ser um número inteiro")
    return int(v) if inteiro else float(v)
def vetor(v, nome, n=None):
    if not isinstance(v, (list, tuple)) or (n is not None and len(v) != n): raise ValueError(f"'{nome}' precisa ser uma lista" + (f" de {n} números" if n else " de números"))
    for x in v:
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x): raise ValueError(f"'{nome}' só aceita números")
    return [float(x) for x in v]
def lista(e, k, minimo=1, maximo=100000):
    v = e.get(k)
    if not isinstance(v, list) or not minimo <= len(v) <= maximo: raise ValueError(f"'{k}' precisa ser uma lista com {minimo} a {maximo} itens")
    return v
def arr(v, nome, d=2, maximo=4_000_000):
    """Lista de listas de números -> matriz numpy, recusando o que não é número."""
    import numpy as np
    if not isinstance(v, list) or not v: raise ValueError(f"'{nome}' precisa ser uma lista de listas de números")
    try: a = np.asarray(v, dtype=float)
    except (ValueError, TypeError): raise ValueError(f"'{nome}' tem linhas de tamanhos diferentes ou algo que não é número")
    if a.ndim != d or a.size > maximo or not np.isfinite(a).all(): raise ValueError(f"'{nome}' tem formato inválido")
    return a
