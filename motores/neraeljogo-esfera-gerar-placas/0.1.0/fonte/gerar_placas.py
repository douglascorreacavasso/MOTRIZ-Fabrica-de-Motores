# -*- coding: utf-8 -*-
"""Placas (fundos) das telas no padrão da página 1 que o doug fez no CIS (17/11/2026):
a PRÓPRIA imagem original é o fundo da tela, e por cima vai só o que muda no jogo ou é clicável.

Para cada tela: pega a imagem original (modo escuro) e apaga só o que o jogo desenha por cima
(texto que muda, esfera do resultado, bolinhas do tabuleiro, conteúdo das filas...). O resto (títulos, painéis,
botões, nuvens, planetas) fica exatamente como na imagem.

Uso:  python ferramentas/gerar_placas.py      → img/placas/<tela>.webp e <tela>_leve.webp
Autoria: infraestrutura do Claude. Só lê as imagens do desafio.
"""
import os
import sys

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DES = r"C:\Users\Douglas\Downloads\DESAFIOS CIS\jogo esferas"
OUT = os.path.join(RAIZ, "img", "placas")


def ler(nome):
    return cv2.imdecode(np.fromfile(os.path.join(DES, nome), np.uint8), cv2.IMREAD_COLOR)


def gravar(nome, img):
    os.makedirs(OUT, exist_ok=True)
    for suf, larg in (("", img.shape[1]), ("_leve", img.shape[1] // 2)):
        im = img if suf == "" else cv2.resize(img, (larg, int(img.shape[0] * larg / img.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.imencode(".webp", im, [cv2.IMWRITE_WEBP_QUALITY, 90 if suf == "" else 80])[1].tofile(os.path.join(OUT, nome + suf + ".webp"))
    print(nome, img.shape[1], "x", img.shape[0])


def _coons(img, x0, y0, x1, y1, faixa=4):
    """Preenche o retângulo com a superfície que liga as 4 bordas (sem o "X" do inpaint): degradê liso do painel."""
    f = img.astype(np.float32)
    T = cv2.GaussianBlur(f[max(0, y0 - faixa):y0, x0:x1].mean(0, keepdims=True), (0, 0), 6)[0]
    B = cv2.GaussianBlur(f[y1:y1 + faixa, x0:x1].mean(0, keepdims=True), (0, 0), 6)[0]
    L = cv2.GaussianBlur(f[y0:y1, max(0, x0 - faixa):x0].mean(1, keepdims=True), (0, 0), 6)[:, 0]
    R = cv2.GaussianBlur(f[y0:y1, x1:x1 + faixa].mean(1, keepdims=True), (0, 0), 6)[:, 0]
    h, w = y1 - y0, x1 - x0
    u = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    P = (1 - v) * T[None] + v * B[None] + (1 - u) * L[:, None] + u * R[:, None]
    P -= (1 - u) * (1 - v) * T[0] + u * (1 - v) * T[-1] + (1 - u) * v * B[0] + u * v * B[-1]
    return np.clip(P, 0, 255)


def limpar(img, rets, raio=7):
    """Apaga retângulos (x0, y0, x1, y1) ligando as bordas com um degradê liso, mais um grão leve igual ao do painel."""
    out = img.copy()
    rng = np.random.default_rng(7)
    for x0, y0, x1, y1 in rets:
        P = _coons(img, x0, y0, x1, y1)
        P += rng.normal(0, 1.6, P.shape).astype(np.float32)
        out[y0:y1, x0:x1] = np.clip(P, 0, 255).astype(np.uint8)
    return out


def limpar_texto(img, rets, limiar=40, raio=4):
    """Apaga só o que é mais claro que o fundo do painel (letras), mantendo bordas e textura."""
    out = img.copy()
    m = np.zeros(img.shape[:2], np.uint8)
    for x0, y0, x1, y1 in rets:
        rec = img[y0:y1, x0:x1]
        v = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)[..., 2].astype(np.int16)
        fundo = cv2.medianBlur(v.astype(np.uint8), 31).astype(np.int16)
        mm = ((v - fundo) > limiar).astype(np.uint8) * 255
        m[y0:y1, x0:x1] = cv2.dilate(mm, np.ones((5, 5), np.uint8))
    return cv2.inpaint(out, m, raio, cv2.INPAINT_TELEA)


def circulo_liso(img, cx, cy, r, pena=36):
    """Tira um disco (a esfera do resultado): o miolo vira o degradê das bordas, misturado com a borda bem suave."""
    x0, y0, x1, y1 = cx - r, cy - r, cx + r, cy + r
    P = _coons(img, x0, y0, x1, y1, faixa=10)
    P = cv2.GaussianBlur(P, (0, 0), 18)
    h, w = P.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.clip((r - np.hypot(xx - r, yy - r)) / pena, 0, 1)[..., None]
    reg = img[y0:y1, x0:x1].astype(np.float32)
    img = img.copy()
    img[y0:y1, x0:x1] = np.clip(reg * (1 - a) + P * a, 0, 255).astype(np.uint8)
    return img


def copiar(img, de, para):
    x0, y0, x1, y1 = de
    a, b, c, d = para
    img[b:d, a:c] = cv2.resize(img[y0:y1, x0:x1].copy(), (c - a, d - b))
    return img


def borrar(img, ret, k=61, escurecer=0.0):
    x0, y0, x1, y1 = ret
    reg = img[y0:y1, x0:x1].astype(np.float32)
    reg = cv2.GaussianBlur(reg, (0, 0), k / 3.0) * (1 - escurecer)
    img[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(np.uint8)
    return img


def disco_vazio(img, cx, cy, r, pena=40):
    """Tira as bolinhas e anéis de dentro do disco do tabuleiro: fica o céu (cor média em volta, bem desfocada)."""
    h, w = img.shape[:2]
    base = cv2.GaussianBlur(img, (0, 0), 45)
    # o céu do miolo: a cor de fora do disco, puxada para dentro
    anel = np.zeros((h, w), np.uint8)
    cv2.circle(anel, (cx, cy), r + 60, 255, -1)
    cv2.circle(anel, (cx, cy), r + 10, 0, -1)
    cor = np.array(cv2.mean(img, mask=anel)[:3], np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy) / r
    ceu = np.zeros_like(img, np.float32)
    ceu[:] = cor * 0.55
    ceu += (base.astype(np.float32) * 0.35)
    brilho = np.clip(1 - d, 0, 1)[..., None]
    ceu = ceu * (0.8 + 0.25 * brilho)
    a = np.clip((r - d * r) / pena, 0, 1)[..., None]
    out = img.astype(np.float32) * (1 - a) + ceu * a
    return np.clip(out, 0, 255).astype(np.uint8)



RAIZ_IMG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'img')


def disco_vidro(img, cx, cy, r, claro=False, semente=7):
    """01/12 (doug, galeria item 11/12): só o anel DE FORA da foto fica; por dentro, VIDRO: o céu aparece atrás
    (espaço no escuro, nuvens no claro), um pouco opaco para dar foco às esferas do jogo. O céu de dentro é o próprio
    céu de fora do disco (espelhado e girado para dentro), desfocado de leve, com estrelinhas, e um véu de vidro por cima."""
    h, w = img.shape[:2]
    f = img.astype(np.float32)
    # céu limpo de verdade para ficar atrás do vidro (sem anel nem botão):
    #  escuro = o espaço com galáxia da "asa" limpa da tela inicial (img/asa_escura_esq.webp, gerar_fundos.py);
    #  claro  = céu azul-lilás em degradê com as nuvens claras do CIS (img/nuvem_clara_1.webp) embaixo
    lado = 2 * r + 4
    ceu = np.zeros((h, w, 3), np.float32)
    if not claro:
        asa = cv2.imdecode(np.fromfile(os.path.join(RAIZ_IMG, 'asa_escura_esq.webp'), np.uint8), cv2.IMREAD_COLOR)
        pedaco = asa[0:min(asa.shape[0], int(asa.shape[1] * 1.25)), :]
        textura = cv2.resize(pedaco, (lado, lado), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    else:
        g = np.linspace(0, 1, lado, dtype=np.float32)[:, None, None]
        topo, baixo = np.array((250, 200, 150), np.float32), np.array((245, 210, 240), np.float32)     # BGR
        textura = np.repeat(topo * (1 - g) + baixo * g, lado, axis=1)
        # 07/12 (doug, item 12: "o fundo de nuvem flutuando ficou estranho"): por dentro do vidro só o céu claro em degradê
    x0, y0 = cx - lado // 2, cy - lado // 2
    ceu[:] = f
    ceu[max(0, y0):y0 + lado, max(0, x0):x0 + lado] = textura[max(0, -y0):h - y0, max(0, -x0):w - x0][:min(lado, h - max(0, y0)), :min(lado, w - max(0, x0))]
    ceu = cv2.GaussianBlur(ceu, (0, 0), 1.2)
    rng = np.random.default_rng(semente)
    if not claro:
        for _ in range(int(3.14 * r * r / 1500)):
            ang, rr = rng.uniform(0, 2 * np.pi), r * np.sqrt(rng.uniform(0, 1))
            x, y = int(cx + rr * np.cos(ang)), int(cy + rr * np.sin(ang)); b = float(rng.uniform(120, 255))
            cv2.circle(ceu, (x, y), 1 if rng.random() < .85 else 2, (b, b * .95, b), -1, cv2.LINE_AA)
    veu = np.array((235, 225, 245) if claro else (60, 22, 18), np.float32)       # BGR: véu claro lilás / véu azul-noite
    op = 0.28 if claro else 0.6
    vidro = ceu * (1 - op) + veu * op
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy)
    brilho = np.clip(1 - np.abs(d - r * 0.97) / (r * 0.05), 0, 1)[..., None] * (40 if not claro else 25)   # reflexo fino na beirada do vidro
    vidro = vidro + brilho
    a = np.clip((r - d) / 6.0, 0, 1)[..., None]
    out = f * (1 - a) + vidro * a
    return np.clip(out, 0, 255).astype(np.uint8)

def fundo_universo(img, cx, cy, rx, ry, pena=60, semente=3):
    """07/12 (doug, galeria item 7: "deixa mais suave esse efeito de borrado, umas linhas muito densas; coloca mais do
    fundo de universo ali atrás, já que está apagando o item"): em vez do degradê borrado, o lugar do item apagado vira
    ESPAÇO de verdade (céu escuro, véus de nebulosa e estrelas feitos na hora, sem nuvem), com o brilho e a cor medidos em
    volta, estrelinhas, e a emenda bem suave (elipse com degradê largo)."""
    h, w = img.shape[:2]
    bw, bh = int(rx * 2 + 2 * pena), int(ry * 2 + 2 * pena)
    x0, y0 = int(cx - bw / 2), int(cy - bh / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(w, x0 + bw), min(h, y0 + bh)
    yy, xx = np.mgrid[ya:yb, xa:xb].astype(np.float32)
    d = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    anel = (d > 1.15) & (d < 1.45)
    reg = img[ya:yb, xa:xb].astype(np.float32)
    # espaço feito na hora (sem nuvem nem montanha): o céu escuro de volta + véus de nebulosa nas cores de volta
    base = np.median(reg[anel], axis=0) if anel.any() else np.array((40, 12, 14), np.float32)
    claro_ = np.percentile(reg[anel], 80, axis=0) if anel.any() else base * 2
    rr = np.random.default_rng(semente + 1)
    neb = cv2.GaussianBlur(rr.random((yb - ya, xb - xa)).astype(np.float32), (0, 0), 38)
    neb = (neb - neb.min()) / (np.ptp(neb) + 1e-6)
    neb2 = cv2.GaussianBlur(rr.random((yb - ya, xb - xa)).astype(np.float32), (0, 0), 12)
    neb2 = (neb2 - neb2.min()) / (np.ptp(neb2) + 1e-6)
    v = np.clip(neb * 0.8 + neb2 * 0.35 - 0.45, 0, 1)[..., None] * 0.55
    sub = base[None, None, :] * (1 - v) + claro_[None, None, :] * v
    rng = np.random.default_rng(semente)
    for _ in range(int(rx * ry / 260)):
        x, y = int(rng.uniform(0, sub.shape[1])), int(rng.uniform(0, sub.shape[0])); b = float(rng.uniform(90, 250))
        cv2.circle(sub, (x, y), 1 if rng.random() < .9 else 2, (b, b * .95, b * .98), -1, cv2.LINE_AA)
    sub = cv2.GaussianBlur(sub, (0, 0), 0.6)
    a = np.clip((1.0 - d) * max(rx, ry) / pena + 0.5, 0, 1)[..., None]
    a = a * a * (3 - 2 * a)
    out = img.copy()
    out[ya:yb, xa:xb] = np.clip(reg * (1 - a) + sub * a, 0, 255).astype(np.uint8)
    return out


def tirar_contas(img, cx, cy, r0, r1):
    """07/12 (doug, galeria itens 11 e 12: "retire as bolinhas roxas em volta da mesa; elas não fazem parte"; no claro elas
    tinham ficado rosa): as bolinhas formam um colar fechado entre r0 e r1 (o apagador do CIS redesenhava o colar, porque
    ele mesmo é a "linha" que atravessa). Aqui a faixa inteira vira o que há logo dentro e logo fora dela, ligado em
    cada ângulo (em coordenadas polares), com grão fino; os botões + e − o jogo desenha por cima."""
    h, w = img.shape[:2]
    R = int(r1 + 30)
    tam = (int(2 * np.pi * R), R)                              # largura = ângulos, altura... (warpPolar: linhas = ângulo)
    pol = cv2.warpPolar(img, (R, 2048), (cx, cy), R, cv2.WARP_POLAR_LINEAR).astype(np.float32)   # linhas: ângulo, colunas: raio
    a0, a1 = int(r0) - 3, int(r1) + 3
    dentro = pol[:, a0 - 4:a0].mean(1, keepdims=True)
    fora = pol[:, a1:a1 + 4].mean(1, keepdims=True)
    dentro = cv2.GaussianBlur(dentro, (1, 0), sigmaX=0, sigmaY=6) if False else cv2.GaussianBlur(dentro, (1, 31), 0)
    fora = cv2.GaussianBlur(fora, (1, 31), 0)
    t = np.linspace(0, 1, a1 - a0, dtype=np.float32)[None, :, None]
    faixa = dentro * (1 - t) + fora * t
    faixa += np.random.default_rng(5).normal(0, 2.0, faixa.shape).astype(np.float32)
    pol2 = pol.copy()
    pol2[:, a0:a1] = faixa
    volta = cv2.warpPolar(np.clip(pol2, 0, 255).astype(np.uint8), (w, h), (cx, cy), R, cv2.WARP_POLAR_LINEAR | cv2.WARP_INVERSE_MAP)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy)
    m = np.clip(np.minimum(d - (a0 - 2), (a1 + 2) - d) / 3.0, 0, 1)[..., None]
    out = img.astype(np.float32) * (1 - m) + volta.astype(np.float32) * m
    print('  colar de bolinhas tirado entre r', a0, 'e', a1)
    return np.clip(out, 0, 255).astype(np.uint8)

def main():
    # ---------- TABULEIRO (escuro) ----------
    t = ler("Imagem do ChatGPT 11 de nov. de 2026, 12_05_55.png")
    t = disco_vidro(t, 599, 384, 349)
    t = tirar_contas(t, 599, 384, 347, 367)
    t = limpar(t, [(1086, 26, 1212, 66), (1222, 33, 1502, 56), (1506, 28, 1645, 62)])            # nível, barra, xp
    t = limpar(t, [(1112, 160, 1238, 272), (1262, 176, 1642, 256)])                                # esfera e nome dos detalhes
    t = limpar(t, [(1440, 278, 1642, 313), (1440, 322, 1642, 360), (1440, 368, 1642, 405)])       # valores
    t = limpar(t, [(1186, 446, 1642, 496), (1450, 516, 1642, 558), (1186, 610, 1642, 692)])       # composição, números, descrição
    t = limpar(t, [(30, 600, 186, 750)], raio=12)                                                   # miolo do mini mapa
    gravar("tabuleiro", t)

    # ---------- TABULEIRO (claro) ----------
    c = ler("Tabuleiro Celestial de Combinações.png")
    c = disco_vidro(c, 599, 384, 349, claro=True)
    c = tirar_contas(c, 599, 384, 347, 367)
    c = limpar(c, [(1086, 26, 1212, 66), (1222, 33, 1502, 56), (1506, 28, 1645, 62)])
    c = limpar(c, [(1112, 160, 1238, 272), (1262, 176, 1642, 256)])
    c = limpar(c, [(1440, 278, 1642, 313), (1440, 322, 1642, 360), (1440, 368, 1642, 405)])
    c = limpar(c, [(1186, 446, 1642, 496), (1450, 516, 1642, 558), (1186, 610, 1642, 692)])
    c = limpar(c, [(30, 600, 186, 750)], raio=12)
    gravar("tabuleiro_claro", c)

    # ---------- RESULTADO ----------
    r = ler("ChatGPT Image 24 de set. de 2026, 19_35_08.png")
    r = fundo_universo(r, 580, 345, 300, 240, pena=70)                                              # esfera grande + órbitas e bolinhas vermelhas: vira espaço
    r = limpar(r, [(505, 26, 600, 56), (606, 30, 992, 52), (1000, 26, 1162, 58)])                 # barra de nível
    r = limpar(r, [(480, 540, 700, 584)])                                                           # selo
    r = limpar(r, [(880, 214, 1460, 272)])                                                          # nome
    r = limpar(r, [(904, 290, 1422, 346), (904, 374, 1060, 430), (1078, 378, 1350, 404)])         # linhas de classe
    r = limpar(r, [(884, 466, 1400, 584)])                                                          # descrição
    r = limpar(r, [(262, 638, 778, 796), (820, 638, 1414, 796)], raio=10)                          # componentes / como foi formada
    gravar("resultado", r)

    # ---------- BANCADA (30/11, feedback do doug: "imagem de fundo e por cima uma segunda imagem, muito feio") ----------
    # A imagem da bancada é 4:3 e as outras telas são 16:9. Antes ela ficava no meio com uma cópia borrada atrás.
    # Agora vira UMA cena 16:9 inteira: só a parte do céu com as esferas (sem os painéis), aumentada até cobrir a tela;
    # os painéis (título, dica, fila, botão Fundir) o jogo desenha por cima, no mesmo acabamento de vidro das outras telas,
    # e as 3 esferas são as esferas animadas da página de abertura (motor do CIS), não letras apagadas.
    b = ler("ChatGPT Image 24 de set. de 2026, 19_32_26.png")
    rng = np.random.default_rng(30)

    def ceu(img, ret):
        """Apaga um painel do céu e devolve o céu: degradê das bordas + estrelinhas com a mesma densidade de fora."""
        x0, y0, x1, y1 = ret
        img = limpar(img, [ret])
        reg = img[y0:y1, x0:x1].astype(np.float32)
        n = int((x1 - x0) * (y1 - y0) / 2600)
        for _ in range(n):
            x, y = int(rng.integers(0, x1 - x0)), int(rng.integers(0, y1 - y0))
            br = float(rng.uniform(90, 230)); r = float(rng.choice([0.6, 0.8, 1.0, 1.4], p=[.45, .3, .18, .07]))
            cv2.circle(reg, (x, y), max(1, int(round(r))), (br, br * 0.95, br * 1.05 if rng.random() < .5 else br), -1, cv2.LINE_AA)
        img[y0:y1, x0:x1] = np.clip(cv2.GaussianBlur(reg, (0, 0), 0.6), 0, 255).astype(np.uint8)
        return img
    # título, mini mapa e dica ficam (são da própria imagem e estão certos); só some o texto dos rótulos que não são
    # do catálogo (Potência, Direção, Transformação): a moldura de vidro fica e o jogo escreve os nomes reais dentro
    b = limpar_texto(b, [(846, 220, 974, 286), (188, 452, 306, 512), (992, 530, 1160, 594)], limiar=30)
    cena = b[0:760, :]                                       # sem a faixa da fila (o jogo desenha a fila de vidro)
    esc = 941 / 760.0
    grande = cv2.resize(cena, (int(round(1448 * esc)), 941), interpolation=cv2.INTER_CUBIC)
    corte = (grande.shape[1] - 1672) // 2
    b16 = grande[:, corte:corte + 1672].copy()
    # a parte de baixo vira céu escuro aos poucos (a fila de vidro fica por cima dela)
    yy = np.linspace(0, 1, 941, dtype=np.float32)[:, None, None]
    escurece = np.clip((yy - 0.80) / 0.2, 0, 1) * 0.35
    b16 = np.clip(b16.astype(np.float32) * (1 - escurece), 0, 255).astype(np.uint8)
    # 06/12 (doug): o botão de expandir [ ] do mini mapa é só desenho da imagem e não faz nada: sai (vira céu)
    mk = np.zeros(b16.shape[:2], np.uint8); mk[46:120, 1618:1672] = 255           # encostado na borda: inpaint (o limpar precisa das 4 bordas)
    b16 = cv2.inpaint(b16, mk, 9, cv2.INPAINT_TELEA)
    print("bancada: escala", round(esc, 4), "corte lateral", corte)
    gravar("bancada", b16)

    # ---------- CATÁLOGO ----------
    k = ler("ChatGPT Image 24 de set. de 2026, 19_34_44.png")
    k = limpar(k, [(112, 128, 1088, 166)])                                                          # texto da busca
    k = limpar(k, [(44, 186, 1114, 238)], raio=9)                                                   # fila de filtros (o jogo desenha)
    k = borrar(k, (40, 244, 1116, 818), k=150, escurecer=0.6)                                       # grade de cartões (o jogo desenha)
    k = limpar(k, [(1146, 182, 1638, 802)])                                                         # miolo do painel de detalhes (o jogo escreve)
    k = limpar(k, [(404, 824, 914, 918)])                                                           # lugares da ordem (o jogo desenha)
    k = limpar(k, [(1290, 845, 1615, 900)])                                                         # texto do "Combinar Nós" (o jogo escreve)
    gravar("catalogo", k)

    # ---------- CONFIGURAÇÕES ----------
    g = ler("ChatGPT Image 24 de set. de 2026, 19_36_25.png")
    g = limpar(g, [(106, 314, 490, 386)], raio=9)                                                   # Escuro/Claro (o jogo desenha)
    g = limpar(g, [(106, 518, 812, 588)], raio=9)                                                   # Suave/Normal/Intensa
    g = limpar(g, [(1180, 292, 1470, 332), (1498, 292, 1572, 332), (1180, 357, 1470, 397), (1498, 357, 1572, 397)], raio=9)   # áudio
    g = limpar(g, [(1158, 516, 1508, 556), (1498, 575, 1572, 615)], raio=9)                         # tamanho do texto e efeitos suaves
    g = limpar(g, [(1130, 728, 1372, 758), (1376, 718, 1570, 768)], raio=9)                         # pasta de exportação (vira exportar/importar)
    gravar("configuracoes", g)

    # ---------- telas estáticas: a imagem inteira, só botões clicáveis por cima ----------
    gravar("como_jogar", ler("ChatGPT Image 24 de set. de 2026, 19_35_42.png"))
    # DESBLOQUEADO (01/12, doug: "faltou a animação/movimento nos itens em volta e das esferas"): as pérolas brancas e as
    # bolinhas pretas em volta saem da imagem (o jogo desenha elas andando nas órbitas); o resto fica igual à imagem
    d = ler("ChatGPT Image 24 de set. de 2026, 19_36_49.png")
    PEROLAS = [(545, 203, 22), (727, 228, 18), (366, 322, 26), (795, 380, 24), (406, 448, 26),
               (935, 238, 22), (1290, 320, 24), (885, 400, 26), (1260, 432, 26)]
    mk = np.zeros(d.shape[:2], np.uint8)
    for x, y, rr in PEROLAS:
        cv2.circle(mk, (x, y), rr + 7, 255, -1)
    d = cv2.inpaint(d, mk, 9, cv2.INPAINT_TELEA)
    gravar("desbloqueio", d)


if __name__ == "__main__":
    main()
