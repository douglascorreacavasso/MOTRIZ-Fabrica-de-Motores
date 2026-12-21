# -*- coding: utf-8 -*-
"""Gerador de mundos de APRENDIZADO DE TERRENO (V34, 06/12/2026) para o XODÓ Oficina/Studio.
Cada mundo tem 56 x 56 u: 16 estações de terreno em grade 4x4, ligadas por corredores com caminho, placas, jardins e rochas; (escadas, rampas, degraus irregulares, ponte alta, pedras de
travessia, vala funda, zigurate, espiral, pisos de atrito diferente, túnel, labirinto, obstáculos) ao redor, todas partindo
do chão (por construção alcançáveis), com recompensas (baú, livro, criatura) que só aparecem em certas evoluções.
Uso:  python -X utf8 ferramentas/gerador-terrenos.py        (roda de qualquer pasta; não apaga os 310 mundos antigos)
Depois: python -X utf8 ferramentas/compilar-offline.py  e copiar offline/XODO_V33_*.html para a raiz.
"""
import json, math, random, base64, re
from pathlib import Path
from PIL import Image, ImageDraw

R = Path(__file__).resolve().parents[1]
G = 0.3                      # topo do terreno de base
AREA = 56; N = AREA / 2
TEMAS = [  # nome, (grama, pedra, madeira, água/cristal, destaque), padrão do chão, padrão de parede
 ('Vale dos Degraus', ('#78a45a', '#85918e', '#c49b64', '#6ec8d7', '#d6a1b2'), 'v33_grass', 'v33_stone'),
 ('Fortaleza dos Conhecimentos', ('#7c9d68', '#8d8a99', '#bf9a6a', '#78c3dc', '#c9a6e4'), 'v33_grass', 'v33_ruin'),
 ('Ilhas de Pedra', ('#7e899b', '#a5c4d2', '#9bb7ec', '#75e6ed', '#cab9e6'), 'v33_ice', 'v33_icebrick'),
 ('Deserto das Rampas', ('#c9b06b', '#b58f68', '#e7ba73', '#e76c45', '#75d7cc'), 'v33_sand', 'v33_sandstone'),
 ('Floresta dos Saltos', ('#639c5a', '#7a8b78', '#b08457', '#6fd0b8', '#f0a8c0'), 'v33_moss', 'v33_stone'),
 ('Cume das Espirais', ('#786d91', '#676582', '#bc9adb', '#f1a66e', '#65d9d0'), 'v33_metal', 'v33_metal'),
 ('Jardim dos Atritos', ('#8fb06a', '#9a9aa8', '#d1a46a', '#72c6e0', '#e8b0c8'), 'v33_grass', 'v33_stone'),
 ('Cânion dos Túneis', ('#b8946a', '#9c7860', '#d8a468', '#e08a52', '#7ed0c4'), 'v33_sand', 'v33_sandstone'),
 ('Montanha Escalonada', ('#8aa078', '#8b8f9c', '#c3a070', '#7cc4d8', '#d8a4c4'), 'v33_moss', 'v33_ruin'),
 ('Pântano das Pedras', ('#6f8f5a', '#6f7f80', '#9c7a52', '#5fbcb0', '#c8a0d8'), 'v33_moss', 'v33_stone'),
 ('Oficina das Alturas', ('#8f9aa8', '#7b8794', '#c8a46c', '#7fd0e8', '#e0a8b8'), 'v33_metal', 'v33_metal'),
 ('Reino dos Labirintos', ('#7da56a', '#8e8aa0', '#c29c66', '#74c8dc', '#d0a8e0'), 'v33_grass', 'v33_ruin'),
]
ENTRADA = [0, 5, 10, 10, 15, 15, 25, 25, 35, 35, 50, 100]        # moedas por tema (tabela do plano econômico)
LIVROS = ['Locomoção', 'Equilíbrio', 'Manipulação', 'Coordenação', 'Física', 'Memória espacial', 'Sobrevivência', 'Construção']

def inter(a, b):
    return (abs(a['x'] - b['x']) < (a['w'] + b['w']) / 2 - 1e-6 and abs(a['z'] - b['z']) < (a['d'] + b['d']) / 2 - 1e-6
            and a['y'] < b['y'] + b['h'] - 1e-6 and b['y'] < a['y'] + a['h'] - 1e-6)

class Mundo:
    def __init__(s, idx, tema, var):
        s.idx = idx; s.tema = tema; s.var = var; s.id = f't{idx:02d}'; s.r = random.Random(3400 + idx * 77)
        s.nome, s.pal, s.pchao, s.pparede = TEMAS[tema]; s.os = []; s.rej = 0; s.rejn = []; s.zonas = []; s.livro = 0
    def add(s, t, n, x, y, z, w, h, d, c=None, pat=None, rot=0, rule=None, **kw):
        o = dict(id=f'{s.id}_{len(s.os) + 1}', type=t, name=n, x=round(x, 4), y=round(y, 4), z=round(z, 4), w=round(w, 4), h=round(h, 4), d=round(d, 4),
                 color=c or s.pal[1], rot=rot, textures={}, mass=1, friction=kw.pop('friction', .5), durability=100, body='static', tileSize=1, tileMode='repeat')
        if pat: o['patternId'] = pat
        if rule: o['rule'] = rule
        o.update(kw)
        if abs(x) + w / 2 > N + 1e-6 or abs(z) + d / 2 > N + 1e-6 or y < 0 or any(inter(o, b) for b in s.os):
            s.rej += 1; s.rejn.append((n, round(x, 1), round(z, 1))); return None
        s.os.append(o); return o
    # ---- recompensas
    def bau(s, x, y, z, raro):
        moedas = {0: s.r.randint(5, 20), 1: s.r.randint(25, 75), 2: s.r.randint(100, 250)}[raro]
        nm = ['comum', 'raro', 'secreto'][raro]; nv = [1, 10, 30][raro] + s.idx % 4
        return s.add('rounded', f'Baú {nm} · {moedas} X$', x, y, z, .64, .48, .5, c=['#bc793e', '#6aa6d8', '#c07ad8'][raro], pat='v33_wood',
                     rule={'action': 'collect', 'trigger': 'touch', 'solid': False, 'rewardCoins': moedas},
                     economy={'coins': moedas, 'once': True, 'rarity': nm}, availability={'minLevel': nv})
    def livro_(s, x, y, z):
        s.livro += 1; cat = LIVROS[(s.idx + s.livro) % len(LIVROS)]; num = (s.idx * 7 + s.livro) % 400 + 1
        return s.add('box', f'Livro · {cat}', x, y, z, .42, .12, .55, c=s.pal[4], rule={'action': 'collect', 'solid': False},
                     availability={'minLevel': 4 + (s.idx + s.livro) % 20}, knowledge={'bookId': f'LIVRO-{num:03d}', 'category': cat})
    def criatura(s, x, y, z, tam):
        rec = [(2, 8), (10, 30), (40, 120)][tam]; v = s.r.randint(*rec)
        return s.add('sphere', f'Criatura {["pequena", "intermediária", "avançada"][tam]}', x, y, z, .6 + .15 * tam, .62 + .15 * tam, .6 + .15 * tam, c=s.pal[4],
                     rule={'action': 'creature', 'solid': False, 'damage': 3 + tam * 4, 'rewardCoins': v}, availability={'minLevel': 3 + tam * 10 + s.idx % 5},
                     creature={'disposition': ['curious', 'neutral', 'guard'][tam], 'size': tam})
    def recompensa(s, x, y, z, k):
        k = (k + s.idx) % 4
        if k == 0: s.bau(x, y, z, 0)
        elif k == 1: s.livro_(x, y, z)
        elif k == 2: s.bau(x, y, z, 1)
        else: s.bau(x, y, z, 2 if s.idx % 3 == 0 else 1)
    # ---- decoração
    def arvore(s, x, z):
        if s.add('cylinder', 'Tronco', x, G, z, .25, .9, .25, c='#8e6547', pat='v33_wood'):
            s.add('cone', 'Copa', x, G + .9, z, .95, 1.25, .95, c=s.pal[0]); s.add('sphere', 'Flor', x + .55, G, z, .22, .24, .22, c=s.pal[4])
    def poste(s, x, z):
        if s.add('cylinder', 'Poste', x, G, z, .13, 1.0, .13, c='#6e829a'): s.add('sphere', 'Luz', x, G + 1.0, z, .32, .32, .32, c='#f7dc9b', rule={'action': 'light', 'solid': False})

class Zona:
    """Coordenadas locais (lx, lz) em torno do centro; flip espelha o eixo x (e inverte as rampas)."""
    def __init__(z, m, cx, cz, flip): z.m = m; z.cx = cx; z.cz = cz; z.fx = -1 if flip else 1; z.flip = flip
    def X(z, lx): return z.cx + z.fx * lx
    def caixa(z, n, lx, lz, w, h, d, y=G, **kw): return z.m.add('box', n, z.X(lx), y, z.cz + lz, w, h, d, **kw)
    def laje(z, n, lx, lz, w, d, y, esp=.2, **kw): return z.m.add('slab', n, z.X(lx), y, z.cz + lz, w, esp, d, **kw)
    def cil(z, n, lx, lz, dia, h, y=G, **kw): return z.m.add('cylinder', n, z.X(lx), y, z.cz + lz, dia, h, dia, **kw)
    def rampa(z, n, lx, lz, w, h, d, sobe_para_mais_x=True, y=G, **kw):
        inv = (not sobe_para_mais_x) != z.flip
        return z.m.add('ramp', n, z.X(lx), y, z.cz + lz, w, h, d, rot=180 if inv else 0, **kw)
    def rec(z, lx, y, lz, k): z.m.recompensa(z.X(lx), y, z.cz + lz, k)

# ---------------------------------------------------------------- estações (cada uma cabe em ~9 x 9 u)
def z_escadaria(z, m, s):
    p, rise = m.pal, .3 * s
    for i in range(6): z.caixa(f'Degrau {i + 1}', -4.05 + i * .9, 0, .9, rise * (i + 1), 3, c=p[2], pat='v33_wood')
    alt = rise * 6; z.caixa('Patamar da escadaria', 1.6, 0, 1.4, alt, 3, c=p[1], pat=m.pparede)
    z.rampa('Rampa de descida', 3.3, 0, 2.0, alt, 3, sobe_para_mais_x=False, pat='v33_wood')
    z.rec(1.6, G + alt, 0, 0)
def z_rampas(z, m, s):
    p, h = m.pal, 1.2 * s
    z.rampa('Rampa suave', -2.7, 0, 3.6, h, 3, pat='v33_wood'); z.caixa('Plataforma intermediária', .1, 0, 2.0, h, 3, c=p[1], pat=m.pparede)
    z.rampa('Rampa íngreme', 2.3, 0, 2.4, h, 3, sobe_para_mais_x=False, pat=m.pparede)
    z.rec(.1, G + h, 0, 1)
    z.caixa('Muro lateral', 0, -2.2, 8, .9, .25, c=p[1], pat=m.pparede)
def z_irregular(z, m, s):
    r, h, p = m.r, .3, m.pal
    for i in range(7):
        h = max(.2, min(1.7 * s, h + r.choice([-.45, -.3, .25, .35, .5])))
        if i == 0: h = min(h, .5)
        z.caixa(f'Degrau irregular {i + 1}', -3.9 + i * 1.2, 0, 1.2, h, 3, c=p[2] if i % 2 else p[1], pat='v33_wood' if i % 2 else m.pparede)
    if .5 < h <= .9:
        w = h * 1.8; z.rampa('Saída do percurso', 3.9 + w / 2, 0, w, h, 3, sobe_para_mais_x=False, pat='v33_wood')
    z.rec(3.3, G + h, 0, 2)
def z_ponte(z, m, s):
    p, h = m.pal, 1.5 * s
    z.rampa('Rampa da ponte', -3.6, 0, 1.8, h, 2.4, pat='v33_wood'); z.caixa('Torre de entrada', -2.2, 0, 1.0, h, 2.4, c=p[1], pat=m.pparede)
    z.laje('Ponte estreita', .2, 0, 3.8, .9, G + h - .2, c=p[2], pat='v33_wood')
    z.caixa('Torre de saída', 2.6, 0, 1.0, h, 2.4, c=p[1], pat=m.pparede); z.rampa('Rampa de descida', 4.0, 0, 1.8, h, 2.4, sobe_para_mais_x=False, pat='v33_wood')
    z.rec(2.6, G + h, 0, 3)
    for lx in (-1.1, .1, 1.3): z.cil('Estaca', lx, 1.5, .18, .5, c=p[0], pat='v33_wood', y=G)
def z_pedras(z, m, s):
    p, h = m.pal, .3
    for i in range(7):
        h += .2 * s; z.cil(f'Pedra de travessia {i + 1}', -3.6 + i * 1.2, (-.9 if i % 2 else .9), 1.0, h, c=p[1] if i % 2 else p[2], pat=m.pparede)
    z.caixa('Plataforma final', 4.85, 0, 1.3, h + .2, 1.8, c=p[3], pat='v33_metal')
    z.rec(4.85, G + h + .2, 0, 0)
def z_vala(z, m, s):
    p, h = m.pal, 1.2 * s
    z.caixa('Margem esquerda', -2.75, 0, 1.5, h, 7, c=p[1], pat=m.pparede); z.caixa('Margem direita', 2.75, 0, 1.5, h, 7, c=p[1], pat=m.pparede)
    z.caixa('Margem norte', 0, 2.75, 4, h, 1.5, c=p[1], pat=m.pparede); z.caixa('Margem sul', 0, -2.75, 4, h, 1.5, c=p[1], pat=m.pparede)
    z.rampa('Rampa de acesso', -4.5, 0, 2.0, h, 2.0, pat='v33_wood'); z.rampa('Descida para a vala', -1.0, 0, 2.0, h, 2.0, sobe_para_mais_x=False, pat='v33_wood')
    z.rec(1.2, G, 0, 1)
    z.laje('Poça', 1.2, -1.0, 1.2, 1.2, G, esp=.05, c=p[3], friction=.1)
def z_zigurate(z, m, s):
    p, e = m.pal, .38 * s
    for i in range(5):
        lado = 7.4 - 1.6 * i; z.caixa(f'Degrau do zigurate {i + 1}', 0, 0, lado, e, lado, y=G + e * i, c=p[2] if i % 2 else p[1], pat=m.pparede)
    z.rec(0, G + e * 5, 0, 0)
def z_espiral(z, m, s):
    p, e = m.pal, .3 * s
    anel = [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3), (2, 3), (1, 3), (0, 3), (0, 2)]     # quadrado 4x4 de células de 1,4 u; (0,1) fica vazio
    for k, (i, j) in enumerate(anel):
        z.caixa(f'Degrau em espiral {k + 1}', (i - 1.5) * 1.4, (j - 1.5) * 1.4, 1.4, e * (k + 1), 1.4, c=p[2] if k % 2 else p[1], pat='v33_wood' if k % 2 else m.pparede)
    z.cil('Coluna central', 0, 0, 1.0, e * 11 + .4, c=p[0], pat=m.pparede)
    i, j = anel[-1]; z.rec((i - 1.5) * 1.4, G + e * 11, (j - 1.5) * 1.4, 2)
def z_pisos(z, m, s):
    p = m.pal
    for i, (nm, atr, cor, pat) in enumerate([('Gelo escorregadio', .08, '#bfe4f2', 'v33_ice'), ('Areia fofa', .85, '#dcc383', 'v33_sand'), ('Lama grudenta', .97, '#6e5a40', 'v33_moss'), ('Pedra polida', .2, '#a8aeb8', 'v33_stone')]):
        z.laje(nm, -3.6 + i * 2.35, 0, 2.3, 7.0, G, esp=.06, c=cor, pat=pat, friction=atr)
    z.rec(3.6, G + .06, -2.6, 3)
    for i in range(3): z.cil(f'Estaca {i + 1}', -3.5 + i * 3.5, -4.0, .3, .6, c=p[0], pat='v33_wood')
def z_tunel(z, m, s):
    p = m.pal
    z.caixa('Parede do túnel esquerda', 0, -1.4, 6.8, 2.4, .35, c=p[1], pat=m.pparede); z.caixa('Parede do túnel direita', 0, 1.4, 6.8, 2.4, .35, c=p[1], pat=m.pparede)
    z.laje('Teto do túnel', 0, 0, 6.8, 3.2, G + 2.4, esp=.3, c=p[2], pat=m.pparede)
    z.rec(2.6, G, 0, 1)
    for lx in (-2.8, 2.8): z.m.poste(z.X(lx), z.cz - 2.6)
def z_labirinto(z, m, s):
    p, h = m.pal, 1.4
    def muro(n, lx, lz, w, d): z.caixa(n, lx, lz, w, h, d, c=p[1], pat=m.pparede)
    # anel externo 8x8 com abertura ao sul; anel interno 4.8x4.8 com abertura ao norte
    muro('Muro externo norte', 0, 4, 8.3, .3); muro('Muro externo oeste', -4, 0, .3, 7.7); muro('Muro externo leste', 4, 0, .3, 7.7)
    muro('Muro externo sul A', -2.55, -4, 3.2, .3); muro('Muro externo sul B', 2.55, -4, 3.2, .3)
    muro('Muro interno sul', 0, -2.4, 4.8, .3); muro('Muro interno oeste', -2.4, 0, .3, 4.5); muro('Muro interno leste', 2.4, 0, .3, 4.5)
    muro('Muro interno norte A', -1.6, 2.4, 1.6, .3); muro('Muro interno norte B', 1.6, 2.4, 1.6, .3)
    z.rec(0, G, 0, 0)
def z_obstaculos(z, m, s):
    p = m.pal
    for i, hh in enumerate([.3, .4, .5, .55, .58]): z.caixa(f'Barreira {i + 1}', -3.4 + i * 1.6, 0, .5, hh * s if hh * s <= .6 else .58, 5.5, c=p[2] if i % 2 else p[1], pat='v33_wood' if i % 2 else m.pparede)
    z.rec(4.0, G, 0, 1)
ZONAS = [z_escadaria, z_rampas, z_irregular, z_ponte, z_pedras, z_vala, z_zigurate, z_espiral, z_pisos, z_tunel, z_labirinto, z_obstaculos]

def enfeites(m):
    """Corredores centrais (x=0 e z=0), cruzamento, jardins, rochas e árvores de borda. Nada disso bloqueia o caminho principal."""
    p = m.pal; r = m.r
    for z in range(-26, 27, 4):
        if abs(z) > 2: m.add('slab', 'Caminho', 0, G, z, 1.4, .04, 3.6, c=p[2], pat='v33_stone')
    for x in range(-26, 27, 4):
        if abs(x) > 2: m.add('slab', 'Caminho', x, G, 0, 3.6, .04, 1.4, c=p[2], pat='v33_stone')
    for i, lado in enumerate((2.4, 1.7, 1.0)): m.add('box', f'Monumento · degrau {i + 1}', 0, G + .25 * i, 0, lado, .25, lado, c=p[1], pat=m.pparede)
    m.add('hexprism', 'Cristal do monumento', 0, G + .75, 0, .5, .9, .5, c=p[3]); m.livro_(1.6, G, 1.6); m.criatura(-1.7, G, -1.6, 0)
    for k in range(-24, 25, 8):
        if abs(k) > 2: m.poste(1.2, k); m.poste(k, 1.2)
    for sx in (-1, 1):
        for sz in (-1, 1): m.add('slab', 'Lagoa decorativa', sx * 14, G, sz * 14, 2.6, .1, 2.6, c=p[3], friction=.1)
    for i in range(18):
        x = r.choice([-27, 27]) if i % 2 else r.uniform(-26, 26); z = r.uniform(-26, 26) if i % 2 else r.choice([-27, 27]); m.arvore(x, z)
    for i in range(24):
        x, z = r.uniform(-26, 26), r.uniform(-26, 26)
        if abs(x) < 1.5 or abs(z) < 1.5: continue
        t = r.choice(['rock', 'bush', 'flor'])
        if t == 'rock': m.add('rounded', 'Rocha', x, G, z, r.uniform(.5, 1.0), r.uniform(.3, .5), r.uniform(.5, 1.0), c=p[1], pat=m.pparede)
        elif t == 'bush': m.add('sphere', 'Arbusto', x, G, z, .9, .7, .9, c=p[0])
        else: m.add('box', 'Canteiro de flores', x, G, z, 1.2, .2, .5, c=p[4])

def placa(m, cx, cz, nome):
    m.add('box', f'Placa · {nome}', cx, G, cz, .12, .9, .12, c='#8e6547', pat='v33_wood'); m.add('box', f'Placa · {nome}', cx, G + .9, cz, .9, .35, .08, c='#e9d9b3', pat='v33_wood')

def construir(idx):
    tema, var = idx % len(TEMAS), idx // len(TEMAS)
    m = Mundo(idx, tema, var); s = .85 + .12 * var            # a cada volta, os degraus ficam um pouco mais altos
    m.add('slab', 'Terreno de base', 0, 0, 0, AREA, .3, AREA, c=m.pal[0], pat=m.pchao, terrainBase=True)
    t = .3; gap = m.add('box', 'Proteção norte', 0, G, -N + t / 2, AREA, 1.4, t, c=m.pal[1], pat=m.pparede)
    m.add('box', 'Proteção oeste', -N + t / 2, G, 0, t, 1.4, AREA - 2 * t, c=m.pal[1], pat=m.pparede); m.add('box', 'Proteção leste', N - t / 2, G, 0, t, 1.4, AREA - 2 * t, c=m.pal[1], pat=m.pparede)
    m.add('box', 'Proteção sul A', -N / 2 - .55, G, N - t / 2, N - 1.1, 1.4, t, c=m.pal[1], pat=m.pparede); m.add('box', 'Proteção sul B', N / 2 + .55, G, N - t / 2, N - 1.1, 1.4, t, c=m.pal[1], pat=m.pparede)
    portal = dict(id='world-entry', name='Entrada e saída', kind='bidirectional', destination='home', edge='south', x=0, z=N - .35, angle=180, width=1.65, height=2.1, thickness=.18,
                  elevation=0, spawn=dict(x=0, z=round(N - 1.4, 3), y=G, yaw=180), boundary=False)
    for q in (-.91, .91): m.add('box', 'Portal · ombreira', q, G, N - .35, .18, 2.1, .18, c='#75d9de')
    m.add('box', 'Portal · verga', 0, G + 2.1, N - .35, 2, .18, .18, c='#75d9de')
    # grade 4x4 de células de 14 u (cada estação ocupa ~11,8 u, sobrando corredores de 2,2 u)
    cel = [(cx, cz) for cz in (-21, -7, 7, 21) for cx in (-21, -7, 7, 21)]
    base = list(range(len(ZONAS))); m.r.shuffle(base); extra = [m.r.randrange(len(ZONAS)) for _ in range(len(cel) - len(ZONAS))]
    escolha = base + extra; m.r.shuffle(escolha)
    rotulo = {'z_escadaria': 'Escadas', 'z_rampas': 'Rampas', 'z_irregular': 'Degraus irregulares', 'z_ponte': 'Ponte alta', 'z_pedras': 'Pedras de travessia', 'z_vala': 'Vala funda', 'z_zigurate': 'Zigurate',
              'z_espiral': 'Espiral', 'z_pisos': 'Pisos de atrito', 'z_tunel': 'Túnel', 'z_labirinto': 'Labirinto', 'z_obstaculos': 'Barreiras'}
    for i, (cx, cz) in enumerate(cel):
        f = ZONAS[escolha[i]]; f(Zona(m, cx, cz, (i // 4 + i % 4 + var) % 2 == 1), m, s); m.zonas.append(f.__name__)
    for i, (cx, cz) in enumerate(cel): placa(m, cx + (-6.3 if cx > 0 else 6.3), cz + (6.3 if cz < 0 else -6.3), rotulo[m.zonas[i].replace('z_', 'z_')])
    enfeites(m)
    nomes = {'z_escadaria': 'escadas', 'z_rampas': 'rampas', 'z_irregular': 'degraus irregulares', 'z_ponte': 'ponte alta', 'z_pedras': 'pedras de travessia', 'z_vala': 'vala funda',
             'z_zigurate': 'zigurate', 'z_espiral': 'espiral', 'z_pisos': 'pisos de atrito', 'z_tunel': 'túnel', 'z_labirinto': 'labirinto', 'z_obstaculos': 'barreiras'}
    resumo = ', '.join(sorted(set(nomes[z] for z in m.zonas)))
    nome = f'{m.nome}' + (f' · volta {var + 1}' if var else '')
    mid = m.id; alt = max(o['y'] + o['h'] for o in m.os)
    construir.rej[mid] = m.rej
    construir.rejn[mid] = m.rejn
    mundo = dict(version=1, id=mid, name=nome, area=AREA, objects=m.os, textures=[], assets=[], plan=[], portal=portal, terrain={'base': 'grass', 'patches': []},
                 worldRules={'edgePolicy': 'barrier', 'difficulty': 1 + min(4, var + tema // 4), 'entryCoins': ENTRADA[tema], 'exitFree': True, 'camera': 'follow-discovery', 'rewardPolicy': 'once-per-id',
                             'architecture34': 'terrenos-de-aprendizado', 'zones34': m.zonas, 'routeDesign': [f'Corredores centrais e 16 estações: {resumo}.']},
                 catalogMeta=dict(id=mid, description=f'16 estações de terreno em grade 4×4 com corredores, placas, jardins e rochas: {resumo}. Altura máxima {alt:.1f} u; {len(m.os)} peças.',
                                  objective='Aprender a andar em subidas, descidas, degraus, pontes, pisos escorregadios e túneis; coletar baús, livros e recompensas de criaturas.',
                                  construction='Geometria modular editável; recompensas por nível de evolução (minLevel); pisos com atrito diferente.'))
    return mundo

construir.rej = {}; construir.rejn = {}
def miniatura(p, path):
    im = Image.new('RGB', (320, 240), '#211c31'); dr = ImageDraw.Draw(im); os_ = p['objects']; area = p['area']
    s = min(270 / (area * 1.42), 170 / (area * .72 + max(o['y'] + o['h'] for o in os_)))
    def proj(x, y, z): return (160 + (x - z) * .707 * s, 132 + (x + z) * .39 * s - y * s)
    def shade(c, v): return tuple(min(255, round(int(c[i:i + 2], 16) * v)) for i in (1, 3, 5))
    fs = []
    for o in os_:
        x, y, z, w, h, d = [o[a] for a in 'x y z w h d'.split()]; a = x - w / 2; b = x + w / 2; c = z - d / 2; e = z + d / 2; t = y + h
        V = [(a, y, c), (b, y, c), (b, y, e), (a, y, e), (a, t, c), (b, t, c), (b, t, e), (a, t, e)]
        if o['type'] == 'ramp':
            if o['rot'] == 180: V[4] = V[5] = V[6] = V[7] = None; V = [(a, y, c), (b, y, c), (b, y, e), (a, y, e), (a, t, c), (a, y, c), (a, y, e), (a, t, e)]
            else: V[4] = (b, y, c); V[7] = (b, y, e)
        for f, v in ([3, 2, 6, 7], .7), ([1, 2, 6, 5], .84), ([4, 5, 6, 7], 1.12):
            ps = [V[i] for i in f]; fs.append((sum(q[0] + q[1] + q[2] for q in ps) / 4, [proj(*q) for q in ps], shade(o['color'], v)))
    for _, ps, c in sorted(fs, key=lambda q: q[0]): dr.polygon(ps, fill=c, outline=tuple(max(0, x - 16) for x in c))
    im.save(path, quality=86)

def main(qtd=60):
    cat = json.loads((R / 'catalogo.json').read_text(encoding='utf-8'))
    cat = [m for m in cat if not str(m.get('id', '')).startswith('t') or m.get('pack') != 'v34']
    mundos = {}; novas = []; thumbs = {}
    for i in range(1, qtd + 1):
        w = construir(i - 1); w['id'] = w['id']; mundos[w['id']] = w
        (R / 'mundos' / f"{w['id']}.json").write_text(json.dumps(w, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        miniatura(w, R / 'miniaturas' / f"{w['id']}.jpg")
        thumbs[w['id']] = 'data:image/jpeg;base64,' + base64.b64encode((R / 'miniaturas' / f"{w['id']}.jpg").read_bytes()).decode()
        novas.append(dict(id=w['id'], name=w['name'], kind='world', category='Terrenos de aprendizado', workspace=dict(width=AREA, depth=AREA, scale=3),
                          description=w['catalogMeta']['description'], construction=w['catalogMeta']['construction'], objective=w['catalogMeta']['objective'],
                          pieceCount=len(w['objects']), formatVersion=12, pack='v34', variant=1, priority31=500, regions=[], difficulty=w['worldRules']['difficulty']))
    cat = novas + cat
    (R / 'catalogo.json').write_text(json.dumps(cat, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (R / 'js/05-catalog-index.js').write_text('window.XODO_CATALOG=' + json.dumps(cat, ensure_ascii=False, separators=(',', ':')) + ';', encoding='utf-8')
    # dados embutidos para o programa de um arquivo só (bloco marcado, refeito a cada execução)
    mk0, mk1 = '/*V34-INICIO*/', '/*V34-FIM*/'
    for arq, bloco in [('js/13-world-data.js', 'Object.assign(window.Xodo20Worlds,' + json.dumps(mundos, ensure_ascii=False, separators=(',', ':')) + ');'),
                       ('js/25-thumbnails-v31.js', 'Object.assign(window.XodoLocalThumbs,' + json.dumps(thumbs, separators=(',', ':')) + ');')]:
        t = (R / arq).read_text(encoding='utf-8'); t = re.sub(re.escape(mk0) + r'.*?' + re.escape(mk1), '', t, flags=re.S).rstrip()
        (R / arq).write_text(t + '\n' + mk0 + bloco + mk1 + '\n', encoding='utf-8')
    print('peças rejeitadas por colisão (mín/máx/total):', min(construir.rej.values()), max(construir.rej.values()), sum(construir.rej.values()))
    tot = sum(len(w['objects']) for w in mundos.values()); print('mundos:', len(mundos), '| peças:', tot, '| mín/máx:', min(len(w['objects']) for w in mundos.values()), max(len(w['objects']) for w in mundos.values()))

if __name__ == '__main__':
    main()
