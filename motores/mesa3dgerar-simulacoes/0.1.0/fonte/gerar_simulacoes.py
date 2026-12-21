# -*- coding: utf-8 -*-
"""Gera os ARQUIVOS DE SIMULAÇÃO para testar a Impressora 3D sem impressora. Claude, 02/12/2026.

Cada arquivo testa uma coisa (lista em SIMULACAO/LEIA_ME.json). Rodar de novo refaz tudo igual.
Peças em mm, Z para cima (padrão STL). Os G-codes saem do fatiador do SCAN3D (o mesmo do programa).
"""
import base64
import json
import math
import os
import struct
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SIMU = os.path.join(AQUI, "SIMULACAO")
os.makedirs(SIMU, exist_ok=True)


def stl(nome, V, F):
    V = np.asarray(V, float)
    with open(os.path.join(SIMU, nome), "wb") as f:
        f.write(b"Impressora 3D - arquivo de simulacao".ljust(80, b" "))
        f.write(struct.pack("<I", len(F)))
        for a, b, c in F:
            n = np.cross(V[b] - V[a], V[c] - V[a])
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *V[a], *V[b], *V[c], 0))


def caixa(x0, y0, z0, x1, y1, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return V, F


def juntar(*partes):
    V, F = [], []
    for v, f in partes:
        b = len(V)
        V += list(v)
        F += [(a + b, c + b, d + b) for a, c, d in f]
    return V, F


def anel(r_fora, r_dentro, z0, z1, n=256):
    """Extrusão de perfil em estrela r_fora(θ) com furo r_dentro(θ) (os dois funções de θ ou números)."""
    rf = r_fora if callable(r_fora) else (lambda t, r=r_fora: r)
    rd = r_dentro if callable(r_dentro) else (lambda t, r=r_dentro: r)
    V, F = [], []
    ts = [2 * math.pi * i / n for i in range(n)]
    for z in (z0, z1):
        for t in ts:
            V.append((rf(t) * math.cos(t), rf(t) * math.sin(t), z))
        for t in ts:
            V.append((rd(t) * math.cos(t), rd(t) * math.sin(t), z))
    o0, i0, o1, i1 = 0, n, 2 * n, 3 * n
    for k in range(n):
        j = (k + 1) % n
        F += [(o0 + k, o0 + j, o1 + k), (o0 + j, o1 + j, o1 + k)]          # lado de fora
        F += [(i0 + k, i1 + k, i0 + j), (i0 + j, i1 + k, i1 + j)]          # furo
        F += [(o1 + k, o1 + j, i1 + k), (o1 + j, i1 + j, i1 + k)]          # topo
        F += [(o0 + k, i0 + k, o0 + j), (o0 + j, i0 + k, i0 + j)]          # base
    return V, F


def disco(r, z0, z1, n=128):
    V = [(0, 0, z0), (0, 0, z1)] + [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for z in (z0, z1) for i in range(n)]
    F = []
    for k in range(n):
        j = (k + 1) % n
        a, b, c, d = 2 + k, 2 + j, 2 + n + k, 2 + n + j
        F += [(0, b, a), (1, c, d), (a, b, c), (b, d, c)]
    return V, F


def perfil_engrenagem(z, m, quebrados=(), gastos=()):
    ra, rr = m * (z + 2) / 2, m * (z - 2.5) / 2

    def r(t):
        fase = (t * z / (2 * math.pi)) % 1.0
        k = int(t * z / (2 * math.pi)) % z
        topo = 0.18 <= fase <= 0.42
        sobe = 0.05 <= fase < 0.18
        desce = 0.42 < fase <= 0.55
        h = 1.0 if topo else (fase - 0.05) / 0.13 if sobe else (0.55 - fase) / 0.13 if desce else 0.0
        if k in quebrados:
            h = 0.0
        elif k in gastos:
            h *= 0.55
        return rr + (ra - rr) * h
    return r


def tubo_arco(R, r, a0, a1, n=96, m=24):
    V, F = [], []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        cx, cy = R * math.cos(a), R * math.sin(a)
        for j in range(m):
            b = 2 * math.pi * j / m
            V.append((cx + r * math.cos(b) * math.cos(a), cy + r * math.cos(b) * math.sin(a), r + r * math.sin(b)))
    for i in range(n):
        for j in range(m):
            p, q = i * m + j, i * m + (j + 1) % m
            F += [(p, p + m, q), (q, p + m, q + m)]
    # tampas
    for i, sentido in ((0, 1), (n, -1)):
        c = len(V)
        a = a0 + (a1 - a0) * i / n
        V.append((R * math.cos(a), R * math.sin(a), r))
        for j in range(m):
            p, q = i * m + j, i * m + (j + 1) % m
            F.append((c, q, p) if sentido > 0 else (c, p, q))
    return V, F


LEIA = {}


def faz(nome, sobre, V, F):
    stl(nome, V, F)
    LEIA[nome] = sobre


def main():
    faz("01_cubo_calibracao_20mm.stl", "Cubo de 20 mm: o teste mais simples. Fatiar, ver as camadas e conferir medida com a régua.", *caixa(0, 0, 0, 20, 20, 20))
    faz("02_engrenagem_20dentes_m2.stl", "Engrenagem inteira, 20 dentes, módulo 2, furo de 6 mm. Serve de padrão para o Reparo.",
        *anel(perfil_engrenagem(20, 2), 3.0, 0, 8))
    faz("03_engrenagem_18dentes_dente_quebrado.stl", "Engrenagem com o dente 5 quebrado. Abra no Reparo e use «Copiar do padrão».",
        *anel(perfil_engrenagem(18, 2.2, quebrados=(5,)), 3.0, 0, 8))
    faz("04_engrenagem_24dentes_gasta.stl", "Engrenagem com 6 dentes gastos pela metade. Reparo: «Refazer dentes gastos».",
        *anel(perfil_engrenagem(24, 1.5, gastos=(2, 3, 4, 13, 14, 15)), 2.5, 0, 6))
    faz("05_engrenagem_furo_espanado.stl", "Furo do eixo espanado (9 mm em vez de 5). Reparo: «Furo com bucha».",
        *anel(perfil_engrenagem(16, 2), 4.5, 0, 8))
    faz("06_suporte_L.stl", "Suporte em L (parede + base). Bom para testar resistência: o canto é o ponto fraco.",
        *juntar(caixa(0, 0, 0, 60, 30, 5), caixa(0, 0, 5, 5, 30, 50)))
    faz("07_gancho.stl", "Gancho curvo. Testar a resistência com peso pendurado (presença) e movimento.", *tubo_arco(18, 4, -0.3, math.pi + 0.3))
    faz("08_vaso_parede_fina.stl", "Vaso de parede fina: teste do estilo «Vaso (espiral)» e da umidade.",
        *juntar(disco(30, 0, 2), anel(30, 28.8, 2, 80)))
    faz("09_caixa_flutuando_no_arquivo.stl", "Caixa que no ARQUIVO está 15 mm acima do chão e fora do centro. Veja «Mesa: no arquivo × na impressora».",
        *caixa(40, -70, 15, 80, -30, 45))
    faz("10_peca_abaixo_da_mesa.stl", "Peça que no arquivo afunda 12 mm abaixo do zero. O programa tem de subir para a mesa.",
        *caixa(-25, -25, -12, 25, 25, 18))
    faz("11_grande_nao_cabe.stl", "Barra de 320 mm: não cabe numa mesa de 220. Teste do aviso e do «Cortar com encaixe».",
        *caixa(0, 0, 0, 320, 20, 10))
    faz("12_ponte_e_balanco.stl", "Duas torres com ponte de 40 mm e um balanço: teste dos suportes.",
        *juntar(caixa(0, 0, 0, 10, 10, 30), caixa(50, 0, 0, 60, 10, 30), caixa(0, 0, 30, 60, 10, 35), caixa(60, 0, 30, 80, 10, 35)))
    faz("13_torre_fina.stl", "Torre fina de 4×4×60 mm: quebra fácil deitada x em pé. Teste da orientação na resistência.", *caixa(0, 0, 0, 4, 4, 60))

    # G-codes de teste pelo fatiador do SCAN3D (Y para cima: (x, z, -y))
    try:
        sys.path.insert(0, r"E:\Projetos\SCAN3D\PROGRAMA")
        from scan3d import fatiador as FT
        for nome, peca, aj in (("20_teste_cubo.gcode", caixa(0, 0, 0, 20, 20, 20), dict(preenchimento=20, padrao="grade")),
                               ("21_teste_engrenagem.gcode", anel(perfil_engrenagem(20, 2), 3.0, 0, 8), dict(preenchimento=40, padrao="giroide"))):
            V = np.asarray(peca[0], "<f4")
            V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1).astype("<f4")
            F = np.asarray(peca[1], "<u4")
            r = FT.fatiar([dict(posicoes=base64.b64encode(V.tobytes()).decode(), indices=base64.b64encode(F.tobytes()).decode())], aj)
            open(os.path.join(SIMU, nome), "w", encoding="utf-8").write(r["gcode"])
            LEIA[nome] = "G-code pronto (%s camadas, %s g) para mandar à impressora VIRTUAL em «Conectar» e ver «Imprimindo agora»." % (r["resumo"]["camadas"], r["resumo"]["gramas"])
    except Exception as e:
        print("G-code de teste não gerado:", e)
    json.dump(LEIA, open(os.path.join(SIMU, "LEIA_ME.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(LEIA), "arquivos em", SIMU)


if __name__ == "__main__":
    main()
