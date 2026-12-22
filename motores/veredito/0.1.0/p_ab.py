"""Peças de marketronutil: teste_ab."""
from __future__ import annotations

import math

def p_valor_bilateral(z: float) -> float:
    """p-valor de um teste z bilateral usando a função erro (sem scipy)."""
    return 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))

def teste_ab(expostos_a: int, sucessos_a: int, expostos_b: int, sucessos_b: int) -> dict:
    """Compara duas proporções e devolve diferença, z e p-valor."""
    if expostos_a <= 0 or expostos_b <= 0:
        return {"z": 0.0, "p": 1.0, "diferenca": 0.0}
    pa, pb = sucessos_a / expostos_a, sucessos_b / expostos_b
    p = (sucessos_a + sucessos_b) / (expostos_a + expostos_b)
    erro = math.sqrt(max(p * (1 - p) * (1 / expostos_a + 1 / expostos_b), 1e-12))
    z = (pb - pa) / erro
    return {"z": z, "p": p_valor_bilateral(z), "diferenca": pb - pa}
