# -*- coding: utf-8 -*-
"""Montador de modelos: cada objeto/corpo é uma lista de peças geométricas (ver sdf.py).
y das caixas/cilindros = BASE (de baixo); esferas e toros usam y = CENTRO. Frente do objeto = +z.
Cores '$1' e '$2' são trocadas pela paleta do item (corpo/detalhe)."""
import copy

PRETO = '#3b3f4d'; METAL = '#d3d8e2'; METAL2 = '#aab1c0'; BRANCO = '#fbf8ff'
NEON = '#3df2e6'; ROSA = '#ff67d4'; AMARELO = '#ffd45e'; VERDE = '#7dffb2'; ROXO = '#a889ff'; LARANJA = '#ff9a5c'; VERM = '#ff6b7a'; AZUL = '#6aa8ff'

class Modelo:
    def __init__(s, nome='', cat=''):
        s.nome = nome; s.cat = cat; s.pecas = []; s.grupos = {}; s.meta = {}
    def _add(s, d, j=None, n=None, g=0, extra=None):
        if j: d['j'] = j
        if n: d['n'] = n
        if g: d['g'] = g
        if extra: d.update(extra)
        s.pecas.append(d); return d
    def rbox(s, x, y, z, w, h, d, c='$1', r=None, rot=None, j=None, n=None, g=0, yc=False):
        cy = y if yc else y + h / 2
        o = dict(k='rbox', p=[x, cy, z], s=[w / 2, h / 2, d / 2], r=(min(w, h, d) * 0.28 if r is None else r), c=c)
        if rot: o['rot'] = list(rot)
        return s._add(o, j, n, g)
    def cyl(s, x, y, z, rad, h, c='$1', r=None, rot=None, j=None, n=None, g=0, yc=False):
        cy = y if yc else y + h / 2
        o = dict(k='cyl', p=[x, cy, z], s=[rad, h / 2], r=(min(rad, h / 2) * 0.3 if r is None else r), c=c)
        if rot: o['rot'] = list(rot)
        return s._add(o, j, n, g)
    def tcyl(s, x, y, z, r1, r2, h, c='$1', r=None, rot=None, j=None, n=None, g=0, yc=False):
        cy = y if yc else y + h / 2
        o = dict(k='tcyl', p=[x, cy, z], s=[r1, r2, h / 2], r=(min(r1, r2, h / 2) * 0.3 if r is None else r), c=c)
        if rot: o['rot'] = list(rot)
        return s._add(o, j, n, g)
    def sph(s, x, y, z, rx, ry=None, rz=None, c='$1', rot=None, j=None, n=None, g=0):
        ry = rx if ry is None else ry; rz = rx if rz is None else rz
        o = dict(k='sph', p=[x, y, z], s=[rx, ry, rz], c=c)
        if rot: o['rot'] = list(rot)
        return s._add(o, j, n, g)
    def cap(s, a, b, rad, c='$1', j=None, n=None, g=0):
        o = dict(k='cap', a=list(a), b=list(b), s=[rad], p=[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2], c=c)
        return s._add(o, j, n, g)
    def tor(s, x, y, z, R, r, c='$1', rot=None, j=None, n=None, g=0):
        o = dict(k='tor', p=[x, y, z], s=[R, r], c=c)
        if rot: o['rot'] = list(rot)
        return s._add(o, j, n, g)
    def tela(s, x, y, z, w, h, j=None, rosto='xodo'):
        """Tela do rosto (o jogo desenha o rosto vivo; a prévia desenha olhos e boca)."""
        o = dict(k='tela', p=[x, y, z], s=[w / 2, h / 2], c='#14121e', rosto=rosto)
        return s._add(o, j, 'tela')
    def grupo(s, nome, pv, anim='none', lado=1):
        s.grupos[nome] = dict(pv=list(pv), anim=anim, lado=lado)
    def espelho(s, fn):
        """Executa fn(lado) para -1 e +1."""
        for lado in (-1, 1): fn(lado)
    def para_render(s, pal=None):
        """Lista de peças pronta para sdf.desenhar (cores trocadas, tela expandida em olhos)."""
        pal = pal or {}
        c1 = pal.get('$1', '#f2a7c9'); c2 = pal.get('$2', '#8fd6d0'); c3 = pal.get('$3', '#fff0d8')
        out = []
        for p in s.pecas:
            q = copy.deepcopy(p)
            c = q.get('c', '#cccccc'); q['c'] = c1 if c == '$1' else (c2 if c == '$2' else (c3 if c == '$3' else c))
            if q['k'] == 'tela':
                x, y, z = q['p']; w, h = q['s']
                out.append(dict(k='rbox', p=[x, y, z], s=[w, h, 0.012], r=0.012, c='#171525', j=q.get('j')))
                ex = w * 0.42; ey = h * 0.12
                for sx in (-1, 1):
                    out.append(dict(k='rbox', p=[x + sx * ex, y + ey, z + 0.014], s=[w * 0.09, h * 0.2, 0.004], r=0.004, c='#58f0e6', g=1.0))
                out.append(dict(k='rbox', p=[x, y - h * 0.32, z + 0.014], s=[w * 0.17, h * 0.045, 0.004], r=0.004, c='#58f0e6', g=0.8))
                continue
            out.append(q)
        return out
    def spec(s):
        return dict(nome=s.nome, cat=s.cat, pecas=s.pecas, grupos=s.grupos, meta=s.meta)

PALETAS = [
    ('#f2a7c9', '#8fd6d0'), ('#a9c6f5', '#ffd77a'), ('#b9a5ee', '#8be8c0'), ('#ffb98f', '#7fc4ff'),
    ('#9fe0b5', '#f59fc2'), ('#f6e08a', '#a98cf0'), ('#e9e9f5', '#ff7fb8'), ('#8fd0f2', '#f4b8e4'),
    ('#f59a9a', '#ffe2a0'), ('#b8f0e0', '#c9a6f5'),
]

def deslocar(m, desde, dx=0, dy=0, dz=0):
    """Move as peças criadas a partir do índice `desde` (e seus grupos novos)."""
    for p in m.pecas[desde:]:
        p['p'] = [p['p'][0] + dx, p['p'][1] + dy, p['p'][2] + dz]
        if p['k'] == 'cap':
            p['a'] = [p['a'][0] + dx, p['a'][1] + dy, p['a'][2] + dz]; p['b'] = [p['b'][0] + dx, p['b'][1] + dy, p['b'][2] + dz]
    nomes = {p.get('j') for p in m.pecas[desde:] if p.get('j')}
    for n in nomes:
        if n in m.grupos and not m.grupos[n].get('_mov'):
            pv = m.grupos[n]['pv']; m.grupos[n]['pv'] = [pv[0] + dx, pv[1] + dy, pv[2] + dz]; m.grupos[n]['_mov'] = True

class ModeloCorpo(Modelo):
    """Somente corpos: caixas recebem canto inferior X/Z, salvo centro_xz explícito.
    A fábrica de móveis preserva sua convenção anterior."""
    def rbox(s, x, y, z, w, h, d, c='$1', r=None, rot=None, j=None, n=None, g=0, yc=False, centro_xz=False):
        if not centro_xz:
            x += w / 2
            z += d / 2
        return super().rbox(x, y, z, w, h, d, c, r, rot, j, n, g, yc)
