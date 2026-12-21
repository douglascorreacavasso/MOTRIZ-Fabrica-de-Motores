# -*- coding: utf-8 -*-
"""Gerador em grafo do IMAGINE (Claude, 16/11/2026; infraestrutura).

Cria a cena SÓ pelos grafos de regiões do banco (VISÃO_VETOR V2 do cérebro) e por regras de cena escritas por mim
(céu, chão, horizonte, perspectiva, sombra de contato, harmonia de luz). Nenhum modelo de fora roda aqui.

Regras da bancada de 16/11 aplicadas: o objeto é desenhado com a base de tons dele e recortado pela silhueta (sem furo),
borda suave, cor puxada para a do ambiente, sombra de contato, escala pela linha do horizonte, e a imagem final é conferida
contra o alvo de onde o fundo veio (se ficar perto demais, é cópia: varia mais).
Cada imagem leva um SELO com quanto dela veio de cada fonte (alvo externo / imagem do doug / regras do Claude / referência).
"""
import math

import numpy as np

import banco as B

import cv2

NO_CEU = {'aviao', 'balao', 'passaro', 'aguia', 'corvo', 'lua', 'sol', 'estrela', 'planeta', 'foguete', 'borboleta', 'anjo', 'dragao'}
NA_AGUA = {'barco', 'navio', 'baleia', 'golfinho'}
# o que as regras de céu e chão sabem desenhar sem modelo (claude_infraestrutura): não conta como "não sei"
POR_REGRAS = {'ceu', 'noite', 'por do sol', 'nascer do sol', 'espaco', 'mar', 'oceano', 'praia', 'deserto', 'neve', 'campo',
              'tempestade', 'lago', 'chuva', 'aurora'}
OBJ_REGRAS = {'lua', 'sol', 'estrela'}
CHAO_COR = {'praia': (214, 196, 150), 'deserto': (222, 190, 130), 'neve': (236, 240, 246), 'mar': (40, 90, 140),
            'oceano': (35, 80, 130), 'tempestade': (40, 55, 70), 'lago': (70, 110, 140), 'campo': (90, 140, 60),
            'floresta': (50, 90, 45), 'jardim': (80, 140, 70), 'cidade': (90, 90, 95), 'rua': (80, 80, 85)}


def _f(x):
    return x.astype(np.float32) / 255.0


# ------------------------------------------------------------------ céu e chão por regras (claude_infraestrutura)
def ceu(W, H, luz, rnd, horizonte=0.62, chao='', variaveis=None):
    v = variaveis or {}
    tons = {
        'noite': ((8, 12, 38), (40, 30, 80)), 'por do sol': ((45, 40, 110), (250, 140, 70)),
        'tempestade': ((35, 40, 52), (95, 100, 112)), 'quente': ((90, 140, 210), (250, 205, 150)),
        'fria': ((70, 110, 170), (200, 225, 240)), 'dramatica': ((25, 30, 55), (150, 110, 90)),
    }
    alto, baixo = (60, 120, 210), (190, 220, 245)
    for l in luz:
        if l in tons:
            alto, baixo = tons[l]
            break
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    hz = horizonte
    t = np.clip(y / max(0.05, hz), 0, 1) ** v.get('curva_ceu', 1.3)
    img = np.asarray(alto, np.float32) * (1 - t) + np.asarray(baixo, np.float32) * t
    img = np.repeat(img, W, 1)
    # nuvens: ruído suave em várias escalas
    nuv = np.zeros((H, W), np.float32)
    for esc, peso in ((96, 0.6), (40, 0.3), (14, 0.1)):
        r = rnd.random((max(2, H // esc), max(2, W // esc))).astype(np.float32)
        nuv += peso * cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)
    qnuv = v.get('nuvens', 0.5 if 'tempestade' not in luz else 0.9)
    m = np.clip((nuv - (0.62 - 0.25 * qnuv)) * 3.0, 0, 1) * (y[..., 0] < hz)
    cor_nuv = np.array((70, 75, 88) if 'tempestade' in luz or 'noite' in luz else (245, 240, 238), np.float32)
    img = img * (1 - 0.75 * m[..., None]) + cor_nuv * 0.75 * m[..., None]
    if 'noite' in luz:
        n = int(W * H / 2500)
        for _ in range(n):
            x0, y0 = rnd.integers(0, W), rnd.integers(0, int(H * hz))
            b = float(rnd.uniform(140, 255))
            cv2.circle(img, (int(x0), int(y0)), int(rnd.integers(1, 3)), (b, b, b * 0.95), -1, cv2.LINE_AA)
    if 'por do sol' in luz or 'noite' in luz:
        cx, cy = int(W * rnd.uniform(0.25, 0.75)), int(H * hz * (0.95 if 'por do sol' in luz else 0.35))
        r = int(min(W, H) * (0.07 if 'por do sol' in luz else 0.05))
        brilho = np.zeros((H, W), np.float32)
        cv2.circle(brilho, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
        halo = cv2.GaussianBlur(brilho, (0, 0), r * 1.5) * 1.6
        cor = np.array((255, 220, 150) if 'por do sol' in luz else (235, 238, 245), np.float32)
        a = np.clip(brilho + halo * 0.6, 0, 1)[..., None]
        img = img * (1 - a) + cor * a
    # chão
    if hz < 0.98:
        base = np.asarray(CHAO_COR.get(chao, (95, 115, 80)), np.float32)
        if 'noite' in luz or 'tempestade' in luz:
            base = base * 0.45
        yy = np.clip((y[..., 0] - hz) / max(0.02, 1 - hz), 0, 1)
        chao_img = base[None, None] * (0.75 + 0.35 * yy[..., None])
        tex = cv2.resize(rnd.random((max(2, H // 6), max(2, W // 6))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        chao_img = chao_img * (0.9 + 0.2 * tex[..., None])
        if chao in ('mar', 'oceano', 'lago', 'tempestade'):          # água reflete o céu
            refl = img[::-1][:H]
            chao_img = chao_img * 0.6 + refl * 0.4
        m = cv2.GaussianBlur((y[..., 0] >= hz).astype(np.float32) * np.ones((H, W), np.float32), (0, 0), 2.0)[..., None]
        img = img * (1 - m) + chao_img * m
    return np.clip(img, 0, 255).astype(np.uint8)


def astro(img, nome, W, H, hz, rnd, lugar=None):
    """lua, sol ou estrela por regra (claude_infraestrutura), com halo."""
    cx = int(W * {'esquerda': 0.22, 'direita': 0.78}.get(lugar, rnd.uniform(0.2, 0.8)))
    cy = int(H * hz * rnd.uniform(0.2, 0.5))
    r = int(min(W, H) * {'lua': 0.06, 'sol': 0.075, 'estrela': 0.012}[nome])
    m = np.zeros((H, W), np.float32)
    cv2.circle(m, (cx, cy), max(2, r), 1.0, -1, cv2.LINE_AA)
    cor = np.array({'lua': (236, 236, 228), 'sol': (255, 226, 150), 'estrela': (255, 255, 240)}[nome], np.float32)
    if nome == 'lua':          # crateras suaves
        tex = cv2.GaussianBlur(rnd.random((H, W)).astype(np.float32), (0, 0), max(1, r / 6))
        cor_img = cor[None, None] * (0.86 + 0.25 * (tex[..., None] - tex.mean()))
    else:
        cor_img = cor[None, None]
    halo = cv2.GaussianBlur(m, (0, 0), max(2, r * 1.2)) * (1.4 if nome == 'sol' else 0.9)
    a = np.clip(m, 0, 1)[..., None]
    img[:] = img * (1 - a) + cor_img * a
    h = np.clip(halo - m, 0, 1)[..., None] * 0.6
    img[:] = img * (1 - h) + cor * h


def horizonte_de(img):
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gy = np.abs(cv2.Sobel(cv2.GaussianBlur(g, (0, 0), 3), cv2.CV_32F, 0, 1, ksize=5)).mean(1)
    H = len(gy)
    a, b = int(0.35 * H), int(0.82 * H)
    if b <= a + 2:
        return 0.62
    y = a + int(np.argmax(gy[a:b]))
    return y / H if gy[y] > 1.5 * np.median(gy) else 0.62


def cobrir(img, W, H, rnd, espelhar=False, desloc=0.5):
    """recorta/escala para cobrir W×H sem distorcer."""
    h, w = img.shape[:2]
    e = max(W / w, H / h)
    nw, nh = int(math.ceil(w * e)), int(math.ceil(h * e))
    x0 = int((nw - W) * desloc)
    y0 = int((nh - H) * 0.5)
    return x0, y0, nw, nh


def fundo_de_modelo(d, W, H, rnd, var):
    g = d['grafo']
    w0, h0 = g['largura'], g['altura']
    e = max(W / w0, H / h0) * var.get('zoom_fundo', 1.0)
    nw, nh = int(math.ceil(w0 * e)), int(math.ceil(h0 * e))
    img = B.desenhar(g, nw, nh)
    x0 = int((nw - W) * var.get('desloc_fundo', 0.5))
    y0 = int((nh - H) * 0.5)
    img = img[y0:y0 + H, x0:x0 + W]
    if var.get('espelhar_fundo', 0) > 0.5:
        img = img[:, ::-1]
    return np.ascontiguousarray(img)


def objeto_de_modelo(d, altura_px, espelhar, cor_nome=None):
    """desenha o objeto na altura pedida (pelo grafo, com a base de tons dele) e recorta pela silhueta. Volta (rgb, alfa)."""
    reg = d['reg']
    g = d['grafo']
    x, y, bw, bh = reg['caixa_obj']
    e = altura_px / max(1, bh)
    W0, H0 = g['largura'], g['altura']
    nw, nh = max(8, int(W0 * e)), max(8, int(H0 * e))
    img = B.desenhar(g, nw, nh)
    alfa = cv2.resize(d['alfa'], (nw, nh), interpolation=cv2.INTER_LINEAR)
    x0, y0 = int(x * e), int(y * e)
    x1, y1 = min(nw, int((x + bw) * e) + 1), min(nh, int((y + bh) * e) + 1)
    img, alfa = img[y0:y1, x0:x1], alfa[y0:y1, x0:x1]
    if espelhar:
        img, alfa = img[:, ::-1], alfa[:, ::-1]
    alfa = tirar_aureola(img, alfa, (reg.get('recorte_info') or {}).get('fundo_rgb'))
    if cor_nome:
        img = recolorir(img, alfa, cor_nome)
    return np.ascontiguousarray(img), np.ascontiguousarray(alfa)


def tirar_aureola(img, alfa, fundo_rgb, lim=22.0):
    """(21/11, doug: girassol com um quadrado claro em volta) sobra do fundo do alvo dentro da silhueta: pixels com a cor do fundo
    original que ENCOSTAM no lado de fora. O que tem a cor do fundo mas fica no meio do objeto (miolo branco etc.) não sai."""
    if not fundo_rgb or alfa.size == 0:
        return alfa
    lab = cv2.cvtColor(np.ascontiguousarray(img), cv2.COLOR_RGB2LAB).astype(np.float32)
    lf = cv2.cvtColor(np.uint8([[fundo_rgb]]), cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)
    perto = (np.linalg.norm(lab - lf, axis=-1) < lim) & (alfa > 0.5)
    if not perto.any():
        return alfa
    fora = cv2.dilate((alfa <= 0.5).astype(np.uint8), np.ones((3, 3), np.uint8))
    fora[0, :] = fora[-1, :] = fora[:, 0] = fora[:, -1] = 1
    n, cc = cv2.connectedComponents(perto.astype(np.uint8), connectivity=8)
    if n <= 1:
        return alfa
    toca = np.unique(cc[(fora > 0) & perto])
    tirar = np.isin(cc, toca[toca > 0])
    if tirar.mean() > 0.6 * max(1e-6, float((alfa > 0.5).mean())):          # tiraria o objeto quase todo: cor do fundo = cor do objeto
        return alfa
    out = alfa.copy()
    out[tirar] = 0.0
    return cv2.GaussianBlur(out, (0, 0), 0.7)


CORES_RGB = {'vermelho': (200, 30, 35), 'azul': (30, 80, 210), 'amarelo': (240, 205, 30), 'verde': (40, 150, 60), 'laranja': (240, 120, 25),
             'roxo': (110, 45, 170), 'rosa': (235, 110, 170), 'ciano': (20, 170, 180), 'marrom': (115, 70, 35), 'preto': (25, 25, 28),
             'branco': (240, 240, 240), 'cinza': (128, 128, 128), 'bege': (230, 200, 160), 'dourado': (212, 175, 55), 'prateado': (192, 195, 200)}


def recolorir(img, alfa, cor_nome):
    alvo = CORES_RGB.get(cor_nome)
    if not alvo:
        return img
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    la = cv2.cvtColor(np.uint8([[alvo]]), cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)
    sel = alfa > 0.5
    if not sel.any():
        return img
    m = lab[sel].mean(0)
    out = lab.copy()
    out[..., 1:] = lab[..., 1:] - m[1:] + la[1:]
    out[..., 0] = lab[..., 0] + (la[0] - m[0]) * 0.6
    rgb = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    a = alfa[..., None]
    return (rgb * a + img * (1 - a)).astype(np.uint8)


def harmonizar(obj, alfa, fundo_local, quanto_cor=0.3, quanto_luz=0.15):
    lo = cv2.cvtColor(obj, cv2.COLOR_RGB2LAB).astype(np.float32)
    lf = cv2.cvtColor(fundo_local, cv2.COLOR_RGB2LAB).astype(np.float32).reshape(-1, 3).mean(0)
    sel = alfa > 0.5
    if not sel.any():
        return obj
    mo = lo[sel].mean(0)
    lo[..., 1:] += (lf[1:] - mo[1:]) * quanto_cor
    lo[..., 0] += (lf[0] - mo[0]) * quanto_luz
    return cv2.cvtColor(np.clip(lo, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def colar(img, mascara, fonte_mapa, obj, alfa, x, y, fonte_id, sombra=0.45, no_chao=True):
    H, W = img.shape[:2]
    h, w = obj.shape[:2]
    if no_chao and sombra > 0:
        sh = np.zeros((H, W), np.float32)
        cx, cy = int(x + w / 2), int(y + h * 0.98)
        cv2.ellipse(sh, (cx, cy), (max(2, int(w * 0.42)), max(2, int(h * 0.06))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
        sh = cv2.GaussianBlur(sh, (0, 0), max(1.5, w * 0.04)) * sombra
        img[:] = (img * (1 - sh[..., None])).astype(np.float32)
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if xb <= xa or yb <= ya:
        return
    o = obj[ya - y:yb - y, xa - x:xb - x].astype(np.float32)
    a = alfa[ya - y:yb - y, xa - x:xb - x][..., None]
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - a) + o * a
    mascara[ya:yb, xa:xb] = np.maximum(mascara[ya:yb, xa:xb], a[..., 0])
    fonte_mapa[ya:yb, xa:xb][a[..., 0] > 0.5] = fonte_id


def criar(cena, escolher, W, H, rnd, var=None, referencia=None):
    """cena: saída do entender. escolher(conceito, tipo, evitar) -> (arquivo_modelo, id_no) ou None.
    Volta dict(img uint8, mascara_objeto float, usados=[...], fontes={...}, faltaram=[...], horizonte)."""
    var = dict(var or {})
    usados, faltaram, fontes = [], [], {}
    fonte_mapa = np.zeros((H, W), np.int16)          # 0 regras do Claude, 1 alvo externo, 2 imagem do doug, 3 referência
    FONTE = {'alvo_externo': 1, 'imagem_doug': 2}
    luz = cena.get('luz') or []
    cen = cena.get('cenario')
    fundo = None
    if referencia is not None and var.get('ref_como_fundo', 1) > 0.5:
        x0, y0, nw, nh = cobrir(referencia, W, H, rnd)
        fundo = cv2.resize(referencia, (nw, nh), interpolation=cv2.INTER_AREA)[y0:y0 + H, x0:x0 + W]
        fonte_mapa[:] = 3
    elif cen:
        ch = escolher(cen['conceito'], 'cenario', set())
        if ch:
            d = B.ler_modelo(ch[0])
            fundo = fundo_de_modelo(d, W, H, rnd, var)
            usados.append({'conceito': cen['conceito'], 'tipo': 'cenario', 'modelo': ch[1], 'arquivo_modelo': ch[0], 'fonte': d['reg']['fonte'],
                           'alvo': d['reg']['arquivo'], 'alvo_sha': d['reg']['sha']})
            fonte_mapa[:] = FONTE.get(d['reg']['fonte'], 0)
        elif cen['conceito'] not in POR_REGRAS:
            faltaram.append(cen['conceito'])
    if cen and cen['conceito'] in ('noite', 'espaco', 'aurora') and 'noite' not in luz:
        luz = list(luz) + ['noite']
    if cen and cen['conceito'] in ('por do sol', 'nascer do sol') and 'por do sol' not in luz:
        luz = list(luz) + ['por do sol']
    hz = var.get('horizonte', None)
    fundo_liso = cena.get('fundo_cor') if (fundo is None and cena.get('fundo_cor') in CORES_RGB) else None
    if fundo_liso:
        # (21/11, doug: "um girassol em um fundo preto") fundo de uma cor só, com um leve degradê de estúdio; objeto no meio, sem chão
        c = np.array(CORES_RGB[fundo_liso], np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
        k = (1.06 - 0.22 * np.clip(r, 0, 1))[..., None] if fundo_liso not in ('preto',) else (1.0 + 0.0 * r)[..., None]
        fundo = np.clip(c[None, None, :] * k + (0 if fundo_liso != 'preto' else 0), 0, 255).astype(np.uint8)
        hz = 1.0
        luz = [l for l in luz if l not in ('noite',)]
    if fundo is None:
        hz = hz or var.get('horizonte_regra', 0.62 if cena.get('objetos') else 0.7)
        if cen and cen['conceito'] == 'espaco':
            hz = 1.0
        fundo = ceu(W, H, luz, rnd, hz, cen['conceito'] if cen else '', var)
    else:
        hz = hz or horizonte_de(fundo)
    img = fundo.astype(np.float32)
    mascara = np.zeros((H, W), np.float32)
    itens = []
    for it in cena.get('objetos') or []:
        for k in range(int(it.get('quantidade', 1))):
            itens.append(it)
    n = len(itens)
    base_frac = var.get('escala_obj', 0.5) * (1.0 if n <= 1 else 0.75 if n <= 3 else 0.55)
    ocupados = []
    evitar = set()
    # posições: espalhadas na largura, sem cair uma em cima da outra
    fatias = np.linspace(0.12, 0.88, max(1, n)) if n > 1 else [rnd.uniform(0.38, 0.62)]
    ordem = sorted(range(n), key=lambda i: (itens[i]['pos'][1] if itens[i].get('pos') is not None else rnd.random()))
    for idx, i in enumerate(ordem):
        it = itens[i]
        ch = escolher(it['conceito'], 'objeto', evitar)
        if not ch and it['conceito'] in OBJ_REGRAS:
            astro(img, it['conceito'], W, H, hz, rnd, it.get('lugar'))
            continue
        if not ch:
            if it['conceito'] not in faltaram:
                faltaram.append(it['conceito'])
            continue
        evitar.add(ch[1])          # varia o exemplar entre cópias do mesmo conceito
        d = B.ler_modelo(ch[0])
        if d.get('alfa') is None or 'caixa_obj' not in d['reg']:
            faltaram.append(it['conceito'])
            continue
        lugar = it.get('lugar')
        no_ceu = lugar == 'ceu' or (it['conceito'] in NO_CEU and lugar not in ('chao',))
        cx = fatias[idx] if n > 1 else fatias[0]
        if lugar == 'esquerda':
            cx = rnd.uniform(0.18, 0.32)
        elif lugar == 'direita':
            cx = rnd.uniform(0.68, 0.82)
        elif lugar == 'centro':
            cx = 0.5
        cx = float(np.clip(cx + rnd.uniform(-0.04, 0.04), 0.08, 0.92))
        if no_ceu:
            base_y = rnd.uniform(0.18, max(0.2, hz - 0.12))
            alt = H * base_frac * 0.55 * it.get('tamanho', 1.0)
        else:
            prof = rnd.uniform(0.25, 0.9) if n > 1 else var.get('profundidade', 0.55)
            base_y = hz + (0.97 - hz) * prof
            if it['conceito'] in NA_AGUA:
                base_y = hz + (0.97 - hz) * rnd.uniform(0.1, 0.4)
            pers = 0.55 + 0.6 * (base_y - hz) / max(0.05, 1 - hz)          # mais embaixo = mais perto = maior
            alt = H * base_frac * pers * it.get('tamanho', 1.0)
        fixo = it.get('pos') is not None          # modo "do zero": o doug pôs o objeto aqui (x, y do pé) com esta altura
        if fixo:
            cx, base_y = float(it['pos'][0]), float(it['pos'][1])
            alt = H * float(it.get('alt', 0.3))
            no_ceu = bool(it.get('no_ceu', base_y < hz - 0.05))
        if fundo_liso and not fixo:
            alt = H * min(0.8, 0.72 / max(1, n) ** 0.5) * it.get('tamanho', 1.0)
            if n > 1:
                base_y = 0.5 + 0.5 * alt / H
        alt = float(np.clip(alt, 12, H * 0.98))
        espelho = bool(it['espelhar']) if 'espelhar' in it else (rnd.random() < 0.5)
        obj, alfa = objeto_de_modelo(d, alt, espelho, it.get('cor'))
        h, w = obj.shape[:2]
        x = int(cx * W - w / 2)
        y = int(base_y * H - (h / 2 if (no_ceu and not fixo) else h))
        if not fixo:
            y = int(np.clip(y, 0 if fundo_liso else -h // 8, max(0, H - h - (int(0.04 * H) if fundo_liso else 0))))
            if fundo_liso and n <= 1:          # fundo liso: o objeto fica centrado, como foto de estúdio
                y = int((H - h) / 2)
        loc = img[max(0, y):max(1, min(H, y + h)), max(0, x):max(1, min(W, x + w))]
        if loc.size:
            obj = harmonizar(obj, alfa, np.clip(loc, 0, 255).astype(np.uint8), 0.05 if fundo_liso else var.get('harmonia_cor', 0.3), 0.03 if fundo_liso else var.get('harmonia_luz', 0.15))
        colar(img, mascara, fonte_mapa, obj, alfa, x, y, FONTE.get(d['reg']['fonte'], 0), 0.0 if fundo_liso else var.get('sombra', 0.45), not no_ceu and not fundo_liso)
        usados.append({'conceito': it['conceito'], 'tipo': 'objeto', 'modelo': ch[1], 'arquivo_modelo': ch[0], 'fonte': d['reg']['fonte'],
                       'alvo': d['reg']['arquivo'], 'alvo_sha': d['reg']['sha'], 'caixa': [x, y, w, h]})
    tot = float(fonte_mapa.size)
    nomes = {0: 'regras do Claude (céu, chão, sombra)', 1: 'aprendido de alvo externo (SD-Turbo, bancada)', 2: 'aprendido de imagem do doug',
             3: 'referência do doug'}
    for k, nm in nomes.items():
        c = float((fonte_mapa == k).sum()) / tot
        if c > 0.001:
            fontes[nm] = round(c, 3)
    return {'img': np.clip(img, 0, 255).astype(np.uint8), 'mascara_objeto': mascara, 'usados': usados, 'faltaram': faltaram,
            'fontes': fontes, 'horizonte': round(float(hz), 3)}


def perto_do_alvo(img, usados):
    """a imagem final não pode ser cópia do alvo de onde o fundo veio (bancada de regras, 16/11). Volta o maior SSIM."""
    from cerebro import V
    maior = 0.0
    for u in usados:
        if u['tipo'] != 'cenario':
            continue
        try:
            alvo = B.carregar_imagem(u['alvo'], 256)
            a = cv2.resize(img, (alvo.shape[1], alvo.shape[0]), interpolation=cv2.INTER_AREA)
            maior = max(maior, V._ssim(a, alvo))
        except Exception:
            pass
    return round(maior, 3)
