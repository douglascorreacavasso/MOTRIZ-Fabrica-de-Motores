"""Peças de laboratorioesoter-estatistica: p_ajustado_bh, p_ao_menos_binomial, tentativas_para_ver_taxa."""
from __future__ import annotations

import math

from statistics import NormalDist

def cauda_ao_menos(pmf, s):
    """P(S >= s)"""
    if s <= 0:
        return 1.0
    if s >= len(pmf):
        return 0.0
    return min(1.0, math.fsum(pmf[s:]))

def pmf_binomial(n, p):
    n = int(n)
    if n < 0 or not 0.0 <= p <= 1.0:
        raise ValueError("binomial inválida")
    if p == 0: return [1.] + [0.] * n
    if p == 1: return [0.] * n + [1.]
    # Recorrência a partir da moda: evita overflow de comb(n,k) e underflow da cauda inicial.
    q = 1-p; moda = min(n, int((n+1)*p)); out = [0.]*(n+1); out[moda]=1.
    for k in range(moda,0,-1): out[k-1]=out[k]*k/(n-k+1)*q/p
    for k in range(moda,n): out[k+1]=out[k]*(n-k)/(k+1)*p/q
    total=math.fsum(out)
    return [x/total for x in out]

def p_ao_menos_binomial(k, n, p):
    return cauda_ao_menos(pmf_binomial(n, p), int(k))

def p_ajustado_bh(ps):
    """p ajustado (q-valor) de Benjamini–Hochberg, na ordem original."""
    m = len(ps)
    if m == 0:
        return []
    ordem = sorted(range(m), key=lambda i: ps[i], reverse=True)
    out = [0.0] * m
    menor = 1.0
    for pos, i in enumerate(ordem):
        rank = m - pos
        menor = min(menor, ps[i] * m / rank)
        out[i] = min(1.0, menor)
    return out

def tentativas_para_ver_taxa(p0, p1, poder=0.8, nivel=0.05):
    """quantas tentativas (Zener, dado) para distinguir a taxa p1 da taxa do acaso p0."""
    if p1 <= p0:
        raise ValueError("p1 precisa ser maior que p0")
    za = NormalDist().inv_cdf(1 - nivel / 2)
    zb = NormalDist().inv_cdf(poder)
    num = za * math.sqrt(p0 * (1 - p0)) + zb * math.sqrt(p1 * (1 - p1))
    return int(math.ceil((num / (p1 - p0)) ** 2))
