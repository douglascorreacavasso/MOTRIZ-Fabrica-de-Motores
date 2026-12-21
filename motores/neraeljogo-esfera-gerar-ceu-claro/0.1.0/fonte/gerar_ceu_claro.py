# -*- coding: utf-8 -*-
"""Céu CLARO de verdade atrás das telas claras (01/12/2026, feedback do doug na galeria: "faltou a imagem de fundo no tom
claro, de céu claro, e cores adaptadas"; "manter o estilo, só colocar o fundo na versão clara").

Roda DEPOIS de gerar_placas.py e gerar_placas_claras.py. Para cada tela:
  1. as partes de interface (textos, botões, cartões, painéis, esferas, órbitas) vêm das caixas que o próprio CIS achou na
     imagem (E:\\CIS_TESTE_DESAFIOS\\saidas\\20261128_04*_v8_*\\analise.json) e ficam como estão na placa clara;
  2. todo o resto (o espaço escuro, as nuvens escuras, os planetas) vira um CÉU CLARO: degradê azul-claro → lilás-rosado,
     nuvens claras do CIS (img/nuvem_clara_*.webp, as mesmas do gerar_fundos.py) embaixo e nos lados, brilhinhos;
  3. a junta entre os dois é esfumaçada.
Uso: python ferramentas/gerar_ceu_claro.py   (reescreve img/placas/<tela>_claro.webp e _claro_leve.webp)
Autoria: infraestrutura do Claude."""
import json
import os

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
PL = os.path.join(RAIZ, 'img', 'placas')
IMG = os.path.join(RAIZ, 'img')
CIS = r'E:\CIS_TESTE_DESAFIOS\saidas'
W, H = 1672, 941
# tela -> pasta do CIS (v8, 28/11) com a análise da imagem original
TELAS = {'como_jogar': '20261128_043228_v8_ChatGPT_Image_24_de_set', 'resultado': '20261128_042932_v8_ChatGPT_Image_24_de_set',
         'catalogo': '20261128_042849_v8_ChatGPT_Image_24_de_set', 'configuracoes': '20261128_043305_v8_ChatGPT_Image_24_de_set',
         'desbloqueio': '20261128_043344_v8_ChatGPT_Image_24_de_set', 'bancada': '20261128_042628_v8_ChatGPT_Image_24_de_set'}
INTERFACE = {'texto', 'botao', 'botao_icone', 'cartao', 'painel', 'esfera', 'area', 'trajetoria', 'plasma', 'efeito'}


def ler(c):
    return cv2.imdecode(np.fromfile(c, np.uint8), cv2.IMREAD_COLOR)


def gravar(nome, img):
    for suf, larg in (('', W), ('_leve', W // 2)):
        im = img if not suf else cv2.resize(img, (larg, int(H * larg / W)), interpolation=cv2.INTER_AREA)
        cv2.imencode('.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 90 if not suf else 80])[1].tofile(os.path.join(PL, nome + suf + '.webp'))


def ceu_claro(semente=11):
    rng = np.random.default_rng(semente)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    topo, meio, baixo = np.array((252, 214, 168), np.float32), np.array((250, 232, 222), np.float32), np.array((238, 214, 250), np.float32)  # BGR
    g = np.where(y < .5, topo * (1 - y * 2) + meio * (y * 2), meio * (1 - (y - .5) * 2) + baixo * ((y - .5) * 2))
    ceu = np.repeat(g, W, axis=1).astype(np.float32)
    # véus suaves de luz (nebulosa clara)
    for cx, cy, r, cor in ((300, 180, 420, (255, 236, 250)), (1380, 220, 460, (250, 240, 255)), (840, 120, 520, (255, 246, 236))):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        a = np.clip(1 - np.hypot(xx - cx, yy - cy) / r, 0, 1)[..., None] ** 2 * .45
        ceu = ceu * (1 - a) + np.array(cor, np.float32) * a
    # nuvens claras do CIS: embaixo à esquerda, embaixo à direita e no meio de baixo
    for nome, x0, larg, yb in (('nuvem_clara_1', -120, 900, H + 40), ('nuvem_clara_2', 900, 900, H + 30), ('nuvem_clara_3', 380, 950, H + 120)):
        p = os.path.join(IMG, nome + '.webp')
        if not os.path.exists(p):
            continue
        nv = ler(p)
        nv = cv2.resize(nv, (larg, int(larg * nv.shape[0] / nv.shape[1])), interpolation=cv2.INTER_CUBIC).astype(np.float32)
        mk = np.clip((nv.max(2, keepdims=True) - 25) / 110, 0, 1) * .92
        y0 = yb - nv.shape[0]
        xs, ys = max(0, x0), max(0, y0)
        xe, ye = min(W, x0 + larg), min(H, y0 + nv.shape[0])
        if xe <= xs or ye <= ys:
            continue
        sub = nv[ys - y0:ye - y0, xs - x0:xe - x0]; m = mk[ys - y0:ye - y0, xs - x0:xe - x0]
        ceu[ys:ye, xs:xe] = ceu[ys:ye, xs:xe] * (1 - m) + sub * m
    # brilhinhos
    for _ in range(140):
        x, y_ = int(rng.integers(0, W)), int(rng.integers(0, int(H * .7)))
        b = float(rng.uniform(.5, 1))
        cv2.circle(ceu, (x, y_), 1 if rng.random() < .8 else 2, (255, 255, 255), -1, cv2.LINE_AA)
        if b > .93:
            for dx, dy in ((6, 0), (0, 6)):
                cv2.line(ceu, (x - dx, y_ - dy), (x + dx, y_ + dy), (255, 250, 255), 1, cv2.LINE_AA)
    return np.clip(ceu, 0, 255)


def mascara(tela):
    a = json.load(open(os.path.join(CIS, TELAS[tela], 'analise.json'), encoding='utf-8'))['analise']
    lw, lh = a.get('largura') or 1672, a.get('altura') or 941
    mk = np.zeros((H, W), np.float32)
    for e in a['elementos']:
        if e.get('tipo') not in INTERFACE:
            continue
        x, y, w, h = e['caixa']
        x0, y0, x1, y1 = x * lw, y * lh, (x + w) * lw, (y + h) * lh
        if tela == 'bancada':          # mesma conta do gerar_placas.py: corte y 0..760, escala 941/760, corte lateral
            esc = 941 / 760.0; corte = (int(round(1448 * esc)) - W) // 2
            x0, x1, y0, y1 = x0 * esc - corte, x1 * esc - corte, y0 * esc, y1 * esc
        pad = 6
        cv2.rectangle(mk, (int(x0) - pad, int(y0) - pad), (int(x1) + pad, int(y1) + pad), 1.0, -1)
    return cv2.GaussianBlur(mk, (0, 0), 9)[..., None]


def tons_de_ceu(claro):
    """Os tons apagados (céu, nuvens, painéis de vidro) vão para o céu claro: azul-claro em cima, lilás-rosado embaixo,
    um pouco mais acesos; o que tem cor forte (esferas, botões neon, ícones, textos coloridos) fica como está."""
    lab = cv2.cvtColor(claro, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, a, b = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    croma = np.hypot(a, b)
    peso = np.clip(1 - (croma - 10) / 28, 0, 1) * np.clip((L - 70) / 60, 0, 1)      # apagado e não escuro = céu/vidro
    peso = cv2.GaussianBlur(peso, (0, 0), 2)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    alvo_a = (-4 * (1 - y) + 10 * y) * np.ones((1, W), np.float32)        # azul-claro (a<0) em cima, rosado embaixo
    alvo_b = (-22 * (1 - y) - 10 * y) * np.ones((1, W), np.float32)
    a2 = a * (1 - peso * .8) + alvo_a * peso * .8
    b2 = b * (1 - peso * .8) + alvo_b * peso * .8
    L2 = L + peso * np.clip(235 - L, 0, 40) * .55
    out = np.dstack([L2, a2 + 128, b2 + 128])
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def main():
    for tela in TELAS:
        claro = ler(os.path.join(PL, tela + '_claro.webp'))
        gravar(tela + '_claro', tons_de_ceu(claro))
        print(tela + '_claro: tons apagados viraram céu claro')


if __name__ == '__main__':
    main()
