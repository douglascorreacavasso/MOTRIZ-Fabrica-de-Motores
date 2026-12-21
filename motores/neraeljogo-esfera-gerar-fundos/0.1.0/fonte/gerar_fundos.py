# -*- coding: utf-8 -*-
"""Gera as imagens de fundo do jogo a partir das telas do desafio "jogo esferas" e das ferramentas do CIS.

  * Modo escuro: as "asas" (laterais limpas, sem botões) da tela DESBLOQUEADO e da tela inicial, recortadas do
    original e com a borda de dentro esfumaçada. O miolo da tela é desenhado pelo jogo (céu + estrelas).
  * Modo claro: nuvens feitas pelo CIS (nuvens.py, paleta "claro", o mesmo gerador que o CIS usa nos sites) e os
    planetas recortados do "Tabuleiro Celestial de Combinações" (versão clara).
  * Cada imagem sai em duas resoluções: normal e leve (metade), em WebP.

Só lê os originais e o CIS. Uso:  python ferramentas/gerar_fundos.py
Autoria: infraestrutura do Claude (16/11/2026).
"""
import os
import sys

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DES = r"C:\Users\Douglas\Downloads\DESAFIOS CIS\jogo esferas"
CIS = r"C:\Users\Douglas\Downloads\CIS - Clone Imagem Site"
OUT = os.path.join(RAIZ, "img")
sys.path.insert(0, CIS)
import nuvens  # noqa: E402  (ferramenta do CIS)


def ler(nome):
    buf = np.fromfile(os.path.join(DES, nome), np.uint8)
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def gravar(nome, img, q=82):
    os.makedirs(OUT, exist_ok=True)
    for suf, esc in (("", 1.0), ("_leve", 0.5)):
        im = img if esc == 1.0 else cv2.resize(img, None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA)
        ok, b = cv2.imencode(".webp", im, [cv2.IMWRITE_WEBP_QUALITY, q])
        caminho = os.path.join(OUT, nome + suf + ".webp")
        b.tofile(caminho)
        print(caminho, im.shape, os.path.getsize(caminho))


def asa(img, x0, x1, lado, pena=150):
    """Recorte vertical com alfa esfumaçado do lado de dentro da tela (lado = 'esq' ou 'dir')."""
    rec = img[:, x0:x1].copy()
    h, w = rec.shape[:2]
    a = np.ones((h, w), np.float32)
    rampa = np.clip(np.arange(w, dtype=np.float32) / pena, 0, 1)
    rampa = rampa * rampa * (3 - 2 * rampa)
    a *= rampa[::-1] if lado == "esq" else rampa
    return np.dstack([rec, (a * 255).astype(np.uint8)])


def disco(img, cx, cy, r, pena=0.12):
    x0, y0 = int(cx - r * 1.25), int(cy - r * 1.25)
    x1, y1 = int(cx + r * 1.25), int(cy + r * 1.25)
    rec = img[max(0, y0):y1, max(0, x0):x1].copy()
    h, w = rec.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - (cx - max(0, x0)), yy - (cy - max(0, y0))) / r
    a = np.clip((1.0 + pena - d) / (2 * pena), 0, 1)
    return np.dstack([rec, (a * 255).astype(np.uint8)])


def main():
    # --- escuro: asas da tela DESBLOQUEADO (galáxias, planetas, nuvens, rochas) e da tela inicial
    desb = ler("ChatGPT Image 24 de set. de 2026, 19_36_49.png")
    gravar("asa_escura_esq", asa(desb, 0, 330, "esq"))
    gravar("asa_escura_dir", asa(desb, desb.shape[1] - 300, desb.shape[1], "dir"))
    ini = ler("ChatGPT Image 24 de set. de 2026, 19_33_01 - Copia.png")
    gravar("asa_inicio_esq", asa(ini, 0, 300, "esq"))
    gravar("asa_inicio_dir", asa(ini, ini.shape[1] - 300, ini.shape[1], "dir"))
    # faixa de baixo da tela DESBLOQUEADO (anéis de luz sobre a água), sem os botões: só as pontas
    # --- claro: nuvens do CIS + planetas do tabuleiro claro
    for i, (forma, sem, w, h) in enumerate((("monte", 7, 900, 360), ("monte", 21, 900, 360), ("cumulo", 5, 520, 300))):
        n = nuvens.gerar({"forma": forma, "tom": "claro", "detalhe": 7, "semente": sem, "luz": -70}, w, h)
        gravar("nuvem_clara_%d" % (i + 1), n, 86)
    for i, (forma, sem, w, h) in enumerate((("monte", 11, 900, 360), ("monte", 33, 900, 360))):
        n = nuvens.gerar({"forma": forma, "tom": "misto", "detalhe": 7, "semente": sem, "luz": -60}, w, h)
        gravar("nuvem_escura_%d" % (i + 1), n, 86)
    tab = ler("Tabuleiro Celestial de Combinações.png")
    gravar("planeta_claro_1", disco(tab, 74, 214, 46), 88)
    gravar("planeta_claro_2", disco(tab, 159, 236, 19), 88)
    # galáxia do canto (tabuleiro claro): recorte retangular com borda esfumaçada
    g = tab[10:120, 860:1000].copy()
    h, w = g.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    gravar("galaxia_clara", np.dstack([g, (np.clip((1 - d) / 0.45, 0, 1) * 255).astype(np.uint8)]), 88)


if __name__ == "__main__":
    main()
