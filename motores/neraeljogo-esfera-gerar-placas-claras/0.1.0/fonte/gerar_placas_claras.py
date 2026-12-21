# -*- coding: utf-8 -*-
"""Versão CLARA das placas, do jeito que o doug descreveu (17/11): não redesenhar nada.
Cada tela clara é a MESMA tela escura (mesmos desenhos, mesmo formato retangular 1672 x 941), só com a paleta trocada
pela paleta da imagem clara do desafio (céu claro no lugar do espaço, painéis claros, mesmas esferas e botões).

Como troca a paleta (por pixel, em Lab):
  1. o que é FUNDO ou PAINEL tem o brilho levantado e comprimido (espaço escuro vira céu claro, nuvens mantêm o sombreado);
  2. o que é DESENHO colorido e aceso (esferas, botões, ícones) mantém cor e brilho;
  3. depois, as cores de fundo são puxadas para a paleta da imagem clara (média e desvio de a, b em Lab, Reinhard),
     e as nuvens claras recebem os tons das nuvens da imagem clara.
A imagem clara pequena (~400 px) serve só de PALETA, nunca é esticada.

Uso: python ferramentas/gerar_placas_claras.py  → img/placas/<tela>_claro.webp (+ _claro_leve)
"""
import os

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DES = r"C:\Users\Douglas\Downloads\DESAFIOS CIS\jogo esferas"
PL = os.path.join(RAIZ, "img", "placas")

# tela → (placa escura, imagem clara do desafio usada como paleta)
TELAS = {
    "resultado": ("resultado", "Copy (2) of Imagem do ChatGPT 11 de nov. de 2026, 12_04_15 - Copia.png"),
    "como_jogar": ("como_jogar", "Copy (2) of Imagem do ChatGPT 11 de nov. de 2026, 12_04_15.png"),
    "catalogo": ("catalogo", "Copy (3) of Imagem do ChatGPT 11 de nov. de 2026, 12_04_15 - Copia.png"),
    "configuracoes": ("configuracoes", "Copy (3) of Imagem do ChatGPT 11 de nov. de 2026, 12_04_15.png"),
    "desbloqueio": ("desbloqueio", "Copy (4) of Imagem do ChatGPT 11 de nov. de 2026, 12_04_15.png"),
    "bancada": ("bancada", "Copy of Imagem do ChatGPT 11 de nov. de 2026, 12_04_15.png"),
    # tela inicial: a escura é a imagem da página 1 (o doug fez a página só no escuro)
    "inicio": ("@ChatGPT Image 24 de set. de 2026, 19_33_01 - Copia.png", "Imagem do ChatGPT 11 de nov. de 2026, 12_04_15.png"),
}


def ler(caminho):
    return cv2.imdecode(np.fromfile(caminho, np.uint8), cv2.IMREAD_COLOR)


def paleta(ref):
    lab = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, a, b = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    croma = np.hypot(a, b)
    fundo = (croma < 45) & (L > 170)                 # céu e painéis claros da imagem clara
    return {"a": (a[fundo].mean(), a[fundo].std() + 1e-3), "b": (b[fundo].mean(), b[fundo].std() + 1e-3), "L": np.percentile(L[fundo], [10, 90])}


def clarear(img, pal):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, a, b = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    croma = np.hypot(a, b)
    # peso de "desenho aceso": colorido e claro (esferas, botões, ícones, letras) → fica como está
    desenho = np.clip((croma - 35) / 30, 0, 1) * np.clip((L - 110) / 60, 0, 1)
    # letras: traços FINOS e claros (top-hat pequeno); esferas brancas grandes não entram
    th = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    texto = np.clip((th - 28) / 30, 0, 1) * np.clip((L - 120) / 50, 0, 1) * np.clip((40 - croma) / 20, 0, 1)
    # títulos grossos (COMO JOGAR, DESBLOQUEADO...): claros e sem cor, menores que uma esfera
    th2 = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    titulo = np.clip((th2 - 45) / 30, 0, 1) * np.clip((L - 200) / 30, 0, 1) * np.clip((45 - croma) / 20, 0, 1)
    texto = np.maximum(texto, titulo)
    texto = cv2.GaussianBlur(texto, (0, 0), 0.6)
    fica = np.clip(np.maximum(desenho, 0) , 0, 1)
    fica = cv2.GaussianBlur(fica, (0, 0), 1.2)
    # fundo: brilho invertido para a faixa clara da paleta (espaço escuro → céu claro)
    lo, hi = pal["L"]
    # NÃO inverte (inverter vira negativo): só levanta e comprime o brilho; o sombreado das nuvens continua igual
    Linv = (lo - 45) + (hi - lo + 45) * np.power(L / 255.0, 0.7)
    # cor do fundo puxada para a paleta clara (Reinhard nos pixels de fundo)
    m_a, s_a = a[fica < 0.3].mean(), a[fica < 0.3].std() + 1e-3
    m_b, s_b = b[fica < 0.3].mean(), b[fica < 0.3].std() + 1e-3
    a2 = (a - m_a) / s_a * pal["a"][1] * 0.7 + pal["a"][0]
    b2 = (b - m_b) / s_b * pal["b"][1] * 0.7 + pal["b"][0]
    # letras brancas viram roxo-escuro (como na imagem clara), para ler no fundo claro
    Ltexto, atexto, btexto = 60.0, 28.0, -48.0
    Lf = Linv * (1 - texto) + Ltexto * texto
    af = a2 * (1 - texto) + atexto * texto
    bf = b2 * (1 - texto) + btexto * texto
    # desenho aceso: mesma cor, um pouco mais saturado para não lavar no claro
    Ld, ad, bd = L * 0.92, a * 1.1, b * 1.1
    out = np.dstack([Lf * (1 - fica) + Ld * fica, af * (1 - fica) + ad * fica + 128, bf * (1 - fica) + bd * fica + 128])
    out = np.clip(out, 0, 255).astype(np.uint8)
    return cv2.cvtColor(out, cv2.COLOR_LAB2BGR)


def gravar(nome, img):
    for suf, larg in (("", img.shape[1]), ("_leve", img.shape[1] // 2)):
        im = img if suf == "" else cv2.resize(img, (larg, int(img.shape[0] * larg / img.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.imencode(".webp", im, [cv2.IMWRITE_WEBP_QUALITY, 90 if suf == "" else 80])[1].tofile(os.path.join(PL, nome + suf + ".webp"))
    print(nome, img.shape[1], "x", img.shape[0])


def main():
    for tela, (placa, ref) in TELAS.items():
        escura = ler(os.path.join(DES, placa[1:])) if placa.startswith("@") else ler(os.path.join(PL, placa + ".webp"))
        pal = paleta(ler(os.path.join(DES, ref)))
        gravar(tela + "_claro", clarear(escura, pal))


if __name__ == "__main__":
    main()
