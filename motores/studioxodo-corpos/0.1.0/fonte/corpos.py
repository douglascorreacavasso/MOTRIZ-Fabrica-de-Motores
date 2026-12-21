# -*- coding: utf-8 -*-
"""Fábrica de CORPOS do XODÓ: 48 formatos-base × variações = centenas de corpos.
Cada construtor monta peças (ver modelo.py). Opções (v) mudam acessórios e proporções.
Os corpos seguem a evolução do jogo: sensor/ovo -> motores simples -> garra -> braços -> pernas -> humanoide -> híbridos."""
from modelo import *

# ------------------------------------------------------------------ peças comuns
def cabeca(m, x, y, z, w=0.5, h=0.38, d=0.4, j=None, antena=False, orelhas=False, visor=False, chifres=False):
    m.rbox(x, y, z, w, h, d, '$1', r=min(w, h) * 0.3, j=j, n='cabeca', centro_xz=True)
    m.tela(x, y + h * 0.5, z + d / 2 + 0.002, w * 0.8, h * 0.62, j=j)
    if antena:
        m.cyl(x, y + h - 0.01, z, 0.012, 0.13, METAL, j=j); m.sph(x, y + h + 0.15, z, 0.035, c=NEON, g=1, j=j)
    if orelhas:
        for s in (-1, 1): m.rbox(x + s * w * 0.42, y + h - 0.04, z, 0.1, 0.17, 0.07, '$2', r=0.03, j=j, centro_xz=True)
    if chifres:
        for s in (-1, 1): m.cap([x + s * w * 0.3, y + h, z], [x + s * w * 0.45, y + h + 0.16, z], 0.025, AMARELO, j=j)
    if visor:
        m.rbox(x, y + h * 0.3, z + d / 2 - 0.01, w * 0.86, h * 0.5, 0.02, '#26233a', r=0.02, j=j, centro_xz=True)

def roda(m, x, y, z, r, w=0.1, j=None, nome=None, giro=True):
    lado = 1 if x >= 0 else -1
    if j and giro: m.grupo(j, [x, y, z], 'roda')
    m.cyl(x, y, z, r, w, PRETO, r=w * 0.42, rot=[0, 0, 90], j=j, yc=True, n='roda')
    m.cyl(x + lado * (w / 2 + 0.002), y, z, r * 0.55, 0.012, '$2', r=0.004, rot=[0, 0, 90], j=j, yc=True)
    m.cyl(x + lado * (w / 2 + 0.01), y, z, r * 0.2, 0.012, NEON, r=0.004, rot=[0, 0, 90], j=j, yc=True, g=0.9)

def esteira_lado(m, x, z0, z1, y0, y1, w=0.14, j=None):
    """Esteira: corpo arredondado escuro + rodas + dentes."""
    cz = (z0 + z1) / 2; L = abs(z1 - z0); h = y1 - y0
    m.rbox(x, y0, cz, w, h, L, PRETO, r=h * 0.48, j=j, n='esteira', centro_xz=True)
    for k in range(5):
        zz = z0 + (k + 0.5) * (z1 - z0) / 5
        m.cyl(x + (1 if x > 0 else -1) * (w / 2 + 0.002), y0 + h / 2, zz, h * 0.3, 0.012, METAL2, r=0.004, rot=[0, 0, 90], j=j, yc=True)

def membro(m, a, b, c_, r=0.04, col='$2', j=None, junta=True, pe=None):
    m.cap(a, b, r, col, j=j); m.cap(b, c_, r * 0.9, col, j=j)
    if junta: m.sph(b[0], b[1], b[2], r * 1.25, c=METAL, j=j)
    if pe == 'bola': m.sph(c_[0], c_[1], c_[2], r * 1.3, c=PRETO, j=j)
    elif pe == 'pe': m.rbox(c_[0], c_[1] - r * 1.1, c_[2] + r * 0.5, r * 2.6, r * 1.3, r * 4, PRETO, r=r * 0.5, j=j, centro_xz=True)

def mao_garra(m, x, y, z, r=0.07, dirz=0, j=None, col='$1', dedos=2, aberta=0.5):
    """Garra/pinça apontando para baixo-frente. y = pulso."""
    m.sph(x, y, z, r * 0.9, c=METAL, j=j)
    m.rbox(x - r * 0.7, y - r * 1.0, z - r * 0.5, r * 1.4, r * 0.9, r * 1.0, col, r=r * 0.3, j=j)
    for k in range(dedos):
        ang = (k - (dedos - 1) / 2) * aberta
        xs = x + ang * r * 1.8
        m.cap([xs, y - r * 0.9, z], [xs + ang * r * 0.8, y - r * 2.6, z + r * 0.2], r * 0.32, PRETO, j=j)

def mao(m, x, y, z, r=0.055, j=None, col='$1'):
    m.sph(x, y, z, r, c=col, j=j)
    for k in (-1, 0, 1): m.cap([x + k * r * 0.5, y - r * 0.4, z + r * 0.2], [x + k * r * 0.55, y - r * 1.5, z + r * 0.3], r * 0.22, METAL, j=j)

def luz_peito(m, x, y, z, r=0.05, c=NEON, j=None):
    m.sph(x, y, z, r, c=c, g=1.0, j=j)

def placa_ombro(m, x, y, z, w=0.2, j=None, col='$2'):
    m.rbox(x - w / 2, y, z - w / 2, w, w * 0.45, w, col, r=0.04, j=j)

def tronco_rb(m, x, y, z, w, h, d, c='$1', j=None, luz=True, cinto=True):
    m.rbox(x - w / 2, y, z - d / 2, w, h, d, c, r=min(w, d) * 0.3, j=j, n='tronco')
    if cinto: m.rbox(x - w / 2 - 0.006, y + h * 0.1, z - d / 2 - 0.006, w + 0.012, h * 0.12, d + 0.012, '$2', r=0.03, j=j)
    if luz: luz_peito(m, x, y + h * 0.62, z + d / 2 + 0.005, 0.04, j=j)

# ------------------------------------------------------------------ 1-3: sensor, ovo, oscilante
def b_ovo(m, v):
    if not v:
        import math
        def pos(x, y): return [x, y, .32 * math.sqrt(max(0, 1 - (x/.32)**2 - ((y-.48)/.46)**2))]
        m.sph(0, .48, 0, .32, .46, .32, c='#fcfcff', n='casca branca')
        for x in (-.082, .082): m.sph(*pos(x,.56), .017, .021, .013, c='#35334a', n='olho')
        xy = [(-.062,.48),(-.035,.455),(0,.448),(.035,.455),(.062,.48)]
        for a,b in zip(xy,xy[1:]): m.cap(pos(*a), pos(*b), .009, '#35334a', n='sorriso')
        return
    m.cyl(0, 0, 0, 0.3, 0.05, '$2', r=0.02)
    m.sph(0, 0.5, 0, 0.32, 0.46, 0.32, c='$1', n='casca')
    for k, y in enumerate((0.3, 0.45, 0.6)): m.tor(0, y, 0, 0.3 - abs(y - 0.45) * 0.28, 0.012, '$2', g=0.9 if k == 1 else 0)
    m.sph(0, 0.58, 0.27, 0.12, 0.1, 0.05, c='#17152a')
    m.sph(0, 0.58, 0.31, 0.05, 0.05, 0.03, c=NEON, g=1.0, n='lente')
    if v.get('antena'): m.cyl(0, 0.9, 0, 0.012, 0.12, METAL); m.sph(0, 1.04, 0, 0.035, c=ROSA, g=1)
    if v.get('micro'):
        for s in (-1, 1): m.sph(s * 0.31, 0.5, 0.05, 0.05, c=AMARELO, g=0.8)

def b_oscilante(m, v):
    m.rbox(-0.38, 0, -0.26, 0.76, 0.08, 0.52, PRETO, r=0.04)
    m.sph(0, 0.46, 0, 0.3, 0.38, 0.3, c='$1', rot=[0, 0, 8])
    m.cyl(0, 0.08, 0, 0.12, 0.2, '$2', r=0.05)
    m.tela(0, 0.52, 0.3, 0.3, 0.2)
    m.tor(0, 0.36, 0, 0.3, 0.012, '$2', rot=[0, 0, 8], g=0.8)
    if v.get('mola'):
        for k in range(4): m.tor(0, 0.1 + k * 0.045, 0, 0.1, 0.012, METAL)
    m.cyl(-0.34, 0.04, 0.0, 0.05, 0.02, NEON, g=1.0); m.cyl(0.34, 0.04, 0.0, 0.05, 0.02, NEON, g=1.0)

# ------------------------------------------------------------------ rodas e esteiras
def b_duas_rodas(m, v):
    r = v.get('r', 0.24)
    m.grupo('rodaE', [-0.36, r, 0], 'roda'); m.grupo('rodaD', [0.36, r, 0], 'roda')
    roda(m, -0.36, r, 0, r, 0.12, 'rodaE'); roda(m, 0.36, r, 0, r, 0.12, 'rodaD')
    m.rbox(-0.26, r - 0.1, -0.2, 0.52, 0.5, 0.4, '$1', r=0.14, n='tronco')
    m.rbox(-0.275, r + 0.1, -0.205, 0.55, 0.08, 0.41, '$2', r=0.03)
    cabeca(m, 0, r + 0.42, 0, 0.5, 0.36, 0.38, antena=v.get('antena', True))
    luz_peito(m, 0, r + 0.2, 0.205)
    if v.get('bracos'):
        for s in (-1, 1): m.cap([s * 0.27, r + 0.28, 0], [s * 0.38, r + 0.05, 0.1], 0.04, '$2'); m.sph(s * 0.38, r + 0.05, 0.1, 0.05, c='$1')

def b_quatro_rodas(m, v):
    m.rbox(-0.3, 0.17, -0.42, 0.6, 0.2, 0.84, '$1', r=0.08, n='chassi')
    m.rbox(-0.32, 0.3, -0.3, 0.64, 0.05, 0.6, '$2', r=0.02)
    for sx in (-1, 1):
        for zz in (-0.28, 0.28):
            j = f'roda{sx}{zz}'; roda(m, sx * 0.38, 0.16, zz, 0.16, 0.12, j)
    m.cyl(0, 0.37, 0.15, 0.06, 0.1, METAL)
    cabeca(m, 0, 0.45, 0.15, 0.46, 0.34, 0.36, antena=v.get('antena', True))
    m.rbox(-0.2, 0.37, -0.35, 0.4, 0.05, 0.3, '#2e3a55', r=0.02)  # painel solar
    if v.get('garra'): m.cap([0, 0.28, 0.4], [0, 0.34, 0.62], 0.04, '$2'); mao_garra(m, 0, 0.34, 0.65, 0.06)

def b_seis_rodas(m, v):
    m.rbox(-0.3, 0.26, -0.55, 0.6, 0.22, 1.1, '$1', r=0.09, n='chassi')
    m.rbox(-0.2, 0.46, -0.5, 0.4, 0.05, 0.5, '#2e3a55', r=0.02)
    for sx in (-1, 1):
        m.cap([sx * 0.34, 0.2, -0.45], [sx * 0.34, 0.3, 0.0], 0.025, METAL); m.cap([sx * 0.34, 0.3, 0.0], [sx * 0.34, 0.2, 0.45], 0.025, METAL)
        for zz in (-0.45, 0.0, 0.45):
            roda(m, sx * 0.43, 0.16 if zz != 0 else 0.15, zz, 0.15, 0.13, f'roda{sx}{zz}')
    m.cyl(0, 0.48, 0.38, 0.04, 0.2, METAL); cabeca(m, 0, 0.66, 0.38, 0.42, 0.32, 0.34, antena=True)
    if v.get('braco'): m.cap([0.2, 0.4, 0.5], [0.36, 0.5, 0.78], 0.035, '$2'); mao_garra(m, 0.36, 0.5, 0.8, 0.055)

def b_esteiras(m, v):
    for sx in (-1, 1): esteira_lado(m, sx * 0.36, -0.46, 0.46, 0.0, 0.26, 0.2)
    m.rbox(-0.3, 0.1, -0.4, 0.6, 0.3, 0.8, '$1', r=0.1, n='chassi'); m.rbox(-0.31, 0.28, -0.3, 0.62, 0.06, 0.6, '$2', r=0.03)
    cabeca(m, 0, 0.4, 0.1, 0.46, 0.34, 0.36, antena=v.get('antena', True))
    if v.get('canhao'): m.cyl(0, 0.46, -0.2, 0.06, 0.3, PRETO, rot=[90, 0, 0], yc=True); m.sph(0, 0.46, -0.35, 0.06, c=ROSA, g=0.9)

def b_esteira_garra(m, v):
    for sx in (-1, 1): esteira_lado(m, sx * 0.36, -0.5, 0.4, 0.0, 0.26, 0.2)
    m.rbox(-0.3, 0.1, -0.44, 0.6, 0.28, 0.82, '$1', r=0.1)
    m.cyl(0, 0.36, -0.1, 0.12, 0.08, METAL)
    m.grupo('braco_g', [0, 0.5, -0.1], 'braco', 1)
    m.cap([0, 0.46, -0.1], [0, 0.78, 0.18], 0.05, '$2', j='braco_g'); m.sph(0, 0.46, -0.1, 0.07, c=METAL, j='braco_g'); m.sph(0, 0.78, 0.18, 0.06, c=METAL, j='braco_g')
    m.cap([0, 0.78, 0.18], [0, 0.6, 0.5], 0.04, '$1', j='braco_g'); m.grupo('garra', [0, 0.6, 0.5], 'garra')
    mao_garra(m, 0, 0.6, 0.5, 0.07, j='garra', dedos=2, aberta=0.9)
    cabeca(m, 0, 0.38, 0.28, 0.4, 0.3, 0.3)

# ------------------------------------------------------------------ braços + rodas
def b_bracos_rodas(m, v):
    roda(m, -0.3, 0.2, 0, 0.2, 0.12, 'rodaE'); roda(m, 0.3, 0.2, 0, 0.2, 0.12, 'rodaD')
    tronco_rb(m, 0, 0.18, 0, 0.5, 0.46, 0.36)
    cabeca(m, 0, 0.66, 0, 0.5, 0.36, 0.38, antena=True)
    for s in (-1, 1):
        j = f'braco_{s}'; m.grupo(j, [s * 0.32, 0.56, 0], 'braco', s)
        m.sph(s * 0.32, 0.56, 0, 0.065, c=METAL, j=j)
        m.cap([s * 0.32, 0.56, 0], [s * 0.42, 0.38, 0.08], 0.045, '$2', j=j); m.sph(s * 0.42, 0.38, 0.08, 0.055, c=METAL, j=j)
        m.cap([s * 0.42, 0.38, 0.08], [s * 0.38, 0.2, 0.22], 0.04, '$2', j=j); mao_garra(m, s * 0.38, 0.2, 0.22, 0.05, j=j) if v.get('garras') else mao(m, s * 0.38, 0.2, 0.22, 0.05, j=j)

# ------------------------------------------------------------------ pernas
def b_pernas_simples(m, v):  # bípede curto, estilo avestruz
    for s in (-1, 1):
        j = f'perna_{s}'; m.grupo(j, [s * 0.14, 0.42, 0], 'perna', s)
        membro(m, [s * 0.14, 0.42, 0], [s * 0.16, 0.22, -0.06], [s * 0.15, 0.04, 0.02], 0.045, '$2', j, pe='pe')
    m.rbox(-0.28, 0.4, -0.26, 0.56, 0.4, 0.52, '$1', r=0.16, n='tronco'); luz_peito(m, 0, 0.62, 0.26)
    cabeca(m, 0, 0.78, 0.06, 0.46, 0.34, 0.36, antena=v.get('antena', False), orelhas=v.get('orelhas', False))
    for s in (-1, 1): m.sph(s * 0.3, 0.58, 0, 0.06, c='$2')
    if v.get('cauda'): m.cap([0, 0.55, -0.26], [0, 0.7, -0.48], 0.05, '$2')

def _quadrupede(m, v, n_pares, comp, alt, estilo):
    z0 = comp / 2
    zs = [z0 - i * comp / max(n_pares - 1, 1) for i in range(n_pares)] if n_pares > 1 else [0]
    for i, zz in enumerate(zs):
        for s in (-1, 1):
            j = f'perna_{i}_{s}'; fase = 1 if (i % 2) == (0 if s < 0 else 1) else -1
            m.grupo(j, [s * 0.22, alt, zz], 'perna', fase)
            if estilo == 'aranha':
                membro(m, [s * 0.2, alt, zz], [s * 0.5, alt + 0.15, zz + (0.1 if i % 2 else -0.1)], [s * 0.62, 0.02, zz + (0.12 if i % 2 else -0.12)], 0.03, '$2', j)
            else:
                membro(m, [s * 0.2, alt, zz], [s * 0.26, alt * 0.55, zz - 0.06], [s * 0.24, 0.03, zz + 0.02], 0.04, '$2', j, pe='bola')

def b_quatro_pernas(m, v):
    m.rbox(-0.25, 0.3, -0.42, 0.5, 0.3, 0.84, '$1', r=0.13, n='tronco'); m.rbox(-0.26, 0.45, -0.3, 0.52, 0.06, 0.6, '$2', r=0.03)
    _quadrupede(m, v, 2, 0.6, 0.35, 'cao')
    cabeca(m, 0, 0.42, 0.42, 0.44, 0.34, 0.34, antena=v.get('antena', False), orelhas=v.get('orelhas', True))
    m.cap([0, 0.5, -0.4], [0, 0.62, -0.62], 0.04, '$2')
    if v.get('mochila'): m.rbox(-0.14, 0.58, -0.28, 0.28, 0.16, 0.26, METAL, r=0.05)

def b_seis_pernas(m, v):
    m.rbox(-0.22, 0.2, -0.5, 0.44, 0.24, 1.0, '$1', r=0.1, n='tronco'); m.rbox(-0.23, 0.38, -0.4, 0.46, 0.05, 0.8, '$2', r=0.02)
    _quadrupede(m, v, 3, 0.7, 0.25, 'aranha')
    cabeca(m, 0, 0.26, 0.5, 0.36, 0.28, 0.3, antena=True)

def b_oito_pernas(m, v):
    m.sph(0, 0.4, -0.18, 0.3, 0.22, 0.34, c='$1'); m.sph(0, 0.42, 0.22, 0.2, 0.18, 0.2, c='$2')
    cabeca(m, 0, 0.34, 0.34, 0.34, 0.26, 0.26)
    m.tor(0, 0.4, -0.18, 0.22, 0.012, NEON, rot=[90, 0, 0], g=0.9)
    _quadrupede(m, v, 4, 0.6, 0.38, 'aranha')

def b_tripe(m, v):
    m.sph(0, 0.62, 0, 0.3, 0.26, 0.3, c='$1'); cabeca(m, 0, 0.78, 0.04, 0.4, 0.3, 0.3, antena=True)
    for k, ang in enumerate((0, 120, 240)):
        import math
        a = math.radians(ang + 20); dx, dz = math.sin(a), math.cos(a)
        j = f'perna_{k}_{1 if k % 2 else -1}'; m.grupo(j, [dx * 0.2, 0.55, dz * 0.2], 'perna', 1 if k % 2 else -1)
        membro(m, [dx * 0.2, 0.55, dz * 0.2], [dx * 0.46, 0.34, dz * 0.46], [dx * 0.55, 0.03, dz * 0.55], 0.04, '$2', j, pe='bola')

def b_garras_caranguejo(m, v):
    m.sph(0, 0.28, 0, 0.42, 0.2, 0.3, c='$1', n='casco'); m.tela(0, 0.32, 0.29, 0.34, 0.16)
    for s in (-1, 1):
        for i, zz in enumerate((-0.15, 0.0, 0.15)):
            j = f'perna_{i}_{s}'; m.grupo(j, [s * 0.36, 0.26, zz], 'perna', s)
            membro(m, [s * 0.36, 0.26, zz], [s * 0.56, 0.32, zz], [s * 0.66, 0.02, zz], 0.025, '$2', j)
        jb = f'braco_c{s}'; m.grupo(jb, [s * 0.3, 0.32, 0.18], 'braco', s)
        m.cap([s * 0.3, 0.32, 0.18], [s * 0.42, 0.34, 0.5], 0.04, '$2', j=jb)
        m.sph(s * 0.42, 0.34, 0.52, 0.09, 0.07, 0.1, c='$1', j=jb); m.cap([s * 0.38, 0.34, 0.58], [s * 0.34, 0.34, 0.72], 0.03, PRETO, j=jb); m.cap([s * 0.48, 0.34, 0.58], [s * 0.52, 0.34, 0.72], 0.03, PRETO, j=jb)
    for s in (-1, 1): m.cap([s * 0.1, 0.46, 0.26], [s * 0.12, 0.62, 0.28], 0.012, METAL); m.sph(s * 0.12, 0.64, 0.28, 0.035, c=NEON, g=1)

def b_bracos_garras(m, v):  # tronco largo com dois braços longos de garra (guarda-costas)
    m.rbox(-0.3, 0.12, -0.2, 0.6, 0.3, 0.4, '$1', r=0.12); roda(m, -0.32, 0.12, 0, 0.12, 0.1, 'rodaE'); roda(m, 0.32, 0.12, 0, 0.12, 0.1, 'rodaD')
    cabeca(m, 0, 0.44, 0.0, 0.46, 0.34, 0.34, antena=True)
    for s in (-1, 1):
        j = f'braco_{s}'; m.grupo(j, [s * 0.32, 0.34, 0], 'braco', s)
        m.sph(s * 0.32, 0.34, 0, 0.07, c=METAL, j=j); m.cap([s * 0.32, 0.34, 0], [s * 0.5, 0.3, 0.3], 0.05, '$2', j=j); m.sph(s * 0.5, 0.3, 0.3, 0.06, c=METAL, j=j)
        m.cap([s * 0.5, 0.3, 0.3], [s * 0.44, 0.16, 0.55], 0.045, '$2', j=j); mao_garra(m, s * 0.44, 0.16, 0.56, 0.07, j=j, dedos=3, aberta=0.7)

def b_bracos_articulados(m, v):  # base fixa com dois braços industriais
    m.cyl(0, 0, 0, 0.42, 0.1, '$2', r=0.04); m.cyl(0, 0.1, 0, 0.3, 0.12, '$1', r=0.04); m.tor(0, 0.16, 0, 0.3, 0.012, NEON, g=0.9)
    m.rbox(-0.14, 0.22, -0.12, 0.28, 0.34, 0.24, '$1', r=0.08)
    cabeca(m, 0, 0.58, 0.0, 0.34, 0.28, 0.26, antena=False)
    for s in (-1, 1):
        j = f'braco_{s}'; m.grupo(j, [s * 0.2, 0.46, 0], 'braco', s)
        m.sph(s * 0.2, 0.46, 0, 0.06, c=METAL, j=j); m.cap([s * 0.2, 0.46, 0], [s * 0.5, 0.78, 0.1], 0.04, '$2', j=j); m.sph(s * 0.5, 0.78, 0.1, 0.05, c=METAL, j=j)
        m.cap([s * 0.5, 0.78, 0.1], [s * 0.62, 0.5, 0.4], 0.035, '$1', j=j); mao_garra(m, s * 0.62, 0.5, 0.4, 0.055, j=j)

def b_multi_manipulador(m, v):
    m.cyl(0, 0, 0, 0.4, 0.14, '$2'); m.sph(0, 0.22, 0, 0.32, 0.22, 0.32, c='$1')
    m.tela(0, 0.28, 0.3, 0.34, 0.18); m.tor(0, 0.14, 0, 0.36, 0.014, ROSA, g=0.9)
    import math
    n = v.get('n', 6)
    for k in range(n):
        a = math.radians(k * 360 / n + 30); dx, dz = math.sin(a), math.cos(a)
        j = f'braco_{k}_{1 if k % 2 else -1}'; m.grupo(j, [dx * 0.3, 0.3, dz * 0.3], 'braco', 1 if k % 2 else -1)
        m.cap([dx * 0.3, 0.3, dz * 0.3], [dx * 0.55, 0.55, dz * 0.55], 0.03, '$2', j=j); m.sph(dx * 0.55, 0.55, dz * 0.55, 0.04, c=METAL, j=j)
        m.cap([dx * 0.55, 0.55, dz * 0.55], [dx * 0.7, 0.28, dz * 0.7], 0.026, '$1', j=j); mao_garra(m, dx * 0.7, 0.28, dz * 0.7, 0.045, j=j) if k % 2 == 0 else m.sph(dx * 0.7, 0.26, dz * 0.7, 0.045, c=NEON, g=0.8, j=j)

# ------------------------------------------------------------------ humanoides
def b_humanoide(m, v):
    inicial = v.get('inicial', False)
    k = 0.8 if inicial else 1.0
    m.rbox(-0.25 * k, 0.5 * k, -0.15 * k, 0.5 * k, 0.5 * k, 0.3 * k, '$1', r=0.09, n='tronco')
    m.rbox(-0.26 * k, 0.55 * k, -0.16 * k, 0.52 * k, 0.07 * k, 0.32 * k, '$2', r=0.02)
    luz_peito(m, 0, 0.8 * k, 0.15 * k, 0.04)
    cabeca(m, 0, 1.0 * k, 0, 0.5 * k, 0.38 * k, 0.36 * k, antena=v.get('antena', False), orelhas=v.get('orelhas', False))
    m.cyl(0, 0.97 * k, 0, 0.07 * k, 0.07 * k, METAL)
    for s in (-1, 1):
        jb = f'braco_{s}'; m.grupo(jb, [s * 0.32 * k, 0.92 * k, 0], 'braco', s)
        m.sph(s * 0.32 * k, 0.92 * k, 0, 0.075 * k, c='$2', j=jb)
        if inicial:
            m.cap([s * 0.32 * k, 0.92 * k, 0], [s * 0.36 * k, 0.55 * k, 0.04], 0.05 * k, '$1', j=jb); m.sph(s * 0.36 * k, 0.5 * k, 0.04, 0.06 * k, c='$2', j=jb)
        else:
            m.cap([s * 0.32, 0.92, 0], [s * 0.38, 0.68, 0.04], 0.05, '$1', j=jb); m.sph(s * 0.38, 0.66, 0.04, 0.052, c=METAL, j=jb)
            m.cap([s * 0.38, 0.66, 0.04], [s * 0.36, 0.42, 0.12], 0.045, '$1', j=jb); mao(m, s * 0.36, 0.38, 0.12, 0.055, j=jb, col='$2')
        jp = f'perna_{s}'; m.grupo(jp, [s * 0.13 * k, 0.5 * k, 0], 'perna', s)
        if inicial:
            m.cap([s * 0.13 * k, 0.5 * k, 0], [s * 0.13 * k, 0.08 * k, 0], 0.065 * k, '$1', j=jp); m.rbox(s * 0.13 * k - 0.08 * k, 0, -0.07 * k, 0.16 * k, 0.07 * k, 0.26 * k, '$2', r=0.03, j=jp)
        else:
            membro(m, [s * 0.13, 0.5, 0], [s * 0.14, 0.27, 0.02], [s * 0.13, 0.07, 0], 0.06, '$1', jp, pe='pe')
            m.rbox(s * 0.13 - 0.085, 0, -0.06, 0.17, 0.07, 0.28, '$2', r=0.03, j=jp)
    if not inicial and v.get('mochila', True): m.rbox(-0.15, 0.58, -0.28, 0.3, 0.32, 0.14, '$2', r=0.05); m.tor(0, 0.78, -0.26, 0.08, 0.01, NEON, rot=[90, 0, 0], g=0.9)
    if v.get('aura'): m.tor(0, 1.18 * k, -0.14, 0.34 * k, 0.014, AMARELO, rot=[90, 0, 0], g=1)

def b_hibrido(m, v):  # centauro: quatro patas + torso humanoide
    m.rbox(-0.26, 0.34, -0.5, 0.52, 0.28, 0.9, '$1', r=0.12, n='tronco_base'); _quadrupede(m, v, 2, 0.66, 0.38, 'cao')
    m.rbox(-0.22, 0.62, 0.12, 0.44, 0.4, 0.3, '$1', r=0.1); luz_peito(m, 0, 0.86, 0.43, 0.04)
    cabeca(m, 0, 1.02, 0.28, 0.42, 0.32, 0.3, antena=True)
    for s in (-1, 1):
        jb = f'braco_{s}'; m.grupo(jb, [s * 0.28, 0.96, 0.28], 'braco', s); m.sph(s * 0.28, 0.96, 0.28, 0.065, c='$2', j=jb)
        m.cap([s * 0.28, 0.96, 0.28], [s * 0.34, 0.74, 0.36], 0.045, '$1', j=jb); mao_garra(m, s * 0.34, 0.74, 0.38, 0.05, j=jb) if v.get('garras') else mao(m, s * 0.34, 0.72, 0.38, 0.05, j=jb)

def b_mecha(m, v):  # mecha pesado
    for s in (-1, 1):
        jp = f'perna_{s}'; m.grupo(jp, [s * 0.2, 0.62, 0], 'perna', s)
        m.cap([s * 0.2, 0.62, 0], [s * 0.26, 0.34, 0.1], 0.09, '$1', j=jp); m.sph(s * 0.26, 0.34, 0.1, 0.1, c=METAL, j=jp); m.cap([s * 0.26, 0.34, 0.1], [s * 0.22, 0.1, 0.04], 0.08, '$1', j=jp)
        m.rbox(s * 0.22 - 0.14, 0, -0.1, 0.28, 0.1, 0.4, PRETO, r=0.04, j=jp)
    m.rbox(-0.38, 0.6, -0.26, 0.76, 0.5, 0.52, '$1', r=0.14, n='tronco'); m.rbox(-0.4, 0.7, -0.28, 0.8, 0.1, 0.56, '$2', r=0.03); luz_peito(m, 0, 0.92, 0.27, 0.05)
    m.cyl(0, 1.08, 0, 0.12, 0.08, PRETO)
    cabeca(m, 0, 1.14, 0.02, 0.46, 0.32, 0.34, visor=True, chifres=v.get('chifres', True))
    for s in (-1, 1):
        jb = f'braco_{s}'; m.grupo(jb, [s * 0.5, 0.98, 0], 'braco', s)
        m.sph(s * 0.5, 0.98, 0, 0.14, c='$2', j=jb); m.cap([s * 0.5, 0.98, 0], [s * 0.6, 0.62, 0.2], 0.09, '$1', j=jb)
        m.cyl(s * 0.6, 0.4, 0.3, 0.07, 0.32, PRETO, rot=[90, 0, 0], j=jb, yc=True); m.sph(s * 0.6, 0.5, 0.48, 0.05, c=ROSA, g=1.0, j=jb) if v.get('canhao', True) else mao_garra(m, s * 0.6, 0.56, 0.3, 0.1, j=jb, dedos=3)

# ------------------------------------------------------------------ formatos fora do comum
def b_bola_rolante(m, v):
    m.sph(0, 0.42, 0, 0.42, c='$1', n='esfera'); m.tor(0, 0.42, 0, 0.42, 0.012, '$2', rot=[0, 0, 0], g=0.5); m.tor(0, 0.42, 0, 0.42, 0.012, '$2', rot=[90, 0, 0], g=0.5)
    m.sph(0, 0.8, 0.02, 0.2, 0.16, 0.2, c='$2'); m.tela(0, 0.82, 0.19, 0.24, 0.14)
    m.cap([0, 0.95, 0], [0.02, 1.08, 0], 0.012, METAL); m.sph(0.02, 1.1, 0, 0.03, c=NEON, g=1)

def b_cubo_saltador(m, v):
    for s in (-1, 1):
        for zz in (-0.22, 0.22):
            for k in range(3): m.tor(s * 0.22, 0.05 + k * 0.05, zz, 0.07, 0.012, METAL)
            m.cyl(s * 0.22, 0.0, zz, 0.09, 0.03, PRETO)
    m.rbox(-0.34, 0.2, -0.34, 0.68, 0.6, 0.68, '$1', r=0.14, n='tronco'); m.tela(0, 0.56, 0.35, 0.5, 0.34)
    m.rbox(-0.35, 0.2, -0.35, 0.7, 0.07, 0.7, '$2', r=0.03)
    if v.get('antena', True): m.cap([0.2, 0.8, 0], [0.3, 1.0, 0], 0.012, METAL); m.sph(0.3, 1.02, 0, 0.035, c=ROSA, g=1)

def b_drone(m, v):
    import math
    m.sph(0, 0.5, 0, 0.26, 0.2, 0.26, c='$1'); m.tela(0, 0.52, 0.22, 0.28, 0.14)
    n = v.get('n', 4)
    for k in range(n):
        a = math.radians(k * 360 / n + 45); dx, dz = math.sin(a) * 0.5, math.cos(a) * 0.5
        m.cap([0, 0.5, 0], [dx, 0.56, dz], 0.025, '$2')
        m.cyl(dx, 0.58, dz, 0.05, 0.03, PRETO); m.tor(dx, 0.62, dz, 0.2, 0.012, NEON, g=0.9)
        m.rbox(dx - 0.19, 0.615, dz - 0.012, 0.38, 0.01, 0.024, METAL2, r=0.004, rot=[0, k * 40, 0])
    m.cap([-0.1, 0.34, 0], [-0.1, 0.2, 0.12], 0.015, METAL); m.cap([0.1, 0.34, 0], [0.1, 0.2, 0.12], 0.015, METAL)
    m.sph(0, 0.36, 0.1, 0.05, c=NEON, g=1.0)

def b_disco(m, v):  # hovercraft
    m.cyl(0, 0.16, 0, 0.55, 0.14, '$1', r=0.06); m.tor(0, 0.2, 0, 0.55, 0.014, NEON, g=1.0); m.cyl(0, 0.1, 0, 0.38, 0.06, '$2', r=0.03)
    m.sph(0, 0.36, 0, 0.3, 0.2, 0.3, c='$2'); cabeca(m, 0, 0.5, 0, 0.4, 0.3, 0.3, antena=True)
    for k in range(3):
        import math
        a = math.radians(k * 120); m.sph(math.sin(a) * 0.45, 0.07, math.cos(a) * 0.45, 0.06, 0.03, 0.06, c=NEON, g=0.8)

def b_lagarta(m, v):
    n = v.get('n', 5)
    for k in range(n):
        z = 0.36 - k * 0.2; r = 0.2 - k * 0.015
        m.sph(0, 0.24 + (0.04 if k % 2 else 0), z, r, r * 0.9, r, c='$1' if k % 2 == 0 else '$2')
        for s in (-1, 1):
            j = f'perna_{k}_{s}'; m.grupo(j, [s * 0.16, 0.14, z], 'perna', s if k % 2 == 0 else -s); m.cap([s * 0.16, 0.14, z], [s * 0.2, 0.02, z], 0.03, PRETO, j=j)
    cabeca(m, 0, 0.24, 0.5, 0.36, 0.3, 0.26, antena=True)
    for s in (-1, 1): m.cap([s * 0.1, 0.52, 0.5], [s * 0.16, 0.7, 0.56], 0.012, METAL); m.sph(s * 0.16, 0.71, 0.56, 0.03, c=ROSA, g=1)

def b_cobra(m, v):
    import math
    n = v.get('n', 9)
    for k in range(n):
        a = k * 0.6; x = math.sin(a) * 0.3; z = 0.45 - k * 0.12; r = 0.12 - k * 0.006
        m.sph(x, 0.13, z, r, r, r, c='$1' if k % 2 == 0 else '$2')
    cabeca(m, math.sin(0) * 0.3, 0.02, 0.55, 0.36, 0.3, 0.3, antena=False)
    m.rbox(-0.1, 0.32, 0.55, 0.2, 0.06, 0.2, '$2', r=0.02)

def b_polvo(m, v):
    import math
    m.sph(0, 0.62, 0, 0.36, 0.34, 0.36, c='$1'); m.tela(0, 0.62, 0.34, 0.36, 0.2)
    n = v.get('n', 8)
    for k in range(n):
        a = math.radians(k * 360 / n); dx, dz = math.sin(a), math.cos(a)
        j = f'perna_{k}_{1 if k % 2 else -1}'; m.grupo(j, [dx * 0.2, 0.4, dz * 0.2], 'perna', 1 if k % 2 else -1)
        m.cap([dx * 0.2, 0.4, dz * 0.2], [dx * 0.4, 0.2, dz * 0.4], 0.055, '$2', j=j); m.cap([dx * 0.4, 0.2, dz * 0.4], [dx * 0.56, 0.04, dz * 0.56], 0.035, '$2', j=j); m.sph(dx * 0.56, 0.04, dz * 0.56, 0.04, c=ROSA, g=0.7, j=j)

def b_tartaruga(m, v):
    m.sph(0, 0.38, 0, 0.46, 0.28, 0.5, c='$1'); m.sph(0, 0.4, 0, 0.36, 0.2, 0.4, c='$2')
    for k in range(5): m.tor(0, 0.5 + 0.0, 0, 0.1 + k * 0.08, 0.008, '#ffffff')
    cabeca(m, 0, 0.18, 0.5, 0.3, 0.26, 0.26)
    for s in (-1, 1):
        for zz in (-0.3, 0.3):
            j = f'perna_{zz}_{s}'; m.grupo(j, [s * 0.36, 0.2, zz], 'perna', s if zz > 0 else -s); m.cap([s * 0.36, 0.2, zz], [s * 0.42, 0.04, zz], 0.07, '$2', j=j)

def b_passaro(m, v):
    for s in (-1, 1):
        j = f'perna_{s}'; m.grupo(j, [s * 0.1, 0.34, 0], 'perna', s); membro(m, [s * 0.1, 0.34, 0], [s * 0.1, 0.2, -0.06], [s * 0.1, 0.03, 0.04], 0.025, ROSA, j, pe='pe')
    m.sph(0, 0.5, 0, 0.26, 0.24, 0.3, c='$1'); cabeca(m, 0, 0.62, 0.22, 0.34, 0.28, 0.26, orelhas=False)
    m.cap([0, 0.6, 0.4], [0, 0.57, 0.52], 0.03, AMARELO)
    for s in (-1, 1):
        j = f'braco_{s}'; m.grupo(j, [s * 0.24, 0.55, 0], 'braco', s)
        m.rbox(s * 0.24 + (0 if s > 0 else -0.3), 0.5, -0.12, 0.3, 0.04, 0.3, '$2', r=0.02, rot=[0, 0, s * -18], j=j)
    m.cap([0, 0.45, -0.28], [0, 0.55, -0.55], 0.06, '$2')

def b_guindaste(m, v):
    for s in (-1, 1): esteira_lado(m, s * 0.34, -0.35, 0.35, 0.0, 0.2, 0.18)
    m.rbox(-0.3, 0.1, -0.3, 0.6, 0.18, 0.6, '$1', r=0.06); m.cyl(0, 0.28, 0, 0.25, 0.1, '$2')
    m.rbox(-0.12, 0.38, -0.12, 0.24, 0.5, 0.24, '$1', r=0.06); m.cap([0, 0.88, 0], [0, 1.1, 0.5], 0.05, '$2'); m.sph(0, 0.88, 0, 0.08, c=METAL)
    m.cap([0, 1.1, 0.5], [0, 0.78, 0.55], 0.012, METAL); mao_garra(m, 0, 0.78, 0.56, 0.07, dedos=3, aberta=0.6)
    cabeca(m, 0, 0.9, -0.0, 0.3, 0.24, 0.24)

def b_escavadeira(m, v):
    for s in (-1, 1): esteira_lado(m, s * 0.34, -0.45, 0.45, 0.0, 0.24, 0.2)
    m.rbox(-0.3, 0.12, -0.4, 0.6, 0.3, 0.8, '$1', r=0.1); m.rbox(-0.28, 0.42, -0.35, 0.34, 0.34, 0.32, '$2', r=0.06)
    m.rbox(-0.22, 0.5, -0.26, 0.2, 0.2, 0.02, '#26233a', r=0.01)
    m.cap([0.1, 0.4, 0.1], [0.1, 0.9, 0.5], 0.05, '$2'); m.cap([0.1, 0.9, 0.5], [0.1, 0.36, 0.78], 0.045, '$1'); m.rbox(0.0, 0.2, 0.7, 0.2, 0.18, 0.2, METAL2, r=0.04, rot=[30, 0, 0])
    m.sph(0.1, 0.9, 0.5, 0.06, c=METAL)

def b_empilhadeira(m, v):
    roda(m, -0.3, 0.14, 0.2, 0.14, 0.1, 'rodaE'); roda(m, 0.3, 0.14, 0.2, 0.14, 0.1, 'rodaD'); roda(m, -0.3, 0.14, -0.3, 0.14, 0.1, 'rodaE2'); roda(m, 0.3, 0.14, -0.3, 0.14, 0.1, 'rodaD2')
    m.rbox(-0.26, 0.14, -0.48, 0.52, 0.3, 0.78, '$1', r=0.1); cabeca(m, 0, 0.46, -0.1, 0.4, 0.3, 0.3, antena=True)
    m.rbox(-0.3, 0.1, 0.34, 0.6, 0.7, 0.05, '$2', r=0.02)
    for s in (-1, 1): m.rbox(s * 0.18 - 0.03, 0.04, 0.38, 0.06, 0.04, 0.5, METAL, r=0.012)

def b_pogo(m, v):
    m.cyl(0, 0, 0, 0.1, 0.03, PRETO);
    for k in range(5): m.tor(0, 0.06 + k * 0.07, 0, 0.07, 0.014, METAL)
    m.cyl(0, 0.4, 0, 0.07, 0.1, '$2'); m.sph(0, 0.66, 0, 0.3, 0.26, 0.3, c='$1'); m.tela(0, 0.68, 0.29, 0.34, 0.2)
    for s in (-1, 1): m.cap([s * 0.28, 0.66, 0], [s * 0.42, 0.52, 0.08], 0.04, '$2'); m.sph(s * 0.42, 0.52, 0.08, 0.05, c=ROSA, g=0.8)
    m.cap([0, 0.9, 0], [0, 1.02, 0], 0.012, METAL); m.sph(0, 1.05, 0, 0.035, c=NEON, g=1)

def b_lancha(m, v):  # água
    m.rbox(-0.3, 0.0, -0.55, 0.6, 0.22, 1.1, '$1', r=0.1); m.rbox(-0.2, 0.0, 0.3, 0.4, 0.2, 0.3, '$1', r=0.1)
    m.rbox(-0.32, 0.18, -0.57, 0.64, 0.05, 1.14, '$2', r=0.02)
    cabeca(m, 0, 0.26, 0.15, 0.42, 0.32, 0.32, antena=True); m.cyl(0, 0.22, -0.3, 0.1, 0.12, METAL2)
    m.sph(0, 0.16, -0.6, 0.09, c=PRETO); m.tor(0, 0.16, -0.62, 0.09, 0.012, NEON, rot=[90, 0, 0], g=0.9)

def b_peixe(m, v):
    m.sph(0, 0.34, 0, 0.3, 0.26, 0.5, c='$1'); m.tela(0, 0.4, 0.46, 0.3, 0.16)
    m.rbox(-0.015, 0.36, -0.72, 0.03, 0.34, 0.3, '$2', r=0.012, rot=[0, 0, 0]); m.rbox(-0.015, 0.54, -0.1, 0.03, 0.24, 0.3, '$2', r=0.012)
    for s in (-1, 1):
        j = f'braco_{s}'; m.grupo(j, [s * 0.28, 0.32, 0.1], 'braco', s); m.rbox(s * 0.28 + (0.0 if s > 0 else -0.2), 0.3, 0.05, 0.2, 0.03, 0.18, '$2', r=0.01, rot=[0, s * 20, 0], j=j)
    m.sph(0, 0.2, 0.4, 0.04, c=NEON, g=1)

def b_libelula(m, v):
    m.cap([0, 0.46, 0.2], [0, 0.46, -0.6], 0.07, '$1'); m.sph(0, 0.46, 0.22, 0.14, c='$1'); m.tela(0, 0.48, 0.34, 0.2, 0.12)
    for s in (-1, 1):
        for k, zz in enumerate((0.05, -0.12)):
            j = f'braco_{k}_{s}'; m.grupo(j, [s * 0.06, 0.52, zz], 'braco', s)
            m.rbox(s * 0.06 + (0.0 if s > 0 else -0.62), 0.52, zz - 0.07, 0.62, 0.012, 0.14, '#cfe9ff', r=0.006, rot=[0, 0, s * -8], j=j, g=0.2)
    for s in (-1, 1): m.sph(s * 0.07, 0.52, 0.3, 0.05, c=NEON, g=1.0)
    m.cap([0, 0.46, -0.6], [0, 0.4, -0.8], 0.03, '$2')

def b_cabeca_flutuante(m, v):
    cabeca(m, 0, 0.5, 0, 0.62, 0.5, 0.5, antena=True, orelhas=True)
    for s in (-1, 1):
        j = f'braco_{s}'; m.grupo(j, [s * 0.5, 0.58, 0], 'braco', s)
        m.sph(s * 0.55, 0.58, 0.04, 0.1, c='$2', j=j); m.sph(s * 0.55, 0.3, 0.04, 0.08, c=METAL, j=j)
    m.tor(0, 0.34, 0, 0.3, 0.014, NEON, g=0.9); m.cyl(0, 0.08, 0, 0.14, 0.04, '$2'); m.cyl(0, 0.2, 0, 0.1, 0.18, '$1', r=0.04)

def b_totem(m, v):
    n = v.get('n', 4); y = 0.0
    for k in range(n):
        h = 0.26 - k * 0.02; w = 0.56 - k * 0.07
        m.rbox(-w / 2, y, -w / 2, w, h, w, '$1' if k % 2 == 0 else '$2', r=0.07)
        if k == n - 1: m.tela(0, y + h * 0.5, w / 2 + 0.003, w * 0.8, h * 0.6)
        else: m.rbox(-w * 0.3, y + h * 0.3, w / 2 - 0.004, w * 0.6, h * 0.12, 0.012, NEON, r=0.004, g=0.9)
        y += h
    m.cap([0, y, 0], [0, y + 0.14, 0], 0.012, METAL); m.sph(0, y + 0.16, 0, 0.035, c=ROSA, g=1)
    for s in (-1, 1): m.cyl(s * 0.2, 0, 0, 0.07, 0.05, PRETO)

def b_aranha_esfera(m, v):
    m.sph(0, 0.46, 0, 0.3, c='$1'); m.tela(0, 0.5, 0.29, 0.3, 0.18); m.tor(0, 0.46, 0, 0.3, 0.012, NEON, g=0.9, rot=[90, 0, 0])
    import math
    for k in range(4):
        a = math.radians(45 + k * 90); dx, dz = math.sin(a), math.cos(a)
        j = f'perna_{k}_{1 if k % 2 else -1}'; m.grupo(j, [dx * 0.2, 0.4, dz * 0.2], 'perna', 1 if k % 2 else -1)
        membro(m, [dx * 0.2, 0.4, dz * 0.2], [dx * 0.5, 0.58, dz * 0.5], [dx * 0.66, 0.02, dz * 0.66], 0.03, '$2', j, pe='bola')

def b_escorpiao(m, v):
    m.sph(0, 0.26, 0, 0.3, 0.18, 0.38, c='$1'); m.tela(0, 0.3, 0.37, 0.28, 0.14)
    for k, (y, z) in enumerate(((0.34, -0.3), (0.5, -0.4), (0.66, -0.3), (0.78, -0.12))): m.sph(0, y, z, 0.09 - k * 0.01, c='$2')
    m.sph(0, 0.74, -0.02, 0.08, c=ROSA, g=1.0)
    for s in (-1, 1):
        for i, zz in enumerate((-0.15, 0.05)):
            j = f'perna_{i}_{s}'; m.grupo(j, [s * 0.26, 0.24, zz], 'perna', s if i else -s); membro(m, [s * 0.26, 0.24, zz], [s * 0.48, 0.3, zz], [s * 0.6, 0.02, zz], 0.025, '$2', j)
        jb = f'braco_c{s}'; m.grupo(jb, [s * 0.24, 0.26, 0.28], 'braco', s)
        m.cap([s * 0.24, 0.26, 0.28], [s * 0.4, 0.28, 0.56], 0.035, '$2', j=jb); m.sph(s * 0.4, 0.28, 0.6, 0.08, 0.06, 0.1, c='$1', j=jb)

def b_blocos(m, v):  # corpo modular de blocos
    m.rbox(-0.2, 0.0, -0.2, 0.4, 0.2, 0.4, '$2', r=0.05); m.rbox(-0.22, 0.2, -0.22, 0.44, 0.3, 0.44, '$1', r=0.05); m.rbox(-0.18, 0.5, -0.18, 0.36, 0.3, 0.36, '$2', r=0.05)
    m.tela(0, 0.66, 0.185, 0.3, 0.2)
    for s in (-1, 1):
        m.rbox(s * 0.34 - 0.07, 0.34, -0.07, 0.14, 0.14, 0.14, '$2', r=0.04); m.rbox(s * 0.34 - 0.04, 0.0, -0.04, 0.08, 0.34, 0.08, '$1', r=0.03)
    for k in range(4): m.cyl(-0.12 + (k % 2) * 0.24, 0.8, -0.12 + (k // 2) * 0.24, 0.05, 0.03, '$1')

def b_guincho(m, v):
    for s in (-1, 1): roda(m, s * 0.32, 0.14, 0.0, 0.14, 0.1, f'roda{s}')
    m.rbox(-0.28, 0.12, -0.3, 0.56, 0.3, 0.6, '$1', r=0.1); cabeca(m, 0, 0.42, 0.04, 0.4, 0.3, 0.3, antena=False)
    m.tor(0, 0.5, -0.24, 0.1, 0.03, METAL2, rot=[90, 0, 0])
    m.cap([0, 0.5, -0.24], [0, 0.2, -0.52], 0.012, METAL); m.sph(0, 0.16, -0.56, 0.05, c=ROSA, g=0.8); m.cap([0, 0.2, -0.52], [0, 0.04, -0.56], 0.01, METAL)

def b_gato(m, v):
    m.rbox(-0.2, 0.28, -0.4, 0.4, 0.26, 0.76, '$1', r=0.12, n='tronco'); _quadrupede(m, v, 2, 0.56, 0.32, 'cao')
    cabeca(m, 0, 0.4, 0.4, 0.4, 0.32, 0.3, orelhas=True)
    for s in (-1, 1): m.cap([s * 0.12, 0.7, 0.4], [s * 0.18, 0.84, 0.44], 0.02, '$2')
    m.cap([0, 0.5, -0.38], [0, 0.78, -0.58], 0.04, '$2'); m.cap([0, 0.78, -0.58], [0, 0.96, -0.5], 0.035, '$2')

def b_tatu(m, v):
    for k in range(6):
        z = 0.36 - k * 0.14; m.sph(0, 0.28, z, 0.3 - abs(k - 2.5) * 0.02, 0.24, 0.12, c='$1' if k % 2 == 0 else '$2')
    cabeca(m, 0, 0.12, 0.5, 0.3, 0.26, 0.26, orelhas=True)
    for s in (-1, 1):
        for zz in (-0.3, 0.2): j = f'perna_{zz}_{s}'; m.grupo(j, [s * 0.26, 0.14, zz], 'perna', s if zz > 0 else -s); m.cap([s * 0.26, 0.14, zz], [s * 0.3, 0.02, zz], 0.05, PRETO, j=j)

def b_escudo(m, v):  # bot defensor com escudo frontal
    m.rbox(-0.3, 0.1, -0.2, 0.6, 0.5, 0.4, '$1', r=0.14); roda(m, -0.32, 0.12, 0, 0.12, 0.1, 'rodaE'); roda(m, 0.32, 0.12, 0, 0.12, 0.1, 'rodaD')
    cabeca(m, 0, 0.62, 0, 0.44, 0.32, 0.32, visor=True)
    m.rbox(-0.3, 0.12, 0.2, 0.6, 0.5, 0.06, '$2', r=0.04); luz_peito(m, 0, 0.4, 0.27, 0.05, ROSA)

def b_cavalete(m, v):  # mesa de trabalho com cabeça: "bot-bancada" cognitivo
    m.rbox(-0.5, 0.3, -0.3, 1.0, 0.08, 0.6, '$2', r=0.03)
    for sx in (-1, 1):
        for sz in (-1, 1): m.cyl(sx * 0.44, 0.0, sz * 0.24, 0.04, 0.3, METAL2, r=0.015)
    cabeca(m, 0, 0.38, -0.1, 0.4, 0.32, 0.3, antena=True)
    m.rbox(-0.3, 0.38, 0.1, 0.24, 0.04, 0.2, '#ffffff', r=0.01); m.rbox(0.1, 0.38, 0.1, 0.2, 0.2, 0.2, '$1', r=0.04)

CORPOS = {
 # (id, nome, construtor, fase de evolução, descrição, locomoção)
 'ovo':             ('Ovo sensorial', b_ovo, 0, 'Começa só com visão e sensores; não anda.', 'nenhuma'),
 'oscilante':       ('Corpo oscilante', b_oscilante, 0, 'Balança sobre uma base de mola; primeiro movimento.', 'balanço'),
 'duas_rodas':      ('Duas rodas', b_duas_rodas, 1, 'Anda para frente, trás e gira nos lados.', 'rodas'),
 'quatro_rodas':    ('Quatro rodas', b_quatro_rodas, 1, 'Mais estável; carrega sensores.', 'rodas'),
 'seis_rodas':      ('Seis rodas (rover)', b_seis_rodas, 2, 'Suspensão para terreno irregular.', 'rodas'),
 'esteiras':        ('Esteiras', b_esteiras, 2, 'Sobe degraus e atravessa lama.', 'esteira'),
 'esteira_garra':   ('Esteira com garra', b_esteira_garra, 3, 'Primeira garra: move e separa objetos simples.', 'esteira'),
 'bracos_rodas':    ('Braços e rodas', b_bracos_rodas, 3, 'Dois braços sobre rodas.', 'rodas'),
 'bracos_garras':   ('Braços de garra', b_bracos_garras, 4, 'Garras de três dedos para peças maiores.', 'rodas'),
 'bracos_articulados': ('Braços articulados', b_bracos_articulados, 4, 'Base fixa com braços industriais.', 'fixo'),
 'pernas_simples':  ('Pernas simples', b_pernas_simples, 4, 'Bípede curto, aprende equilíbrio.', 'pernas'),
 'quatro_pernas':   ('Quatro pernas', b_quatro_pernas, 5, 'Anda em degraus e rampas.', 'pernas'),
 'seis_pernas':     ('Seis pernas', b_seis_pernas, 5, 'Inseto robô, muito estável.', 'pernas'),
 'oito_pernas':     ('Oito pernas (aranha)', b_oito_pernas, 6, 'Passa por terrenos quebrados.', 'pernas'),
 'tripe':           ('Tripé', b_tripe, 5, 'Três pernas articuladas.', 'pernas'),
 'humanoide_inicial': ('Humanoide inicial', b_humanoide, 6, 'Dois braços e duas pernas simples.', 'pernas'),
 'humanoide_completo': ('Humanoide completo', lambda m, v: b_humanoide(m, dict(v, inicial=False)), 8, 'Mãos, pés, mochila, painel de rosto.', 'pernas'),
 'multi_manipulador': ('Manipulador múltiplo', b_multi_manipulador, 7, 'Vários braços ao redor do corpo.', 'fixo'),
 'hibrido':         ('Híbrido centauro', b_hibrido, 8, 'Quatro patas com torso e braços.', 'pernas'),
 'mecha':           ('Mecha pesado', b_mecha, 9, 'Gigante com braços de canhão ou garra.', 'pernas'),
 'garras_caranguejo': ('Caranguejo', b_garras_caranguejo, 4, 'Garras grandes e seis patas laterais.', 'pernas'),
 'bola_rolante':    ('Bola rolante', b_bola_rolante, 1, 'Esfera que rola, com cabeça flutuante.', 'rolar'),
 'cubo_saltador':   ('Cubo saltador', b_cubo_saltador, 2, 'Salta com molas nos quatro cantos.', 'salto'),
 'drone':           ('Drone', b_drone, 7, 'Voa com hélices; vê de cima.', 'voo'),
 'disco':           ('Disco flutuante', b_disco, 6, 'Hovercraft de almofada de ar.', 'flutuar'),
 'lagarta':         ('Lagarta', b_lagarta, 3, 'Corpo em segmentos, passa por frestas.', 'pernas'),
 'cobra':           ('Cobra', b_cobra, 4, 'Serpenteia; entra em túneis.', 'serpentear'),
 'polvo':           ('Polvo', b_polvo, 7, 'Oito tentáculos; pega várias coisas.', 'pernas'),
 'tartaruga':       ('Tartaruga', b_tartaruga, 3, 'Casco resistente, lenta.', 'pernas'),
 'passaro':         ('Pássaro', b_passaro, 6, 'Asas e pernas finas.', 'pernas'),
 'guindaste':       ('Guindaste', b_guindaste, 5, 'Braço alto e gancho; ergue peso.', 'esteira'),
 'escavadeira':     ('Escavadeira', b_escavadeira, 5, 'Esteiras e pá; move terra.', 'esteira'),
 'empilhadeira':    ('Empilhadeira', b_empilhadeira, 4, 'Garfos para caixas.', 'rodas'),
 'pogo':            ('Pogo saltador', b_pogo, 2, 'Pula numa mola só.', 'salto'),
 'lancha':          ('Lancha', b_lancha, 5, 'Para mundos com água.', 'água'),
 'peixe':           ('Peixe', b_peixe, 5, 'Nada; para lagos e canais.', 'água'),
 'libelula':        ('Libélula', b_libelula, 7, 'Quatro asas; paira.', 'voo'),
 'cabeca_flutuante': ('Cabeça flutuante', b_cabeca_flutuante, 6, 'Cabeça grande com mãos soltas.', 'flutuar'),
 'totem':           ('Totem de módulos', b_totem, 4, 'Torre de módulos empilháveis.', 'rodas'),
 'aranha_esfera':   ('Aranha-esfera', b_aranha_esfera, 6, 'Esfera central e quatro pernas.', 'pernas'),
 'escorpiao':       ('Escorpião', b_escorpiao, 7, 'Garras e cauda com luz.', 'pernas'),
 'blocos':          ('Corpo de blocos', b_blocos, 2, 'Empilha peças como brinquedo.', 'rodas'),
 'guincho':         ('Guincho', b_guincho, 3, 'Puxa objetos com cabo.', 'rodas'),
 'gato':            ('Gato robô', b_gato, 5, 'Ágil, rabo articulado.', 'pernas'),
 'tatu':            ('Tatu', b_tatu, 4, 'Placas em arco; rola.', 'pernas'),
 'escudo':          ('Defensor com escudo', b_escudo, 5, 'Escudo frontal.', 'rodas'),
 'bancada':         ('Bot-bancada', b_cavalete, 3, 'Bancada com cabeça; ajuda a estudar.', 'fixo'),
}

VARIANTES = {  # nome -> lista de dicts (opções do construtor); a primeira é a versão básica
 'ovo': [{}, {'antena': True}, {'micro': True}, {'antena': True, 'micro': True}],
 'oscilante': [{}, {'mola': True}],
 'duas_rodas': [{}, {'bracos': True}, {'r': 0.3}, {'antena': False}],
 'quatro_rodas': [{}, {'garra': True}, {'antena': False}],
 'seis_rodas': [{}, {'braco': True}],
 'esteiras': [{}, {'canhao': True}],
 'bracos_rodas': [{}, {'garras': True}],
 'pernas_simples': [{}, {'orelhas': True, 'cauda': True}, {'antena': True}],
 'quatro_pernas': [{}, {'antena': True, 'orelhas': False}, {'mochila': True}],
 'humanoide_completo': [{}, {'antena': True}, {'aura': True}, {'orelhas': True, 'mochila': False}],
 'humanoide_inicial': [{'inicial': True}, {'inicial': True, 'antena': True}],
 'multi_manipulador': [{}, {'n': 4}, {'n': 8}],
 'hibrido': [{}, {'garras': True}],
 'mecha': [{}, {'canhao': False}, {'chifres': False}],
 'drone': [{}, {'n': 6}, {'n': 3}],
 'lagarta': [{}, {'n': 7}],
 'cobra': [{}, {'n': 12}],
 'polvo': [{}, {'n': 6}, {'n': 10}],
 'totem': [{}, {'n': 5}, {'n': 3}],
}

def construir(chave, variante=0):
    nome, fn, fase, desc, loco = CORPOS[chave]
    opts = (VARIANTES.get(chave) or [{}])[variante] if variante < len(VARIANTES.get(chave) or [{}]) else {}
    m = ModeloCorpo(nome, 'corpo'); fn(m, dict(opts))
    m.meta = dict(chave=chave, fase=fase, desc=desc, loco=loco, variante=variante, opts=opts)
    return m
