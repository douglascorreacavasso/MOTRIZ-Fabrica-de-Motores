# -*- coding: utf-8 -*-
"""LABORATÓRIO ESOTÉRICO · estatística exata, sem dependência (só a biblioteca padrão). Claude, 01/12/2026 (infraestrutura minha, não aprendizado do Nerael).

Tudo aqui é conta de acaso: o que a pessoa esperaria acertar se só chutasse. O programa não prevê sorteio, não indica aposta.
- hipergeométrica exata: marcar m dezenas de 60 contra um sorteio de 6 (acertos de 0 a 6 por jogo);
- soma de vários jogos por convolução exata (nada de aproximação normal);
- binomial exata (Zener 1 em 5, dado 1 em 6);
- Benjamini–Hochberg para muitos recortes olhados;
- poder: quantos sorteios são necessários para enxergar um ganho de verdade.
Fórmulas públicas (hipergeométrica, binomial, Benjamini e Hochberg 1995, aproximação normal para poder); implementadas do zero."""
import math
from statistics import NormalDist

N_DEZENAS = 60
N_SORTEADAS = 6


# ------------------------------------------------------------------ hipergeométrica: m dezenas marcadas, 6 sorteadas, de 60
def pmf_jogo(m, n_total=N_DEZENAS, sorteadas=N_SORTEADAS):
    """lista p[k], k = 0..sorteadas: chance de acertar exatamente k marcando m dezenas (contas inteiras, depois divide uma vez)."""
    m = int(m)
    if not 1 <= m <= n_total:
        raise ValueError("m precisa estar entre 1 e %d" % n_total)
    den = math.comb(n_total, m)
    return [math.comb(sorteadas, k) * math.comb(n_total - sorteadas, m - k) / den if 0 <= m - k <= n_total - sorteadas else 0.0
            for k in range(sorteadas + 1)]


def p_exato(m, k):
    p = pmf_jogo(m)
    return p[k] if 0 <= k < len(p) else 0.0


def p_ao_menos(m, k):
    """chance de acertar k ou mais dezenas num jogo só chutando (marcando m)."""
    p = pmf_jogo(m)
    if k <= 0:
        return 1.0
    if k >= len(p):
        return 0.0
    return min(1.0, sum(p[k:]))


def esperado_jogo(m, n_total=N_DEZENAS, sorteadas=N_SORTEADAS):
    return m * sorteadas / n_total


def variancia_jogo(m, n_total=N_DEZENAS, sorteadas=N_SORTEADAS):
    f = sorteadas / n_total
    return m * f * (1 - f) * (n_total - m) / (n_total - 1)


# ------------------------------------------------------------------ soma de vários jogos (convolução exata)
def convolucao(a, b):
    out = [0.0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x == 0.0:
            continue
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def pmf_soma(pmf, n):
    """distribuição da soma de n jogos iguais e independentes (exponenciação por quadrados: rápido até milhares de jogos)."""
    n = int(n)
    if n < 0:
        raise ValueError("n negativo")
    res = [1.0]
    base = list(pmf)
    while n:
        if n & 1:
            res = convolucao(res, base)
        n >>= 1
        if n:
            base = convolucao(base, base)
    return res


def pmf_soma_mista(pmfs):
    """soma de jogos de tipos diferentes (por exemplo m diferente): só para conferência; a regra do programa é nunca misturar m."""
    res = [1.0]
    for p in pmfs:
        res = convolucao(res, p)
    return res


def cauda_ao_menos(pmf, s):
    """P(S >= s)"""
    if s <= 0:
        return 1.0
    if s >= len(pmf):
        return 0.0
    return min(1.0, math.fsum(pmf[s:]))


def cauda_ate(pmf, s):
    """P(S <= s)"""
    if s < 0:
        return 0.0
    if s >= len(pmf) - 1:
        return 1.0
    return min(1.0, math.fsum(pmf[:s + 1]))


def faixa95(pmf, nivel=0.05):
    """faixa onde caem 95% dos placares de quem só chuta, calculada pela distribuição exata (não pela curva normal):
    fora dela sobra no máximo 2,5% de cada lado."""
    cauda = nivel / 2
    acc, lo = 0.0, 0
    for s, p in enumerate(pmf):
        acc += p
        if acc > cauda:
            lo = s
            break
    acc, hi = 0.0, len(pmf) - 1
    for s in range(len(pmf) - 1, -1, -1):
        acc += pmf[s]
        if acc > cauda:
            hi = s
            break
    return lo, hi


def leitura_do_placar(s, n, pmf, minimo_para_dizer=1):
    """frase honesta para um placar s (acertos somados) em n jogos."""
    lo, hi = faixa95(pmf)
    p_mais = cauda_ao_menos(pmf, s)
    if n < minimo_para_dizer:
        return "Ainda não há tentativas.", lo, hi, p_mais
    if s > hi:
        return f"{s}: acima da faixa de quem só chuta ({lo} a {hi}). Um bloco só não prova nada; confirme com blocos novos.", lo, hi, p_mais
    if s < lo:
        return f"{s}: abaixo da faixa de quem só chuta ({lo} a {hi}).", lo, hi, p_mais
    return f"{s}: dentro da faixa de quem só chuta ({lo} a {hi}). Igual ao acaso na faixa de referência (compatível, não uma prova de igualdade).", lo, hi, p_mais


# ------------------------------------------------------------------ binomial exata (Zener, dado, sim/não)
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


# ------------------------------------------------------------------ muitos recortes: o perigo e a defesa
def prob_algum_falso(recortes, nivel=0.05):
    """chance de ao menos um recorte 'dar significativo' só por sorte quando se olha `recortes` recortes independentes."""
    return 1.0 - (1.0 - nivel) ** int(recortes)


def benjamini_hochberg(ps, nivel=0.05):
    """devolve a lista de booleanos (na ordem original): quais p-valores passam no controle da taxa de falsas descobertas.
    Ordena os p, acha o maior k tal que p(k) <= (k/m)*nivel e declara os k menores."""
    m = len(ps)
    ordem = sorted(range(m), key=lambda i: ps[i])
    k_max = 0
    for rank, i in enumerate(ordem, start=1):
        if ps[i] <= rank / m * nivel:
            k_max = rank
    passa = [False] * m
    for rank, i in enumerate(ordem, start=1):
        if rank <= k_max:
            passa[i] = True
    return passa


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


# ------------------------------------------------------------------ poder: quantos sorteios para enxergar um ganho
def sorteios_para_ver_ganho(m, ganho, poder=0.8, nivel=0.05, n_total=N_DEZENAS, sorteadas=N_SORTEADAS):
    """quantos jogos (com m fixo) são necessários para distinguir `esperado + ganho` acertos por jogo do acaso, com o poder e o
    nível dados (teste bilateral, aproximação normal; é uma ESTIMATIVA de ordem de grandeza)."""
    if ganho <= 0:
        raise ValueError("ganho precisa ser positivo")
    sd = math.sqrt(variancia_jogo(m, n_total, sorteadas))
    za = NormalDist().inv_cdf(1 - nivel / 2)
    zb = NormalDist().inv_cdf(poder)
    return int(math.ceil(((za + zb) * sd / ganho) ** 2))


def tentativas_para_ver_taxa(p0, p1, poder=0.8, nivel=0.05):
    """quantas tentativas (Zener, dado) para distinguir a taxa p1 da taxa do acaso p0."""
    if p1 <= p0:
        raise ValueError("p1 precisa ser maior que p0")
    za = NormalDist().inv_cdf(1 - nivel / 2)
    zb = NormalDist().inv_cdf(poder)
    num = za * math.sqrt(p0 * (1 - p0)) + zb * math.sqrt(p1 * (1 - p1))
    return int(math.ceil((num / (p1 - p0)) ** 2))


def nota_pelo_acaso_dezenas(acertos, m):
    """regra do grafo (a mesma do motor de treino do Tarô): só a diferença ao acaso mexe no peso.
    Para vários acertos, normaliza pelo máximo possível (6): 0,5 + (acertos − esperado)/(2·6), preso em [0, 1]."""
    return max(0.0, min(1.0, 0.5 + (acertos - esperado_jogo(m)) / (2 * N_SORTEADAS)))


def p_soma_mista(por_m, S, limite_exato=300):
    """(p de cima, p de baixo, método) para S acertos somados em jogos com m diferentes (por_m = {m: quantidade de jogos}).
    Até `limite_exato` jogos usa a convolução exata; acima disso usa a curva normal com a média e a variância EXATAS da soma e correção de continuidade
    (com milhares de jogos a diferença para a conta exata é desprezível; a conta exata custaria horas em Python puro)."""
    n = sum(por_m.values())
    if n <= limite_exato:
        pmf = [1.0]
        for m, k in por_m.items():
            pmf = convolucao(pmf, pmf_soma(pmf_jogo(m), k))
        return cauda_ao_menos(pmf, S), cauda_ate(pmf, S), "exata"
    mu = sum(k * esperado_jogo(m) for m, k in por_m.items())
    sd = math.sqrt(sum(k * variancia_jogo(m) for m, k in por_m.items()))
    if sd == 0:
        return float(S <= mu), float(S >= mu), "deterministica"
    nd = NormalDist(mu, sd)
    return 1 - nd.cdf(S - 0.5), nd.cdf(S + 0.5), "normal com média e variância exatas"
