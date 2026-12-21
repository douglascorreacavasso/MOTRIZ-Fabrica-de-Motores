# -*- coding: utf-8 -*-
"""Comidas desenhadas (formas macias e arredondadas). 40 formas × cores/nomes -> cardápio da loja.
Escala: o prato/alimento cabe em ~0.5 de largura (o desenhador ajusta o enquadramento)."""
import math, random, unicodedata, zlib
from modelo import *

def N(t): return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')

def _prato(m, c='#fffaf2', r=0.28):
    m.cyl(0, 0, 0, r, 0.03, c, r=0.012); m.tor(0, 0.03, 0, r - 0.03, 0.008, '#e9dcc8')

def f_esfera(m, c, c2):  # maçã, laranja, tomate, ameixa...
    m.sph(0, 0.2, 0, 0.2, 0.18, 0.2, c=c); m.sph(0.0, 0.14, 0.0, 0.14, 0.12, 0.14, c=c2) if False else None
    m.cap([0, 0.36, 0], [0.01, 0.43, 0], 0.012, '#6b4a2a'); m.sph(0.07, 0.4, 0, 0.07, 0.025, 0.04, c='#5fc47a', rot=[0, 0, 25])
    m.sph(-0.07, 0.24, 0.16, 0.035, 0.05, 0.015, c='#ffffff', g=0.1)
def f_pera(m, c, c2):
    m.sph(0, 0.14, 0, 0.19, 0.15, 0.19, c=c); m.sph(0, 0.33, 0, 0.12, 0.15, 0.12, c=c); m.cap([0, 0.46, 0], [0.02, 0.52, 0], 0.012, '#6b4a2a'); m.sph(0.06, 0.5, 0, 0.06, 0.02, 0.035, c='#5fc47a', rot=[0, 0, 25])
def f_banana(m, c, c2):
    pts = [(-0.3, 0.12), (-0.2, 0.06), (-0.08, 0.03), (0.06, 0.04), (0.18, 0.1), (0.28, 0.2)]
    for a, b in zip(pts, pts[1:]): m.cap([a[0], a[1], 0], [b[0], b[1], 0], 0.065, c)
    m.sph(0.29, 0.22, 0, 0.035, c='#6b4a2a'); m.sph(-0.31, 0.12, 0, 0.03, c='#4a3220')
def f_uva(m, c, c2):
    for k, (x, y, z) in enumerate([(0, 0.35, 0), (-0.1, 0.28, 0.04), (0.1, 0.28, 0), (-0.05, 0.2, -0.06), (0.06, 0.2, 0.06), (0, 0.12, 0), (-0.1, 0.14, 0.05), (0.08, 0.1, -0.03)]):
        m.sph(x, y, z, 0.075, c=c)
    m.cap([0, 0.4, 0], [0.03, 0.5, 0], 0.012, '#6b4a2a'); m.sph(0.07, 0.46, 0, 0.07, 0.02, 0.04, c='#5fc47a', rot=[0, 0, 30])
def f_melancia(m, c, c2):
    m.sph(0, 0.0, 0, 0.3, 0.3, 0.3, c='#4fa860'); m.sph(0, 0.001, 0, 0.27, 0.001 + 0.27, 0.27, c='#ff6b7a') if False else None
    m.rbox(-0.3, 0.0, -0.2, 0.6, 0.02, 0.4, '#ff5f76', r=0.01);
    for k in range(5): m.sph(-0.18 + k * 0.09, 0.03, -0.02 + (k % 2) * 0.06, 0.015, 0.008, 0.02, c='#2b2937')
def f_abacaxi(m, c, c2):
    m.sph(0, 0.2, 0, 0.17, 0.22, 0.17, c='#f0b83a')
    for k in range(7): a = math.radians(k * 51); m.sph(math.sin(a) * 0.05, 0.47, math.cos(a) * 0.05, 0.035, 0.12, 0.012, c='#5fc47a', rot=[0, k * 51, 18])
    for k in range(6): m.sph(math.sin(k) * 0.15, 0.15 + (k % 3) * 0.08, 0.14, 0.02, 0.02, 0.01, c='#b87c1c')
def f_morango(m, c, c2):
    m.tcyl(0, 0.0, 0, 0.17, 0.05, 0.3, '#ff4f6a', r=0.07); m.sph(0, 0.31, 0, 0.12, 0.03, 0.12, c='#5fc47a')
    for k in range(8): a = math.radians(k * 45); m.sph(math.sin(a) * 0.14, 0.1 + (k % 3) * 0.06, math.cos(a) * 0.14, 0.012, 0.016, 0.01, c='#fff3a8')
def f_cereja(m, c, c2):
    for s in (-1, 1): m.sph(s * 0.09, 0.1, 0, 0.1, c=c); m.cap([s * 0.09, 0.2, 0], [0.0, 0.42, 0], 0.01, '#4a8a3a')
def f_cenoura(m, c, c2):
    m.tcyl(0, 0.04, 0, 0.1, 0.012, 0.42, '#ff8f3a', r=0.03, rot=[0, 0, 70], yc=True)
    for k in range(3): m.sph(-0.22 + k * 0.02, 0.05 + k * 0.03, 0.03 * (k - 1), 0.05, 0.015, 0.02, c='#5fc47a', rot=[0, 0, 40 + k * 10])
def f_brocolis(m, c, c2):
    m.cyl(0, 0, 0, 0.06, 0.2, '#9fd47a', r=0.02)
    for x, y, z, r in [(0, 0.3, 0, 0.14), (-0.1, 0.26, 0.04, 0.1), (0.1, 0.26, 0.04, 0.1), (0, 0.26, -0.1, 0.1)]: m.sph(x, y, z, r, c='#4fa860')
def f_milho(m, c, c2):
    m.cap([-0.2, 0.1, 0], [0.2, 0.1, 0], 0.09, '#f6d44a')
    for k in range(6): m.cap([-0.2 + k * 0.08, 0.1, 0.085], [-0.2 + k * 0.08, 0.1, 0.09], 0.02, '#ffe27a')
    m.sph(-0.2, 0.12, 0, 0.1, 0.05, 0.12, c='#5fc47a', rot=[0, 0, 30]); m.sph(-0.2, 0.08, 0, 0.1, 0.05, 0.1, c='#4fa860', rot=[0, 0, -30])
def f_pimentao(m, c, c2):
    m.sph(0, 0.2, 0, 0.17, 0.2, 0.17, c=c); m.cap([0, 0.38, 0], [0.01, 0.46, 0], 0.025, '#4fa860')
def f_folha(m, c, c2):  # alface/repolho
    for k in range(6): a = math.radians(k * 60); m.sph(math.sin(a) * 0.1, 0.12 + (k % 2) * 0.04, math.cos(a) * 0.1, 0.12, 0.1, 0.05, c=c if k % 2 else c2, rot=[0, k * 60, 30])
    m.sph(0, 0.18, 0, 0.12, 0.12, 0.12, c=c)
def f_cogumelo(m, c, c2):
    m.cyl(0, 0, 0, 0.07, 0.2, '#fff1dc', r=0.03); m.sph(0, 0.22, 0, 0.2, 0.12, 0.2, c=c)
    for k in range(5): a = math.radians(k * 72); m.sph(math.sin(a) * 0.1, 0.3, math.cos(a) * 0.1, 0.03, 0.02, 0.03, c='#ffffff')
def f_berinjela(m, c, c2):
    m.cap([-0.15, 0.12, 0], [0.12, 0.2, 0], 0.11, c); m.sph(0.14, 0.21, 0, 0.06, 0.03, 0.06, c='#4fa860')
def f_abobora(m, c, c2):
    for k in range(5): a = math.radians(k * 72); m.sph(math.sin(a) * 0.08, 0.15, math.cos(a) * 0.08, 0.12, 0.15, 0.12, c=c)
    m.cap([0, 0.28, 0], [0.01, 0.36, 0], 0.025, '#6b8a3a')
def f_bife(m, c, c2):
    _prato(m); m.rbox(-0.17, 0.03, -0.11, 0.34, 0.07, 0.22, c, r=0.05);
    for k in range(3): m.rbox(-0.12 + k * 0.08, 0.1, -0.08, 0.025, 0.004, 0.16, '#5a3320', r=0.002, rot=[0, 20, 0])
    m.sph(0.2, 0.06, 0.1, 0.05, 0.03, 0.05, c='#7bd58e')
def f_coxa(m, c, c2):
    m.sph(0, 0.14, 0, 0.19, 0.14, 0.15, c=c); m.cap([0.12, 0.12, 0], [0.32, 0.1, 0], 0.035, '#fff1dc'); m.sph(0.34, 0.12, 0.02, 0.05, c='#fff1dc'); m.sph(0.34, 0.1, -0.03, 0.045, c='#fff1dc')
def f_linguica(m, c, c2):
    _prato(m); m.cap([-0.15, 0.08, -0.04], [0.12, 0.08, -0.04], 0.055, c); m.cap([-0.12, 0.08, 0.07], [0.15, 0.08, 0.07], 0.055, c2)
def f_costela(m, c, c2):
    m.rbox(-0.22, 0, -0.14, 0.44, 0.12, 0.28, c, r=0.05)
    for k in range(4): m.cap([-0.15 + k * 0.1, 0.12, -0.14], [-0.15 + k * 0.1, 0.12, 0.2], 0.018, '#fff1dc')
def f_peixe(m, c, c2):
    m.sph(0, 0.14, 0, 0.26, 0.14, 0.1, c=c); m.sph(-0.28, 0.14, 0, 0.1, 0.12, 0.02, c=c2, rot=[0, 0, 45]); m.sph(0.14, 0.18, 0.08, 0.025, c='#14121e'); m.sph(0.0, 0.26, 0, 0.1, 0.05, 0.015, c=c2)
def f_camarao(m, c, c2):
    pts = [(0.2, 0.08), (0.1, 0.18), (-0.05, 0.2), (-0.17, 0.12), (-0.2, 0.02)]
    for a, b in zip(pts, pts[1:]): m.cap([a[0], a[1], 0], [b[0], b[1], 0], 0.05, c)
    m.sph(-0.23, 0.0, 0, 0.07, 0.02, 0.09, c=c2); m.cap([0.22, 0.1, 0.0], [0.34, 0.2, 0.05], 0.008, c2)
def f_pao(m, c, c2):
    m.rbox(-0.25, 0, -0.14, 0.5, 0.26, 0.28, c, r=0.12); m.rbox(-0.22, 0.2, -0.1, 0.44, 0.02, 0.2, '#fff1d0', r=0.01) if False else None
    for k in range(3): m.rbox(-0.12 + k * 0.1, 0.22, -0.02, 0.05, 0.012, 0.16, '#e8c28a', r=0.004, rot=[0, 0, 0])
def f_baguete(m, c, c2):
    m.cap([-0.3, 0.06, 0], [0.3, 0.06, 0], 0.06, c)
    for k in range(4): m.rbox(-0.18 + k * 0.12, 0.1, -0.05, 0.03, 0.012, 0.1, '#e8c28a', r=0.004, rot=[0, 35, 0])
def f_croissant(m, c, c2):
    pts = [(-0.3, 0.05), (-0.2, 0.12), (-0.07, 0.17), (0.07, 0.17), (0.2, 0.12), (0.3, 0.05)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])): m.cap([a[0], a[1], 0], [b[0], b[1], 0], 0.08 - abs(k - 2) * 0.015, c if k % 2 else c2)
def f_fatia_pao(m, c, c2):
    m.rbox(-0.18, 0, -0.03, 0.36, 0.34, 0.06, '#e8c28a', r=0.025); m.rbox(-0.15, 0.03, 0.025, 0.3, 0.28, 0.01, '#fff1d0', r=0.02); m.sph(0, 0.36, 0, 0.17, 0.08, 0.03, c='#e8c28a')
def f_queijo(m, c, c2):
    m.rbox(-0.22, 0, -0.15, 0.44, 0.2, 0.3, c, r=0.04);
    for x, z, r in [(-0.1, 0.16, 0.04), (0.1, 0.16, 0.03), (0.2, 0.05, 0.035)]: m.sph(x, 0.1, z, r, c='#e0a63a')
def f_bolo(m, c, c2):
    m.cyl(0, 0, 0, 0.26, 0.12, c, r=0.04); m.cyl(0, 0.12, 0, 0.26, 0.04, '#fff6ea', r=0.015); m.cyl(0, 0.16, 0, 0.22, 0.12, c2, r=0.04); m.cyl(0, 0.28, 0, 0.23, 0.04, '#fff6ea', r=0.015)
    for k in range(6): a = math.radians(k * 60); m.sph(math.sin(a) * 0.16, 0.34, math.cos(a) * 0.16, 0.03, c=ROSA)
    m.cyl(0, 0.32, 0, 0.012, 0.1, '#ffffff'); m.sph(0, 0.45, 0, 0.022, 0.03, 0.022, c=AMARELO, g=1)
def f_cupcake(m, c, c2):
    m.tcyl(0, 0, 0, 0.13, 0.17, 0.14, c2, r=0.02); m.sph(0, 0.2, 0, 0.17, 0.1, 0.17, c=c); m.sph(0, 0.3, 0, 0.11, 0.07, 0.11, c=c); m.sph(0, 0.38, 0, 0.05, c=VERM)
def f_donut(m, c, c2):
    m.tor(0, 0.07, 0, 0.17, 0.07, '#e8b878', rot=[0, 0, 0]); m.tor(0, 0.11, 0, 0.17, 0.05, c)
    for k in range(7): a = math.radians(k * 51); m.cap([math.sin(a) * 0.17, 0.16, math.cos(a) * 0.17], [math.sin(a) * 0.17 + 0.02, 0.165, math.cos(a) * 0.17], 0.008, [AMARELO, NEON, '#ffffff'][k % 3])
def f_biscoito(m, c, c2):
    m.cyl(0, 0, 0, 0.2, 0.05, c, r=0.02)
    for k in range(6): a = math.radians(k * 60 + 20); m.sph(math.sin(a) * 0.11, 0.05, math.cos(a) * 0.11, 0.03, 0.015, 0.03, c=c2)
def f_torta(m, c, c2):
    m.cyl(0, 0, 0, 0.27, 0.1, '#e8c28a', r=0.03); m.cyl(0, 0.08, 0, 0.23, 0.04, c, r=0.015)
    for k in range(8): a = math.radians(k * 45); m.sph(math.sin(a) * 0.12, 0.13, math.cos(a) * 0.12, 0.035, c=c2)
    m.rbox(0.0, 0.0, 0.0, 0.3, 0.12, 0.002, '#fff6ea', r=0.0) if False else None
def f_pizza(m, c, c2):
    m.cyl(0, 0, 0, 0.3, 0.04, '#e8b86a', r=0.015); m.cyl(0, 0.04, 0, 0.27, 0.012, '#ffd96a', r=0.005)
    for k in range(7): a = math.radians(k * 51 + 10); r = 0.12 + (k % 2) * 0.06; m.cyl(math.sin(a) * r, 0.05, math.cos(a) * r, 0.045, 0.014, c, r=0.006)
    for k in range(5): a = math.radians(k * 72 + 30); m.sph(math.sin(a) * 0.17, 0.062, math.cos(a) * 0.17, 0.02, 0.008, 0.012, c=c2)
def f_hamburguer(m, c, c2):
    m.sph(0, 0.04, 0, 0.26, 0.06, 0.26, c='#e8a850'); m.cyl(0, 0.04, 0, 0.26, 0.05, '#7a4a30', r=0.02); m.cyl(0, 0.09, 0, 0.28, 0.02, '#ffd24a', r=0.008); m.cyl(0, 0.11, 0, 0.28, 0.03, '#6fc47a', r=0.012)
    m.sph(0, 0.2, 0, 0.26, 0.12, 0.26, c='#e8a850')
    for k in range(6): a = math.radians(k * 60); m.sph(math.sin(a) * 0.13, 0.3, math.cos(a) * 0.13, 0.02, 0.008, 0.012, c='#fff6e0')
def f_sanduiche(m, c, c2):
    m.rbox(-0.22, 0, -0.14, 0.44, 0.06, 0.28, '#e8c28a', r=0.03); m.rbox(-0.2, 0.06, -0.12, 0.4, 0.03, 0.24, '#6fc47a', r=0.01); m.rbox(-0.2, 0.09, -0.12, 0.4, 0.04, 0.24, c, r=0.015); m.rbox(-0.2, 0.13, -0.12, 0.4, 0.03, 0.24, '#ffd24a', r=0.01); m.rbox(-0.22, 0.16, -0.14, 0.44, 0.07, 0.28, '#e8c28a', r=0.03)
def f_cachorro_quente(m, c, c2):
    m.cap([-0.25, 0.06, 0], [0.25, 0.06, 0], 0.075, '#e8c28a'); m.cap([-0.27, 0.1, 0], [0.27, 0.1, 0], 0.045, c); m.cap([-0.2, 0.14, 0], [0.2, 0.14, 0], 0.012, VERM);
def f_taco(m, c, c2):
    m.tcyl(0, 0.0, 0, 0.26, 0.26, 0.04, '#f0c470', r=0.015, rot=[0, 0, 0]) if False else None
    m.sph(0, 0.12, 0, 0.26, 0.14, 0.1, c='#f0c470'); m.sph(0, 0.18, 0, 0.22, 0.08, 0.06, c='#6fc47a'); m.sph(0, 0.2, 0.0, 0.16, 0.05, 0.05, c=c); m.sph(0.0, 0.22, 0.0, 0.1, 0.03, 0.03, c=c2)
def f_sushi(m, c, c2):
    for k in range(3): m.rbox(-0.3 + k * 0.21, 0, -0.08, 0.17, 0.09, 0.16, '#fff8ee', r=0.045); m.rbox(-0.31 + k * 0.21, 0.08, -0.095, 0.19, 0.04, 0.19, [c, c2, '#ff8f6a'][k], r=0.02)
def f_tigela(m, c, c2):  # macarrão/sopa/arroz
    m.tcyl(0, 0, 0, 0.12, 0.26, 0.2, '#fffaf2', r=0.03); m.tor(0, 0.2, 0, 0.26, 0.012, '#fffaf2'); m.cyl(0, 0.17, 0, 0.23, 0.03, c, r=0.01)
    m.sph(0.05, 0.2, 0.02, 0.09, 0.04, 0.09, c=c2); m.sph(-0.08, 0.2, -0.04, 0.06, 0.03, 0.06, c='#7bd58e'); m.cap([0.0, 0.34, 0], [0.02, 0.44, 0], 0.012, '#ffffff', g=0.1) if False else None
def f_salada(m, c, c2):
    m.tcyl(0, 0, 0, 0.12, 0.28, 0.2, '#fffaf2', r=0.03)
    for k in range(7): a = math.radians(k * 51); m.sph(math.sin(a) * 0.12, 0.24, math.cos(a) * 0.12, 0.09, 0.05, 0.08, c=[c, c2, '#ff6b4a'][k % 3])
    m.sph(0, 0.27, 0, 0.1, 0.06, 0.1, c=c)
def f_sorvete(m, c, c2):
    m.tcyl(0, 0, 0, 0.001 + 0.01, 0.12, 0.3, '#e8b878', r=0.01, rot=[0, 0, 0]); m.sph(0, 0.36, 0, 0.14, c=c); m.sph(0, 0.5, 0, 0.12, c=c2); m.sph(0, 0.6, 0, 0.03, c=VERM)
def f_picole(m, c, c2):
    m.rbox(-0.015, 0, -0.01, 0.03, 0.2, 0.02, '#e8c28a', r=0.01); m.rbox(-0.1, 0.2, -0.04, 0.2, 0.34, 0.08, c, r=0.07); m.rbox(-0.1, 0.2, -0.04, 0.2, 0.1, 0.08, c2, r=0.05)
def f_chocolate(m, c, c2):
    m.rbox(-0.2, 0, -0.12, 0.4, 0.04, 0.24, c, r=0.015)
    for i in range(4):
        for j in range(2): m.rbox(-0.18 + i * 0.09, 0.04, -0.1 + j * 0.11, 0.075, 0.012, 0.09, c2, r=0.008)
def f_bala(m, c, c2):
    m.sph(0, 0.1, 0, 0.1, c=c); m.sph(-0.14, 0.1, 0, 0.05, 0.05, 0.002, c=c2, rot=[0, 0, 0]); m.cap([-0.1, 0.1, 0], [-0.18, 0.1, 0.0], 0.04, c2); m.cap([0.1, 0.1, 0], [0.18, 0.1, 0], 0.04, c2)
def f_pudim(m, c, c2):
    m.tcyl(0, 0.0, 0, 0.16, 0.12, 0.22, c, r=0.04); m.sph(0, 0.22, 0, 0.13, 0.03, 0.13, c='#8a4a1c'); m.sph(0.15, 0.1, 0.1, 0.04, 0.08, 0.04, c='#8a4a1c')
def f_pipoca(m, c, c2):
    m.tcyl(0, 0, 0, 0.16, 0.22, 0.3, c, r=0.02)
    for k in range(10): a = math.radians(k * 36); m.sph(math.sin(a) * 0.12, 0.34 + (k % 3) * 0.04, math.cos(a) * 0.12, 0.06, c='#fff3b8')
    for s in range(3): m.rbox(-0.15 + s * 0.1, 0.02, 0.2, 0.08, 0.24, 0.005, c2, r=0.002)
def f_batata_frita(m, c, c2):
    m.tcyl(0, 0, 0, 0.14, 0.2, 0.24, VERM, r=0.02)
    for k in range(9): m.rbox(-0.1 + (k % 3) * 0.08, 0.2, -0.1 + (k // 3) * 0.08, 0.035, 0.26 - (k % 2) * 0.05, 0.035, '#f6d44a', r=0.01, rot=[(k % 3 - 1) * 6, 0, (k // 3 - 1) * 6])
def f_copo(m, c, c2):
    m.tcyl(0, 0, 0, 0.12, 0.16, 0.4, '#e6f6ff', r=0.015, g=0.0); m.tcyl(0, 0.02, 0, 0.105, 0.145, 0.3, c, r=0.01, g=0.1)
    m.cap([0.03, 0.2, 0], [0.08, 0.52, 0], 0.012, c2); m.sph(0, 0.42, 0, 0.1, 0.02, 0.1, c='#ffffff', g=0.0)
def f_garrafa(m, c, c2):
    m.cyl(0, 0, 0, 0.12, 0.34, c, r=0.04); m.tcyl(0, 0.34, 0, 0.12, 0.05, 0.18, c, r=0.03); m.cyl(0, 0.5, 0, 0.055, 0.05, c2, r=0.015); m.rbox(-0.1, 0.1, 0.1, 0.2, 0.14, 0.012, '#ffffff', r=0.004)
def f_lata(m, c, c2):
    m.cyl(0, 0, 0, 0.1, 0.32, c, r=0.02); m.cyl(0, 0.32, 0, 0.09, 0.015, METAL, r=0.005); m.rbox(-0.09, 0.1, 0.095, 0.18, 0.12, 0.01, c2, r=0.004); m.tor(0, 0.33, 0, 0.04, 0.008, METAL2)
def f_caneca(m, c, c2):
    m.cyl(0, 0, 0, 0.12, 0.2, c, r=0.03); m.tor(0.13, 0.1, 0, 0.06, 0.017, c, rot=[90, 0, 0]); m.cyl(0, 0.17, 0, 0.1, 0.02, '#7a4a30', r=0.005)
    for k in range(2): m.sph(-0.02 + k * 0.04, 0.3 + k * 0.05, 0, 0.02, c='#ffffff', g=0.0)
def f_ovo(m, c, c2):
    m.sph(0, 0.16, 0, 0.12, 0.16, 0.12, c=c)
def f_ovo_frito(m, c, c2):
    _prato(m, '#fffaf2', 0.26); m.cyl(0.0, 0.03, 0.0, 0.18, 0.012, '#ffffff', r=0.005); m.sph(0.02, 0.05, 0.0, 0.07, 0.04, 0.07, c=c)
def f_panqueca(m, c, c2):
    for k in range(4): m.cyl(0, k * 0.05, 0, 0.22 - k * 0.005, 0.045, '#f0c470', r=0.015)
    m.sph(0, 0.22, 0, 0.1, 0.03, 0.1, c='#ffe27a'); m.sph(0.14, 0.2, 0.06, 0.05, 0.015, 0.05, c=c); m.sph(0, 0.24, 0, 0.03, c=c2)
def f_marmita(m, c, c2):
    m.rbox(-0.3, 0, -0.2, 0.6, 0.1, 0.4, '#f6f0e6', r=0.05); m.rbox(-0.27, 0.06, -0.17, 0.26, 0.06, 0.34, '#fffaf2', r=0.03); m.sph(-0.14, 0.12, 0, 0.1, 0.05, 0.12, c=c); m.sph(0.08, 0.1, -0.08, 0.1, 0.05, 0.08, c=c2); m.sph(0.15, 0.1, 0.1, 0.07, 0.04, 0.07, c='#7bd58e'); m.rbox(-0.3, 0.1, -0.2, 0.6, 0.02, 0.4, '#ffffff', r=0.01) if False else None
def f_bateria_robo(m, c, c2):  # comida de robô
    m.rbox(-0.1, 0, -0.1, 0.2, 0.34, 0.2, c, r=0.05); m.rbox(-0.05, 0.34, -0.05, 0.1, 0.05, 0.1, METAL, r=0.02); m.rbox(-0.08, 0.12, 0.095, 0.16, 0.14, 0.01, c2, r=0.005, g=0.9); m.sph(0, 0.2, 0.11, 0.03, c=NEON, g=1)
def f_graos(m, c, c2):
    m.sph(0, 0.1, 0, 0.2, 0.1, 0.2, c=c)
    for k in range(10): a = math.radians(k * 36); m.sph(math.sin(a) * 0.12, 0.18 + (k % 2) * 0.01, math.cos(a) * 0.12, 0.03, 0.02, 0.02, c=c2, rot=[0, k * 36, 0])

FORMAS = {k[2:]: v for k, v in dict(globals()).items() if k.startswith('f_') and callable(v)}

# palavras-chave -> (forma, cor, cor2)
CHAVES = [
 (('maca', 'tomate', 'caqui', 'ameixa', 'pessego', 'nectarina', 'goiaba', 'romã', 'roma', 'pitanga', 'acerola', 'laranja', 'tangerina', 'mexerica', 'limao', 'kiwi', 'manga', 'maracuja', 'cacau', 'figo', 'caju', 'jabuticaba', 'lichia', 'pitaya', 'carambola', 'jaca', 'coco', 'fruta'), 'esfera'),
 (('pera',), 'pera'), (('banana',), 'banana'), (('uva',), 'uva'), (('melancia', 'melao', 'mamao'), 'melancia'), (('abacaxi',), 'abacaxi'), (('morango', 'framboesa', 'amora'), 'morango'), (('cereja', 'mirtilo', 'jabuticaba'), 'cereja'),
 (('cenoura', 'beterraba', 'rabanete', 'nabo', 'mandioca', 'batata doce', 'inhame'), 'cenoura'), (('brocolis', 'couve-flor', 'couve flor'), 'brocolis'), (('milho',), 'milho'), (('pimentao', 'pimenta', 'chuchu'), 'pimentao'),
 (('alface', 'repolho', 'couve', 'espinafre', 'rucula', 'agriao', 'acelga', 'folha'), 'folha'), (('cogumelo', 'champignon', 'shimeji'), 'cogumelo'), (('berinjela', 'pepino', 'abobrinha', 'quiabo', 'vagem'), 'berinjela'), (('abobora', 'moranga'), 'abobora'),
 (('bife', 'picanha', 'file', 'carne', 'churrasco', 'cupim', 'alcatra', 'maminha', 'hamburguer de carne'), 'bife'), (('coxa', 'frango', 'galinha', 'peru', 'asa', 'sobrecoxa'), 'coxa'), (('linguica', 'salsicha', 'calabresa', 'bacon', 'presunto', 'mortadela', 'salame'), 'linguica'), (('costela', 'porco', 'lombo', 'pernil'), 'costela'),
 (('peixe', 'salmao', 'atum', 'tilapia', 'sardinha', 'bacalhau', 'truta', 'pescada', 'merluza', 'robalo', 'tainha'), 'peixe'), (('camarao', 'lagosta', 'siri', 'caranguejo', 'lula', 'polvo', 'mexilhao', 'ostra', 'marisco'), 'camarao'),
 (('baguete',), 'baguete'), (('croissant', 'pastel', 'empada', 'coxinha', 'esfiha'), 'croissant'), (('torrada', 'pao de forma', 'fatia'), 'fatia_pao'), (('pao', 'bisnaga', 'broa', 'brioche', 'focaccia', 'pao de queijo'), 'pao'),
 (('queijo', 'mussarela', 'parmesao', 'ricota', 'cottage', 'requeijao', 'manteiga', 'iogurte', 'coalho'), 'queijo'), (('bolo', 'cake'), 'bolo'), (('cupcake', 'muffin', 'brigadeiro', 'beijinho', 'cajuzinho'), 'cupcake'), (('donut', 'rosquinha', 'sonho'), 'donut'),
 (('biscoito', 'bolacha', 'cookie', 'wafer', 'rosca', 'rabanada'), 'biscoito'), (('torta', 'tarte', 'quiche', 'cheesecake', 'strudel'), 'torta'), (('pizza',), 'pizza'), (('hamburguer', 'burger', 'x-'), 'hamburguer'),
 (('sanduiche', 'misto', 'wrap', 'bauru', 'tosta'), 'sanduiche'), (('cachorro-quente', 'hot dog', 'hot-dog'), 'cachorro_quente'), (('taco', 'burrito', 'nacho', 'tortilla', 'quesadilla'), 'taco'), (('sushi', 'sashimi', 'temaki', 'onigiri', 'niguiri', 'maki'), 'sushi'),
 (('sopa', 'caldo', 'macarrao', 'espaguete', 'lasanha', 'nhoque', 'ramen', 'yakisoba', 'risoto', 'arroz', 'feijoada', 'feijao', 'canja', 'mingau', 'cuscuz', 'strogonoff', 'curry', 'guisado', 'ensopado', 'moqueca', 'bobo', 'angu', 'pure', 'tutu', 'virado', 'pirao'), 'tigela'),
 (('salada', 'ceviche', 'tabule', 'vinagrete'), 'salada'), (('sorvete', 'gelato', 'acai'), 'sorvete'), (('picole', 'sacole', 'geladinho', 'paleta'), 'picole'), (('chocolate', 'barra', 'bombom', 'trufa'), 'chocolate'), (('bala', 'pirulito', 'goma', 'jujuba', 'caramelo', 'doce de leite', 'paçoca', 'pacoca', 'pe de moleque', 'cocada'), 'bala'),
 (('pudim', 'flan', 'mousse', 'gelatina', 'creme', 'manjar', 'pave', 'tiramisu', 'brulee', 'canjica', 'curau'), 'pudim'), (('pipoca', 'amendoim', 'castanha', 'pistache', 'noz', 'avela', 'granola', 'torresmo', 'chips', 'salgadinho'), 'pipoca'), (('batata frita', 'batata-frita', 'frita', 'fritas', 'mandioca frita', 'onion'), 'batata_frita'),
 (('suco', 'refrigerante', 'vitamina', 'milkshake', 'shake', 'agua de coco', 'limonada', 'smoothie', 'leite', 'cha gelado'), 'copo'), (('garrafa', 'agua', 'vinho', 'cerveja', 'cidra', 'kombucha', 'cha mate', 'guarana'), 'garrafa'), (('lata', 'energetico', 'isotonico', 'soda'), 'lata'), (('cafe', 'cha', 'chocolate quente', 'capuccino', 'expresso', 'latte'), 'caneca'),
 (('ovo',), 'ovo'), (('omelete', 'ovos mexidos', 'ovo frito'), 'ovo_frito'), (('panqueca', 'waffle', 'crepe', 'tapioca', 'beiju'), 'panqueca'), (('marmita', 'prato feito', 'pf', 'combo'), 'marmita'), (('bateria', 'oleo', 'graxa', 'parafuso', 'fio', 'circuito', 'chip', 'energia', 'combustivel'), 'bateria_robo'),
 (('trigo', 'farinha', 'aveia', 'centeio', 'cereal', 'semente', 'grao', 'lentilha', 'ervilha', 'grao-de-bico', 'soja', 'quinoa'), 'graos'),
]
PADRAO_CAT = {'frutas': 'esfera', 'verduras': 'folha', 'carnes': 'bife', 'peixes': 'peixe', 'massas': 'pao', 'lanches': 'sanduiche', 'brasileiros': 'marmita', 'mundo': 'sushi', 'doces': 'bolo', 'laticinios': 'queijo', 'bebidas': 'copo', 'petiscos': 'pipoca', 'cafe': 'panqueca', 'sopas': 'tigela'}
CORES_CHAVE = [(('vermelh', 'morango', 'tomate', 'maca', 'cereja', 'pimenta', 'romã', 'pitanga', 'ketchup'), '#ff5a64'), (('laranja', 'cenoura', 'abobora', 'manga', 'mexerica', 'tangerina', 'caju'), '#ffa04a'), (('limao', 'kiwi', 'verde', 'abacate', 'pepino', 'alface', 'brocolis', 'couve', 'espinafre'), '#7bd58e'),
               (('uva', 'beterraba', 'berinjela', 'acai', 'amora', 'jabuticaba', 'roxo', 'mirtilo', 'ameixa'), '#9a6bd8'), (('banana', 'milho', 'abacaxi', 'limonada', 'manteiga', 'queijo', 'amarel', 'maracuja', 'mamao'), '#f6d44a'), (('chocolate', 'cafe', 'cacau', 'bolo de chocolate', 'brigadeiro', 'feijao', 'bife', 'carne', 'churrasco', 'paçoca'), '#8a5a3a'),
               (('rosa', 'goiaba', 'melancia', 'camarao', 'salmao', 'presunto', 'lagosta', 'sorvete de morango'), '#ff9fb8'), (('azul', 'blueberry', 'curacao'), '#6aa8ff'), (('leite', 'arroz', 'cocada', 'coco', 'iogurte', 'tapioca', 'baunilha', 'cream', 'nata'), '#fff3e0')]
SECOND = ['#ffd24a', '#ff8f6a', '#9fe8c0', '#fff3b8', '#ff7fb8', '#b9a4ff', '#7fd3ff']

def _bate(n, kw):
    k = N(kw)
    return (' ' + k + ' ') in n or (' ' + k + 's ') in n

# prioridade: pratos e preparos antes de frutas/ingredientes (ex.: "torta de morango" é torta)
PRIORIDADE = ['pizza', 'torta', 'bolo', 'sorvete', 'picole', 'hamburguer', 'sanduiche', 'cachorro_quente', 'taco', 'sushi', 'tigela', 'salada', 'copo', 'garrafa', 'lata', 'caneca', 'panqueca', 'cupcake', 'donut', 'biscoito',
              'pudim', 'chocolate', 'bala', 'pipoca', 'batata_frita', 'croissant', 'baguete', 'fatia_pao', 'queijo', 'marmita', 'bateria_robo']

def escolher(nome, cat='', seed=0):
    n = ' ' + N(nome).replace('-', ' ').replace(',', ' ') + ' '; forma = None
    ordem = sorted(CHAVES, key=lambda cf: (0 if cf[1] in PRIORIDADE else 1, PRIORIDADE.index(cf[1]) if cf[1] in PRIORIDADE else 0))
    for palavras, f in ordem:
        if any(_bate(n, p.replace('-', ' ')) for p in palavras): forma = f; break
    forma = forma or PADRAO_CAT.get(cat, 'pao')
    cor = None
    for palavras, c in CORES_CHAVE:
        if any(N(p) in n for p in palavras): cor = c; break
    r = random.Random(zlib.crc32((n + str(seed)).encode()))
    cor = cor or ['#f2a7c9', '#ffb98f', '#9fe0b5', '#f6e08a', '#b9a5ee', '#8fd0f2', '#ffc9a8', '#e8c28a'][r.randrange(8)]
    return forma, cor, SECOND[r.randrange(len(SECOND))]

def construir(nome, cat='', seed=0):
    forma, c, c2 = escolher(nome, cat, seed)
    m = Modelo(nome, 'comida'); FORMAS[forma](m, c, c2)
    m.meta = dict(forma=forma, pal=[c, c2, '#fff0d8'])
    return m
