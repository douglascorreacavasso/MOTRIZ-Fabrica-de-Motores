# -*- coding: utf-8 -*-
"""Receitas de ferramentas do IMAGINE (Claude, 16/11/2026; infraestrutura).

Receita = sequência de ferramentas (letras), cada passo com as suas variáveis e a camada onde age (tudo / fundo / objeto).
A mesma ferramenta pode voltar (1 → 3 → 1, pedido da v6). A busca troca a ordem, repete, tira, põe, cruza pedaços de duas
receitas (ABADEA / EEABDA / AADDEM) e mexe nas variáveis. Só fica a receita que sobe (ganha da atual em imagens que a busca
não viu).

Estilos iniciais: montados a partir dos FILTROS_BASE do cérebro (ext 375: pintura arcane ★ do doug, óleo, aquarela,
quadrinhos, lápis, carvão, pontilhismo, vitral, pixel arte…) traduzidos para as letras. São ponto de partida (origem
claude_infraestrutura); o que muda depois vem do uso, da oficina e das notas do doug.
"""
import copy
import hashlib
import json
import random

import numpy as np

import ferramentas as F


def passo(letra, camada='tudo', **var):
    return {'letra': letra, 'var': var, 'camada': camada}


ESTILOS = {
    'foto profissional': [passo('E', contraste=1.08, curva_s=0.35), passo('F', saturacao=1.1, vibracao=0.25), passo('D', nitidez=0.5, clareza=0.25)],
    'pintura arcane': [passo('Y', cores=64), passo('E', contraste=1.12), passo('F', saturacao=1.2), passo('D', nitidez=0.4)],
    'pintura a oleo': [passo('H', raio_pincel=3), passo('G', forca_tela=0.06), passo('E', contraste=1.08), passo('F', saturacao=1.1)],
    'aquarela': [passo('J', raio_cor=5), passo('E', contraste=1.0, brilho=0.03), passo('F', saturacao=1.05)],
    'quadrinhos': [passo('I', raio_pincel=3), passo('P', niveis_cel=4), passo('K', mistura=0.8), passo('F', saturacao=1.25)],
    'lapis': [passo('L', raio_lapis=6), passo('E', contraste=1.15)],
    'carvao': [passo('L', raio_lapis=4), passo('W', passos=5), passo('G', forca_tela=0.08)],
    'pontilhismo': [passo('Q', passo=5)],
    'pinceladas': [passo('M', tamanho=5), passo('G', forca_tela=0.05), passo('F', saturacao=1.1)],
    'gravura': [passo('V', mistura_relevo=0.5), passo('E', contraste=1.2)],
    'jornal': [passo('S', passo_retina=6)],
    'vitral': [passo('T', celulas=180), passo('F', saturacao=1.3)],
    'pixel arte': [passo('U', bloco=8)],
    'vetorial': [passo('B', resolucao_grafo=640), passo('D', nitidez=0.6), passo('F', saturacao=1.15)],
    'cinema': [passo('E', contraste=1.15, curva_s=0.5), passo('C', temperatura=0.15, tinta=-0.05), passo('N', bloom=0.35), passo('O', vinheta=0.35), passo('Z', grao=0.02)],
    'antigo': [passo('C', temperatura=0.6), passo('F', saturacao=0.55), passo('Z', grao=0.05), passo('O', vinheta=0.45)],
    'neon': [passo('C', temperatura=-0.5, tinta=0.3), passo('F', saturacao=1.6), passo('N', bloom=1.0, limiar=0.6), passo('X', desloc=2)],
    'sonho': [passo('N', bloom=0.8, limiar=0.55, raio=12), passo('E', contraste=0.9, brilho=0.05), passo('F', saturacao=0.9)],
    # lote 1 do catálogo dos sites (17/11)
    'caleidoscopio': [passo('CAL', gomos=6), passo('F', saturacao=1.2)],
    'espelho': [passo('ESP', lado=0)],
    'reflexo na agua': [passo('REF', linha=0.6), passo('E', contraste=1.05)],
    'planetinha': [passo('POL', curva=1.0)],
    'duotom': [passo('DUO', matiz_sombra=260, matiz_luz=40)],
    'exposicao dupla': [passo('DUP', mistura=0.9)],
    'bokeh': [passo('BOK', quantidade=90, forca_luzes=0.9, desfoque=1.6, tamanho=0.03), passo('E', contraste=1.05)],
    'dispersao': [passo('DIS', quantidade=600, pedaco=0.028)],
    'glitch': [passo('GLI', separacao=0.006, faixas=12)],
    'vazamento de luz': [passo('VAZ', forca=0.9, tamanho=0.65), passo('Z', grao=0.02)],
    'retrato': [passo('DES', desfoque=1.0), passo('E', contraste=1.05), passo('D', nitidez=0.3)],
    # lote 3 do catálogo dos sites (17/11)
    'low poly': [passo('LOW', pontos=900)], 'ascii': [passo('ASC')], 'desenho de linha': [passo('LIN')], 'fotocopia': [passo('XER')],
    'tela antiga': [passo('CRT')], 'anamorfico': [passo('FLA'), passo('E', contraste=1.1)], 'redemoinho': [passo('RED')],
    'vidro canelado': [passo('VID')], 'recorte em papel': [passo('REC')], 'adesivo': [passo('ADE')], 'neve': [passo('NEV'), passo('C', temperatura=-0.2)],
    'y2k': [passo('Y2K')], 'technicolor': [passo('TEC')], 'vaporwave': [passo('VAP'), passo('Z', grao=0.02)], 'lofi': [passo('LOF')],
    'meia-noite': [passo('MEI')], 'flash': [passo('FLS')], 'outono': [passo('OUT')],
}

# luz pedida -> passos que entram no começo da receita
LUZ = {
    'quente': [passo('C', temperatura=0.45, luz_dourada=0.35)],
    'fria': [passo('C', temperatura=-0.45)],
    'noite': [passo('E', brilho=-0.12, gama=1.15), passo('C', temperatura=-0.5)],
    'por do sol': [passo('C', temperatura=0.7, luz_dourada=0.8), passo('N', bloom=0.4)],
    'dramatica': [passo('E', contraste=1.4, curva_s=0.6), passo('O', vinheta=0.5)],
    'suave': [passo('E', contraste=0.92), passo('N', bloom=0.3)],
    'tempestade': [passo('E', contraste=1.25, brilho=-0.06), passo('C', temperatura=-0.3), passo('F', saturacao=0.8)],
}


def texto(rec):
    return ''.join(p['letra'] for p in rec)


def chave(rec):
    s = json.dumps([[p['letra'], p.get('camada', 'tudo'), sorted((k, round(float(v), 3)) for k, v in (p.get('var') or {}).items())]
                    for p in rec], sort_keys=True)
    return hashlib.sha1(s.encode()).hexdigest()[:14]


def aplicar(rec, x, ctx):
    """x float 0..1. ctx: referencia, mascara_objeto (0..1) para passos de camada 'objeto'/'fundo'."""
    rastro = []
    for p in rec:
        sub = dict(ctx)
        mo = ctx.get('mascara_objeto')
        cam = p.get('camada', 'tudo')
        if cam == 'objeto' and mo is not None:
            sub['mascara'] = mo if ctx.get('mascara') is None else mo * ctx['mascara']
        elif cam == 'fundo' and mo is not None:
            sub['mascara'] = (1 - mo) if ctx.get('mascara') is None else (1 - mo) * ctx['mascara']
        x, st = F.aplicar(p['letra'], x, p.get('var') or {}, sub)
        rastro.append({'letra': p['letra'], 'nome': F.CATALOGO[p['letra']]['nome'], 'camada': cam, 'estado': st})
    return x, rastro


# ------------------------------------------------------------------ busca (oficina)
def mexer_variavel(p, rnd, quanto=0.25):
    q = copy.deepcopy(p)
    vs = F.CATALOGO[q['letra']]['var']
    nome = rnd.choice(list(vs))
    pad, a, b, _vis = vs[nome]
    atual = float((q.get('var') or {}).get(nome, pad))
    q.setdefault('var', {})[nome] = float(min(b, max(a, atual + rnd.gauss(0, quanto * (b - a)))))
    return q


def mutar(rec, rnd, outra=None, permitidas=None):
    """um passo de mudança: troca ordem, repete (1→3→1), tira, põe, cruza com outra receita, mexe variável."""
    r = copy.deepcopy(rec)
    letras = permitidas or [l for l in F.CATALOGO if l not in ('B', 'Y')]          # as pesadas só entram pelo estilo
    op = rnd.choice(['ordem', 'repetir', 'tirar', 'por', 'cruzar', 'var', 'var', 'var', 'camada'])
    if op == 'ordem' and len(r) >= 2:
        i, j = rnd.sample(range(len(r)), 2)
        r[i], r[j] = r[j], r[i]
    elif op == 'repetir' and r and len(r) < 8:
        i = rnd.randrange(len(r))
        r.insert(rnd.randrange(len(r) + 1), mexer_variavel(r[i], rnd, 0.1))
    elif op == 'tirar' and len(r) > 1:
        r.pop(rnd.randrange(len(r)))
    elif op == 'por' and len(r) < 8:
        r.insert(rnd.randrange(len(r) + 1), {'letra': rnd.choice(letras), 'var': {}, 'camada': 'tudo'})
    elif op == 'cruzar' and outra:
        i, j = rnd.randrange(len(r) + 1), rnd.randrange(len(outra) + 1)
        r = (r[:i] + copy.deepcopy(outra[j:]))[:8] or r
    elif op == 'camada' and r:
        i = rnd.randrange(len(r))
        r[i]['camada'] = rnd.choice(['tudo', 'fundo', 'objeto'])
    elif r:
        i = rnd.randrange(len(r))
        r[i] = mexer_variavel(r[i], rnd)
    return r


def buscar(semente_rec, imagens, avaliar, rodadas=24, populacao=8, semente=1, outras=(), parar=None):
    """busca evolutiva curta. imagens: lista de (x, ctx); avaliar(y, x, ctx) -> nota 0..1. Volta (melhor, nota, historico)."""
    rnd = random.Random(semente)
    cache = {}

    def nota(rec):
        k = chave(rec)
        if k not in cache:
            ns = []
            for x, ctx in imagens:
                y, _ = aplicar(rec, x, ctx)
                ns.append(avaliar(y, x, ctx))
            cache[k] = float(np.mean(ns))
        return cache[k]

    pop = [semente_rec] + [mutar(semente_rec, rnd, rnd.choice(list(outras)) if outras else None) for _ in range(populacao - 1)]
    hist = []
    for r_ in range(rodadas):
        if parar and parar():
            break
        pont = sorted(((nota(p), i) for i, p in enumerate(pop)), reverse=True)
        elite = [pop[i] for _, i in pont[:max(2, populacao // 3)]]
        hist.append({'rodada': r_, 'melhor': round(pont[0][0], 4), 'receita': texto(pop[pont[0][1]])})
        filhos = []
        while len(elite) + len(filhos) < populacao:
            pai = rnd.choice(elite)
            filhos.append(mutar(pai, rnd, rnd.choice(elite + list(outras)) if (outras or len(elite) > 1) else None))
        pop = elite + filhos
    melhor = max(pop, key=nota)
    return melhor, nota(melhor), hist


def so_fica_o_que_sobe(atual, candidata, imagens_cegas, avaliar):
    """a candidata só substitui a atual se ganhar na média E na maioria das imagens que a busca não viu."""
    ga, gc, vitorias = [], [], 0
    for x, ctx in imagens_cegas:
        ya, _ = aplicar(atual, x, ctx)
        yc, _ = aplicar(candidata, x, ctx)
        na, nc = avaliar(ya, x, ctx), avaliar(yc, x, ctx)
        ga.append(na); gc.append(nc)
        vitorias += nc > na + 0.005
    sobe = float(np.mean(gc)) > float(np.mean(ga)) + 0.01 and vitorias > len(imagens_cegas) / 2
    return sobe, {'media_atual': round(float(np.mean(ga)), 4), 'media_candidata': round(float(np.mean(gc)), 4),
                  'vitorias': vitorias, 'cenas': len(imagens_cegas)}
