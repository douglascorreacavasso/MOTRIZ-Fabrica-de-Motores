# -*- coding: utf-8 -*-
"""Móveis e utilidades da casa do XODÓ (escala real: 1.0 = 1 unidade da Oficina). Cores: $1 principal, $2 detalhe, $3 madeira/tecido claro.
Cada construtor aceita fator de tamanho (fw, fd, fh) para dar variações de dimensão."""
from modelo import *

def _pe(m, x, z, h=0.12, r=0.035, c='$2'):
    m.cyl(x, 0, z, r, h, c, r=r * 0.35)

def cama(m, fw=1, fd=1, fh=1):
    w, d = 1.2 * fw, 1.7 * fd
    for sx in (-1, 1):
        for sz in (-1, 1): _pe(m, sx * (w / 2 - 0.08), sz * (d / 2 - 0.08), 0.14)
    m.rbox(-w / 2, 0.12, -d / 2, w, 0.14, d, '$2', r=0.05)
    m.rbox(-w / 2 + 0.03, 0.26, -d / 2 + 0.05, w - 0.06, 0.2, d - 0.1, '$3', r=0.09)
    m.rbox(-w / 2 + 0.02, 0.4, -d / 2 + 0.78 * fd, w - 0.04, 0.1, d * 0.58, '$1', r=0.05)
    for sx in (-1, 1): m.rbox(sx * w * 0.24 - w * 0.19, 0.46, -d / 2 + 0.08, w * 0.38, 0.12, 0.34, '#fffaf6', r=0.06)
    m.rbox(-w / 2, 0.12, -d / 2 - 0.08, w, 0.78 * fh, 0.1, '$2', r=0.08); m.rbox(-w / 2 + 0.08, 0.3, -d / 2 - 0.03, w - 0.16, 0.4 * fh, 0.06, '$1', r=0.05)

def sofa(m, fw=1, fd=1, fh=1):
    w, d = 1.9 * fw, 0.85 * fd
    m.rbox(-w / 2, 0.08, -d / 2, w, 0.26, d, '$1', r=0.1)
    m.rbox(-w / 2, 0.08, -d / 2, w, 0.62 * fh, 0.22, '$1', r=0.1)
    for sx in (-1, 1): m.rbox(sx * (w / 2 - 0.09) - 0.09, 0.08, -d / 2, 0.18, 0.5, d, '$2', r=0.09)
    n = 2 if fw < 1.2 else 3
    for k in range(n): m.rbox(-w / 2 + 0.18 + k * (w - 0.36) / n + 0.01, 0.34, -d / 2 + 0.2, (w - 0.4) / n - 0.02, 0.14, d - 0.26, '$3', r=0.06)
    for k in range(n): m.rbox(-w / 2 + 0.2 + k * (w - 0.4) / n, 0.46, -d / 2 + 0.06, (w - 0.4) / n - 0.04, 0.34 * fh, 0.14, '$3', r=0.07, rot=[-8, 0, 0])
    for sx in (-1, 1):
        for sz in (-1, 1): _pe(m, sx * (w / 2 - 0.1), sz * (d / 2 - 0.1), 0.1, 0.03)

def poltrona(m, fw=1, fd=1, fh=1):
    w, d = 0.8 * fw, 0.8 * fd
    m.rbox(-w / 2, 0.08, -d / 2, w, 0.24, d, '$1', r=0.1); m.rbox(-w / 2, 0.08, -d / 2, w, 0.72 * fh, 0.2, '$1', r=0.1)
    for sx in (-1, 1): m.rbox(sx * (w / 2 - 0.08) - 0.08, 0.08, -d / 2 + 0.1, 0.16, 0.42, d - 0.1, '$2', r=0.07)
    m.rbox(-w / 2 + 0.16, 0.3, -d / 2 + 0.16, w - 0.32, 0.12, d - 0.2, '$3', r=0.06)
    for sx in (-1, 1):
        for sz in (-1, 1): _pe(m, sx * (w / 2 - 0.1), sz * (d / 2 - 0.1), 0.1, 0.03)

def mesa(m, fw=1, fd=1, fh=1, redonda=False):
    w, d, h = 1.2 * fw, 0.7 * fd, 0.72 * fh
    if redonda:
        m.cyl(0, h - 0.06, 0, w * 0.45, 0.06, '$1', r=0.025); m.cyl(0, 0.04, 0, 0.07, h - 0.1, '$2'); m.cyl(0, 0, 0, w * 0.22, 0.05, '$2', r=0.02)
    else:
        m.rbox(-w / 2, h - 0.06, -d / 2, w, 0.06, d, '$1', r=0.025)
        for sx in (-1, 1):
            for sz in (-1, 1): m.rbox(sx * (w / 2 - 0.1) - 0.03, 0, sz * (d / 2 - 0.1) - 0.03, 0.06, h - 0.06, 0.06, '$2', r=0.02)

def mesa_redonda(m, fw=1, fd=1, fh=1): mesa(m, fw, fd, fh, True)

def cadeira(m, fw=1, fd=1, fh=1):
    w = 0.42 * fw; d = 0.42 * fd
    m.rbox(-w / 2, 0.42, -d / 2, w, 0.06, d, '$1', r=0.03)
    for sx in (-1, 1):
        for sz in (-1, 1): m.rbox(sx * (w / 2 - 0.03) - 0.02, 0, sz * (d / 2 - 0.03) - 0.02, 0.04, 0.42, 0.04, '$2', r=0.015)
    m.rbox(-w / 2, 0.48, -d / 2, w, 0.42 * fh, 0.05, '$1', r=0.03)

def banqueta(m, fw=1, fd=1, fh=1):
    m.cyl(0, 0.4 * fh, 0, 0.2 * fw, 0.07, '$1', r=0.03)
    for k in range(3):
        import math; a = math.radians(k * 120 + 30); m.cap([math.sin(a) * 0.05, 0.4 * fh, math.cos(a) * 0.05], [math.sin(a) * 0.16, 0.0, math.cos(a) * 0.16], 0.02, '$2')

def estante(m, fw=1, fd=1, fh=1, n=4):
    w, d, h = 0.9 * fw, 0.34 * fd, 1.7 * fh
    m.rbox(-w / 2, 0, -d / 2, 0.05, h, d, '$1', r=0.02); m.rbox(w / 2 - 0.05, 0, -d / 2, 0.05, h, d, '$1', r=0.02)
    m.rbox(-w / 2, 0, -d / 2, w, 0.05, d, '$1', r=0.02); m.rbox(-w / 2, h - 0.05, -d / 2, w, 0.05, d, '$1', r=0.02)
    m.rbox(-w / 2, 0.05, -d / 2, w, h - 0.1, 0.02, '$2', r=0.01)
    import random
    rnd = random.Random(int(w * 100 + h * 10))
    cores = ['$2', '$3', '#ff8fb8', '#8fd8ff', '#ffd98f', '#b9a4ff', '#9fe8c0']
    for k in range(1, n):
        y = k * (h - 0.05) / n; m.rbox(-w / 2, y, -d / 2, w, 0.035, d, '$1', r=0.012)
        x = -w / 2 + 0.07
        while x < w / 2 - 0.12:
            bw = rnd.choice([0.04, 0.05, 0.06, 0.07]); bh = (h - 0.05) / n - 0.1 - rnd.random() * 0.08
            if x + bw > w / 2 - 0.06: break
            m.rbox(x, y + 0.035, -d / 2 + 0.06, bw, bh, d - 0.12, rnd.choice(cores), r=0.012); x += bw + 0.008
            if rnd.random() < 0.12: x += 0.12
    top_y = (n - 1) * (h - 0.05) / n
    m.rbox(-w / 2, 0, -d / 2, w, 0.06, d, '$2', r=0.02)

def estante_baixa(m, fw=1, fd=1, fh=1): estante(m, fw * 1.2, fd, fh * 0.45, 2)
def estante_alta(m, fw=1, fd=1, fh=1): estante(m, fw * 0.8, fd, fh * 1.25, 6)

def armario(m, fw=1, fd=1, fh=1):
    w, d, h = 1.0 * fw, 0.5 * fd, 1.8 * fh
    m.rbox(-w / 2, 0.06, -d / 2, w, h, d, '$1', r=0.04); m.rbox(-w / 2 - 0.01, 0, -d / 2 - 0.01, w + 0.02, 0.07, d + 0.02, '$2', r=0.02)
    for sx in (-1, 1):
        m.rbox(sx * w / 4 - w / 4 + 0.015 + (w / 4 if sx > 0 else 0) * 0, 0.1, d / 2 - 0.005, w / 2 - 0.03, h - 0.08, 0.02, '$3', r=0.02) if False else None
    m.rbox(-w / 2 + 0.03, 0.1, d / 2 - 0.005, w / 2 - 0.04, h - 0.08, 0.02, '$3', r=0.02); m.rbox(0.01, 0.1, d / 2 - 0.005, w / 2 - 0.04, h - 0.08, 0.02, '$3', r=0.02)
    for sx in (-1, 1): m.cyl(sx * 0.06, h * 0.45, d / 2 + 0.03, 0.02, 0.02, '$2', rot=[90, 0, 0])

def comoda(m, fw=1, fd=1, fh=1):
    w, d, h = 1.0 * fw, 0.45 * fd, 0.8 * fh
    for sx in (-1, 1):
        for sz in (-1, 1): _pe(m, sx * (w / 2 - 0.08), sz * (d / 2 - 0.08), 0.1, 0.03)
    m.rbox(-w / 2, 0.1, -d / 2, w, h - 0.1, d, '$1', r=0.04); m.rbox(-w / 2 - 0.01, h - 0.02, -d / 2 - 0.01, w + 0.02, 0.04, d + 0.02, '$3', r=0.02)
    for k in range(3):
        y = 0.14 + k * (h - 0.2) / 3; m.rbox(-w / 2 + 0.04, y, d / 2 - 0.005, w - 0.08, (h - 0.2) / 3 - 0.03, 0.02, '$2', r=0.02); m.rbox(-0.06, y + (h - 0.2) / 6 - 0.012, d / 2 + 0.01, 0.12, 0.024, 0.02, '$3', r=0.01)

def escrivaninha(m, fw=1, fd=1, fh=1):
    w, d, h = 1.3 * fw, 0.62 * fd, 0.75 * fh
    m.rbox(-w / 2, h - 0.05, -d / 2, w, 0.05, d, '$1', r=0.02)
    m.rbox(-w / 2 + 0.02, 0, -d / 2 + 0.02, 0.05, h - 0.05, d - 0.04, '$2', r=0.02)
    m.rbox(w / 2 - 0.45, 0.04, -d / 2 + 0.03, 0.42, h - 0.1, d - 0.06, '$2', r=0.03)
    for k in range(3): m.rbox(w / 2 - 0.43, 0.07 + k * 0.2, d / 2 - 0.035, 0.38, 0.17, 0.02, '$3', r=0.015)
    m.rbox(-0.3, h, -0.1, 0.34, 0.22, 0.03, '#26233a', r=0.02); m.rbox(-0.14, h, -0.1, 0.05, 0.04, 0.06, '$2', r=0.01)
    m.rbox(-0.28, h + 0.01, -0.09, 0.3, 0.18, 0.004, '#58f0e6', r=0.004, g=0.5)

def abajur(m, fw=1, fd=1, fh=1):
    m.cyl(0, 0, 0, 0.1 * fw, 0.03, '$2', r=0.012); m.cyl(0, 0.03, 0, 0.012, 0.3 * fh, METAL); m.tcyl(0, 0.3 * fh + 0.03, 0, 0.15 * fw, 0.09 * fw, 0.17, '$1', r=0.03)
    m.sph(0, 0.3 * fh + 0.04, 0, 0.04, c=AMARELO, g=0.9)

def luminaria_chao(m, fw=1, fd=1, fh=1):
    m.cyl(0, 0, 0, 0.14, 0.03, '$2', r=0.012); m.cyl(0, 0.03, 0, 0.012, 1.4 * fh, METAL)
    m.tcyl(0, 1.38 * fh, 0, 0.2 * fw, 0.1 * fw, 0.28, '$1', r=0.04); m.sph(0, 1.44 * fh, 0, 0.05, c=AMARELO, g=1)

def tapete(m, fw=1, fd=1, fh=1, redondo=False):
    if redondo:
        m.cyl(0, 0, 0, 0.7 * fw, 0.03, '$1', r=0.012); m.tor(0, 0.03, 0, 0.5 * fw, 0.012, '$2'); m.tor(0, 0.03, 0, 0.3 * fw, 0.012, '$3')
    else:
        m.rbox(-0.9 * fw, 0, -0.6 * fd, 1.8 * fw, 0.03, 1.2 * fd, '$1', r=0.012); m.rbox(-0.8 * fw, 0.025, -0.5 * fd, 1.6 * fw, 0.012, 1.0 * fd, '$2', r=0.004); m.rbox(-0.6 * fw, 0.032, -0.3 * fd, 1.2 * fw, 0.01, 0.6 * fd, '$3', r=0.004)
def tapete_redondo(m, fw=1, fd=1, fh=1): tapete(m, fw, fd, fh, True)

def vaso_planta(m, fw=1, fd=1, fh=1):
    m.tcyl(0, 0, 0, 0.12 * fw, 0.17 * fw, 0.28, '$1', r=0.03); m.cyl(0, 0.26, 0, 0.16 * fw, 0.025, '$2', r=0.01)
    m.cyl(0, 0.26, 0, 0.14 * fw, 0.03, '#6b4a3a', r=0.01)
    import math
    for k in range(7):
        a = math.radians(k * 51); r = 0.12 + (k % 3) * 0.05; m.sph(math.sin(a) * r, 0.5 + (k % 3) * 0.12, math.cos(a) * r, 0.1 * fw, 0.16 * fh, 0.05, c=('#7bd58e' if k % 2 else '#5fbf7a'), rot=[0, k * 51, 18 if k % 2 else -18])

def quadro(m, fw=1, fd=1, fh=1):
    m.rbox(-0.4 * fw, 0.9, -0.02, 0.8 * fw, 0.6 * fh, 0.04, '$2', r=0.02); m.rbox(-0.35 * fw, 0.95, 0.0, 0.7 * fw, 0.5 * fh, 0.03, '$3', r=0.012)
    m.sph(-0.12 * fw, 1.2, 0.03, 0.12, 0.1, 0.012, c='$1'); m.sph(0.14 * fw, 1.14, 0.03, 0.14, 0.08, 0.012, c='#8fd8ff'); m.tcyl(0.0, 1.0, 0.03, 0.18, 0.0001 + 0.01, 0.12, '#9fe8c0', r=0.005)

def espelho(m, fw=1, fd=1, fh=1):
    m.rbox(-0.3 * fw, 0.1, -0.03, 0.6 * fw, 1.5 * fh, 0.05, '$2', r=0.1); m.rbox(-0.26 * fw, 0.14, 0.0, 0.52 * fw, 1.42 * fh, 0.03, '#d9f2ff', r=0.08, g=0.15)
    m.rbox(-0.2, 0.0, 0.1, 0.4 * fw, 0.06, 0.2, '$2', r=0.02)

def relogio(m, fw=1, fd=1, fh=1):
    m.cyl(0, 1.2, 0, 0.22 * fw, 0.06, '$2', r=0.025, rot=[90, 0, 0], yc=True); m.cyl(0, 1.2, 0.03, 0.18 * fw, 0.02, '#fffaf0', r=0.008, rot=[90, 0, 0], yc=True)
    m.rbox(-0.01, 1.2, 0.045, 0.02, 0.14, 0.01, '#3b3f4d', r=0.004); m.rbox(0.0, 1.19, 0.045, 0.1, 0.02, 0.01, '#3b3f4d', r=0.004); m.sph(0, 1.2, 0.05, 0.018, c=ROSA, g=0.8)

def tv(m, fw=1, fd=1, fh=1):
    w, h = 1.1 * fw, 0.65 * fh
    m.cyl(0, 0, 0, 0.2, 0.03, '$2', r=0.012); m.rbox(-0.03, 0.03, -0.03, 0.06, 0.25, 0.06, '$2', r=0.02)
    m.rbox(-w / 2, 0.28, -0.04, w, h, 0.08, '#24222e', r=0.03); m.rbox(-w / 2 + 0.03, 0.31, 0.0, w - 0.06, h - 0.06, 0.045, '#3d86c8', r=0.02, g=0.35)
    m.sph(-w / 2 + 0.1, 0.4, 0.05, 0.06, 0.04, 0.005, c='#ffffff', g=0.5)

def geladeira(m, fw=1, fd=1, fh=1):
    w, d, h = 0.7 * fw, 0.7 * fd, 1.75 * fh
    m.rbox(-w / 2, 0.04, -d / 2, w, h, d, '$1', r=0.07); m.rbox(-w / 2 + 0.01, h * 0.62, d / 2 - 0.005, w - 0.02, 0.012, 0.01, '$2', r=0.004)
    for sx in (0.28,): m.rbox(w / 2 - 0.1, h * 0.7, d / 2, 0.03, 0.3, 0.04, METAL, r=0.012); m.rbox(w / 2 - 0.1, h * 0.35, d / 2, 0.03, 0.2, 0.04, METAL, r=0.012)
    m.rbox(-w / 2 + 0.01, 0.0, -d / 2 + 0.05, w - 0.02, 0.06, d - 0.1, '$2', r=0.02)

def fogao(m, fw=1, fd=1, fh=1):
    w, d, h = 0.6 * fw, 0.6 * fd, 0.9 * fh
    m.rbox(-w / 2, 0.03, -d / 2, w, h, d, '$1', r=0.05); m.rbox(-w / 2 + 0.05, 0.1, d / 2 - 0.01, w - 0.1, 0.42, 0.02, '#2b2937', r=0.03)
    for sx in (-1, 1):
        for sz in (-1, 1): m.cyl(sx * 0.14, h + 0.02, sz * 0.14, 0.09, 0.012, '#2b2937', r=0.004); m.tor(sx * 0.14, h + 0.03, sz * 0.14, 0.05, 0.008, VERM, g=0.7)
    for k in range(4): m.cyl(-0.18 + k * 0.12, h - 0.06, d / 2 + 0.01, 0.025, 0.03, METAL, rot=[90, 0, 0], yc=True)

def pia(m, fw=1, fd=1, fh=1):
    w = 0.9 * fw
    m.rbox(-w / 2, 0.0, -0.3, w, 0.8, 0.6, '$1', r=0.04); m.rbox(-w / 2 + 0.1, 0.8, -0.22, w - 0.2, 0.02, 0.44, '#bfe3f2', r=0.04, g=0.1)
    m.cyl(0, 0.82, -0.28, 0.02, 0.22, METAL); m.cap([0, 1.04, -0.28], [0, 1.06, -0.12], 0.015, METAL)

def banheira(m, fw=1, fd=1, fh=1):
    m.rbox(-0.85 * fw, 0.1, -0.4, 1.7 * fw, 0.5 * fh, 0.8, '$1', r=0.2); m.rbox(-0.75 * fw, 0.5 * fh + 0.08, -0.3, 1.5 * fw, 0.04, 0.6, '#aee4f7', r=0.15, g=0.2)
    for sx in (-1, 1):
        for sz in (-1, 1): _pe(m, sx * 0.7 * fw, sz * 0.28, 0.1, 0.035)
    m.cyl(0.78 * fw, 0.55, 0, 0.025, 0.22, METAL); m.cap([0.78 * fw, 0.77, 0], [0.62 * fw, 0.8, 0], 0.018, METAL)

def vaso_sanitario(m, fw=1, fd=1, fh=1):
    m.rbox(-0.18, 0, -0.35, 0.36, 0.4, 0.5, '$1', r=0.1); m.rbox(-0.2, 0.4, 0.0, 0.4, 0.04, 0.4, '$3', r=0.06); m.rbox(-0.2, 0.4, -0.38, 0.4, 0.5, 0.14, '$1', r=0.06)

def chuveiro(m, fw=1, fd=1, fh=1):
    m.cyl(0, 0, 0, 0.5, 0.05, '$1', r=0.02); m.cyl(-0.4, 0.05, -0.4, 0.02, 1.9, METAL); m.cap([-0.4, 1.9, -0.4], [-0.1, 1.95, -0.1], 0.02, METAL); m.cyl(-0.1, 1.9, -0.1, 0.12, 0.04, '$2', r=0.015)
    for k in range(6):
        m.cap([-0.1 + (k % 3 - 1) * 0.04, 1.88, -0.1 + (k // 3 - 0.5) * 0.04], [-0.1 + (k % 3 - 1) * 0.05, 1.2, -0.1 + (k // 3 - 0.5) * 0.05], 0.004, '#bfe9ff', g=0.4)

def guarda_roupa(m, fw=1, fd=1, fh=1):
    w, d, h = 1.6 * fw, 0.6 * fd, 2.0 * fh
    m.rbox(-w / 2, 0.06, -d / 2, w, h, d, '$1', r=0.05)
    for k in range(3): m.rbox(-w / 2 + 0.04 + k * (w - 0.08) / 3, 0.1, d / 2 - 0.005, (w - 0.08) / 3 - 0.01, h - 0.08, 0.02, '$3' if k != 1 else '$2', r=0.02)
    for k in range(2): m.cyl(-w / 6 + k * w / 3 + w / 12 - 0.02 + 0.03, h * 0.5, d / 2 + 0.03, 0.02, 0.02, METAL, rot=[90, 0, 0])
    m.rbox(-w / 2 - 0.01, 0, -d / 2 - 0.01, w + 0.02, 0.07, d + 0.02, '$2', r=0.02)

def criado_mudo(m, fw=1, fd=1, fh=1):
    m.rbox(-0.2 * fw, 0.1, -0.2, 0.4 * fw, 0.4 * fh, 0.4, '$1', r=0.05); m.rbox(-0.17 * fw, 0.14, 0.195, 0.34 * fw, 0.16, 0.02, '$2', r=0.02); m.rbox(-0.17 * fw, 0.32, 0.195, 0.34 * fw, 0.14, 0.02, '$2', r=0.02)
    for sz in (-1, 1): _pe(m, -0.15 * sz, -0.15, 0.1, 0.025); _pe(m, 0.15 * sz, 0.15, 0.1, 0.025)

def puff(m, fw=1, fd=1, fh=1):
    m.cyl(0, 0, 0, 0.3 * fw, 0.36 * fh, '$1', r=0.12); m.tor(0, 0.34 * fh, 0, 0.2 * fw, 0.015, '$2')

def rede_cama(m, fw=1, fd=1, fh=1):
    m.cyl(-0.9, 0, 0, 0.04, 1.3, '$2'); m.cyl(0.9, 0, 0, 0.04, 1.3, '$2')
    m.cap([-0.9, 1.1, 0], [-0.4, 0.55, 0], 0.012, METAL); m.cap([0.9, 1.1, 0], [0.4, 0.55, 0], 0.012, METAL)
    m.rbox(-0.45, 0.45, -0.28, 0.9, 0.12, 0.56, '$1', r=0.06); m.rbox(-0.4, 0.55, -0.24, 0.8, 0.06, 0.48, '$3', r=0.03)

def lareira(m, fw=1, fd=1, fh=1):
    m.rbox(-0.7 * fw, 0, -0.25, 1.4 * fw, 1.3 * fh, 0.5, '$1', r=0.05); m.rbox(-0.45 * fw, 0.05, 0.1, 0.9 * fw, 0.65, 0.2, '#2b2937', r=0.08)
    m.sph(-0.1, 0.18, 0.2, 0.08, 0.1, 0.05, c=LARANJA, g=1); m.sph(0.1, 0.16, 0.2, 0.07, 0.09, 0.05, c=AMARELO, g=1); m.rbox(-0.75 * fw, 1.3 * fh, -0.28, 1.5 * fw, 0.06, 0.56, '$3', r=0.02)

def piano(m, fw=1, fd=1, fh=1):
    m.rbox(-0.65, 0.3, -0.3, 1.3, 0.62, 0.6, '$1', r=0.05); m.rbox(-0.6, 0.62, 0.15, 1.2, 0.04, 0.2, '#fffaf0', r=0.01)
    for k in range(12): m.rbox(-0.57 + k * 0.1, 0.66, 0.2, 0.05, 0.02, 0.12, '#2b2937', r=0.005)
    for sx in (-1, 1): m.rbox(sx * 0.55 - 0.04, 0, -0.04, 0.08, 0.32, 0.08, '$2', r=0.02)
    m.rbox(-0.55, 0.92, -0.25, 1.1, 0.03, 0.4, '$2', r=0.015, rot=[-25, 0, 0])

def cama_beliche(m, fw=1, fd=1, fh=1):
    for sx in (-1, 1):
        for sz in (-1, 1): m.rbox(sx * 0.55 - 0.03, 0, sz * 0.82 - 0.03, 0.06, 1.5, 0.06, '$2', r=0.02)
    for y in (0.2, 0.9):
        m.rbox(-0.55, y, -0.85, 1.1, 0.1, 1.7, '$3', r=0.05); m.rbox(-0.5, y + 0.1, -0.5, 1.0, 0.08, 1.3, '$1', r=0.05)
    m.rbox(-0.5, 0.2 + 0.18, -0.8, 0.5, 0.1, 0.25, '#fffaf6', r=0.05)

def mesa_centro(m, fw=1, fd=1, fh=1):
    m.rbox(-0.5 * fw, 0.34, -0.3 * fd, 1.0 * fw, 0.05, 0.6 * fd, '$1', r=0.02); m.rbox(-0.45 * fw, 0.08, -0.25 * fd, 0.9 * fw, 0.03, 0.5 * fd, '$3', r=0.012)
    for sx in (-1, 1):
        for sz in (-1, 1): m.rbox(sx * 0.44 * fw - 0.025, 0, sz * 0.24 * fd - 0.025, 0.05, 0.34, 0.05, '$2', r=0.015)

def cabideiro(m, fw=1, fd=1, fh=1):
    m.cyl(0, 0, 0, 0.18, 0.03, '$2', r=0.012); m.cyl(0, 0.03, 0, 0.015, 1.6 * fh, '$1')
    import math
    for k in range(4): a = math.radians(k * 90 + 20); m.cap([0, 1.55 * fh, 0], [math.sin(a) * 0.14, 1.62 * fh, math.cos(a) * 0.14], 0.012, '$1'); m.sph(math.sin(a) * 0.14, 1.64 * fh, math.cos(a) * 0.14, 0.022, c='$2')

def aquario(m, fw=1, fd=1, fh=1):
    m.rbox(-0.5 * fw, 0, -0.25, 1.0 * fw, 0.5, 0.5, '$1', r=0.04); m.rbox(-0.46 * fw, 0.5, -0.21, 0.92 * fw, 0.5 * fh, 0.42, '#b8ecff', r=0.05, g=0.2)
    m.rbox(-0.46 * fw, 0.5, -0.21, 0.92 * fw, 0.06, 0.42, '#e8d49c', r=0.02)
    m.sph(-0.15, 0.78, 0, 0.07, 0.04, 0.03, c=LARANJA); m.sph(0.15, 0.68, 0.05, 0.06, 0.035, 0.03, c=ROSA); m.cap([0.0, 0.56, -0.1], [0.02, 0.82, -0.1], 0.02, '#58d68a')

def estacao_carga(m, fw=1, fd=1, fh=1):
    """Estação de carga (Livro Mestre §4.2/§16.1): pedestal, coluna com painel e disco de contato onde o bichinho para e recarrega."""
    m.cyl(0, 0, 0, 0.34 * fw, 0.07, '$2', r=0.03)
    m.rbox(-0.12, 0.07, -0.1, 0.24, 0.85 * fh, 0.2, '$1', r=0.06)
    m.rbox(-0.09, 0.62 * fh, 0.09, 0.18, 0.2, 0.03, '#17152a', r=0.015)
    m.sph(0, 0.72 * fh, 0.115, 0.05, c='#7dffb2', g=1.0)
    m.cyl(0, 0.07, 0.3 * fd, 0.2 * fw, 0.03, '$3', r=0.012)
    m.tor(0, 0.1, 0.3 * fd, 0.17 * fw, 0.012, '#7dffb2', g=0.9)
    m.cap([0, 0.12, 0.12], [0, 0.12, 0.3 * fd], 0.018, '$2')
    m.rbox(-0.12, 0.92 * fh, -0.1, 0.24, 0.06, 0.2, '$2', r=0.03)
    m.sph(0, 1.02 * fh, 0, 0.05, c='#fff3a8', g=1.0)

def piscina(m, fw=1, fd=1, fh=1):
    """Piscina rasa (Livro Mestre §16.1): borda sólida, água translúcida, escada e pato de borracha."""
    w, d, h = 2.0 * fw, 1.4 * fd, 0.3 * fh
    m.rbox(-w / 2, 0, -d / 2, w, h, 0.16, '$1', r=0.06); m.rbox(-w / 2, 0, d / 2 - 0.16, w, h, 0.16, '$1', r=0.06)
    m.rbox(-w / 2, 0, -d / 2 + 0.16, 0.16, h, d - 0.32, '$1', r=0.06); m.rbox(w / 2 - 0.16, 0, -d / 2 + 0.16, 0.16, h, d - 0.32, '$1', r=0.06)
    m.rbox(-w / 2 + 0.16, 0.02, -d / 2 + 0.16, w - 0.32, h * 0.72, d - 0.32, '#7fdcff', r=0.04, g=0.3)
    m.rbox(-w / 2 + 0.16, h * 0.72 + 0.01, -d / 2 + 0.16, w - 0.32, 0.012, d - 0.32, '#c6f3ff', r=0.004, g=0.5)
    for sz in (-1, 1): m.cap([w / 2 - 0.08, h + 0.02, sz * 0.12], [w / 2 - 0.08, h + 0.5, sz * 0.12], 0.018, '#dfe6f2'); m.cap([w / 2 - 0.08, h + 0.5, sz * 0.12], [w / 2 + 0.1, h + 0.5, sz * 0.12], 0.018, '#dfe6f2')
    m.sph(-0.3 * fw, h * 0.72 + 0.05, 0.1, 0.1, 0.07, 0.08, c='#ffd45e'); m.sph(-0.24 * fw, h * 0.72 + 0.13, 0.1, 0.05, c='#ffd45e'); m.sph(-0.2 * fw, h * 0.72 + 0.12, 0.1, 0.02, 0.012, 0.02, c='#ff9f4a')

def impressora_3d(m, fw=1, fd=1, fh=1):
    """Impressora 3D de mesa (Livro Mestre §16.1/§32): base, mesa de impressão, pórtico, cabeça, carretel e peça sendo impressa."""
    w, d = 0.9 * fw, 0.8 * fd
    m.rbox(-w / 2, 0, -d / 2, w, 0.12, d, '$2', r=0.04); m.rbox(-w / 2 + 0.08, 0.12, -d / 2 + 0.1, w - 0.16, 0.03, d - 0.2, '$3', r=0.01)
    for sx in (-1, 1): m.rbox(sx * (w / 2 - 0.07) - 0.035, 0.12, -d / 2 + 0.05, 0.07, 0.78 * fh, 0.07, '$1', r=0.02)
    m.rbox(-w / 2 + 0.03, 0.9 * fh, -d / 2 + 0.03, w - 0.06, 0.09, 0.11, '$1', r=0.03)
    m.rbox(-0.09, 0.62 * fh, -d / 2 + 0.05, 0.18, 0.12, 0.18, '$2', r=0.03); m.cyl(0, 0.52 * fh, -d / 2 + 0.14, 0.018, 0.1, '#bfc4d6', r=0.006)
    m.rbox(-0.1, 0.15, -0.02, 0.2, 0.2, 0.2, '$1', r=0.05); m.rbox(-0.06, 0.35, 0.02, 0.12, 0.1, 0.12, '$1', r=0.04)
    m.cyl(w / 2 - 0.02, 0.5 * fh, 0, 0.14, 0.05, '#fff3a8', r=0.01); m.tor(w / 2 - 0.02, 0.525 * fh, 0, 0.14, 0.012, '$3')
    m.rbox(w / 2 - 0.06, 0.04, d / 2 - 0.02, 0.12, 0.05, 0.02, '#14121e', r=0.005); m.sph(w / 2 - 0.02, 0.065, d / 2, 0.012, c='#7dffb2', g=1.0)

FAMILIAS = {
 'Cama': (cama, 'Dormitório', 'sleep', 35), 'Beliche': (cama_beliche, 'Dormitório', 'sleep', 60), 'Rede de dormir': (rede_cama, 'Dormitório', 'sleep', 25),
 'Criado-mudo': (criado_mudo, 'Dormitório', 'storage', 14), 'Guarda-roupa': (guarda_roupa, 'Dormitório', 'storage', 55), 'Cômoda': (comoda, 'Dormitório', 'storage', 30),
 'Sofá': (sofa, 'Sala', 'rest', 45), 'Poltrona': (poltrona, 'Sala', 'rest', 28), 'Puff': (puff, 'Sala', 'rest', 12), 'Mesa de centro': (mesa_centro, 'Sala', 'decor', 18),
 'TV': (tv, 'Sala', 'play', 50), 'Lareira': (lareira, 'Sala', 'decor', 80), 'Piano': (piano, 'Sala', 'play', 120), 'Tapete': (tapete, 'Decoração', 'decor', 10), 'Tapete redondo': (tapete_redondo, 'Decoração', 'decor', 10),
 'Mesa': (mesa, 'Sala de jantar', 'decor', 25), 'Mesa redonda': (mesa_redonda, 'Sala de jantar', 'decor', 28), 'Cadeira': (cadeira, 'Sala de jantar', 'rest', 9), 'Banqueta': (banqueta, 'Sala de jantar', 'rest', 7),
 'Estante de livros': (estante, 'Biblioteca', 'books', 40), 'Estante baixa': (estante_baixa, 'Biblioteca', 'books', 26), 'Estante alta': (estante_alta, 'Biblioteca', 'books', 65), 'Armário': (armario, 'Biblioteca', 'storage', 38),
 'Escrivaninha': (escrivaninha, 'Trabalho', 'work', 45), 'Abajur': (abajur, 'Decoração', 'decor', 8), 'Luminária de chão': (luminaria_chao, 'Decoração', 'decor', 15),
 'Vaso de planta': (vaso_planta, 'Decoração', 'decor', 6), 'Quadro': (quadro, 'Decoração', 'decor', 12), 'Espelho': (espelho, 'Decoração', 'decor', 18), 'Relógio de parede': (relogio, 'Decoração', 'decor', 10),
 'Cabideiro': (cabideiro, 'Decoração', 'storage', 8), 'Aquário': (aquario, 'Recreação', 'play', 55),
 'Geladeira': (geladeira, 'Cozinha', 'storage', 90), 'Fogão': (fogao, 'Cozinha', 'clean', 70), 'Pia': (pia, 'Cozinha', 'clean', 40),
 'Banheira': (banheira, 'Higiene', 'clean', 65), 'Vaso sanitário': (vaso_sanitario, 'Higiene', 'clean', 20), 'Chuveiro': (chuveiro, 'Higiene', 'clean', 30),
 'Estação de carga': (estacao_carga, 'Energia', 'charge', 120), 'Piscina': (piscina, 'Recreação', 'play', 180), 'Impressora 3D': (impressora_3d, 'Trabalho', 'work', 850),
}

PALETAS_MOVEIS = [  # nome, $1, $2, $3
 ('rosa pastel', '#f2a7c9', '#b98acb', '#fff0f4'), ('azul lunar', '#a9c6f5', '#6f86c9', '#eef3ff'), ('menta', '#9fe0b5', '#5fb08a', '#f2fff6'),
 ('madeira clara', '#e0b98a', '#a97f55', '#fff2de'), ('madeira escura', '#9a6a4a', '#5e3d29', '#e8cfae'), ('lilás', '#b9a5ee', '#7d68c4', '#f4efff'),
 ('amarelo sol', '#f6d77a', '#d79f3a', '#fff8dc'), ('coral', '#ff9f8f', '#d66a63', '#fff0eb'), ('branco gelo', '#eef2fa', '#b4bfd6', '#ffffff'),
 ('ciano neon', '#6fe8f0', '#3a8fb4', '#e6fbff'), ('grafite', '#6d7385', '#3f4354', '#d9dde8'), ('pêssego', '#ffc9a8', '#e08c6a', '#fff4ea'),
]
TAMANHOS = [('', (1, 1, 1)), ('grande', (1.25, 1.15, 1.1)), ('compacto', (0.8, 0.85, 0.92))]

class _ModeloCanto(Modelo):
    """Os móveis desta família foram escritos com rbox(x, y, z, ...) em que x e z são o CANTO da caixa (não o centro, como no Modelo base).
    Esta subclasse converte para o centro; sem isso as caixas ficavam deslocadas de meia largura e os pés flutuavam fora do móvel."""
    def rbox(s, x, y, z, w, h, d, *a, **k):
        return Modelo.rbox(s, x + w / 2, y, z + d / 2, w, h, d, *a, **k)

def construir(nome, pal_i=0, tam_i=0):
    fn, cat, uso, preco = FAMILIAS[nome]
    m = _ModeloCanto(nome, cat); fw, fd, fh = TAMANHOS[tam_i][1]; fn(m, fw, fd, fh)
    p = PALETAS_MOVEIS[pal_i % len(PALETAS_MOVEIS)]
    m.meta = dict(familia=nome, uso=uso, preco_base=preco, pal=[p[1], p[2], p[3]], pal_nome=p[0], tam=TAMANHOS[tam_i][0])
    return m
