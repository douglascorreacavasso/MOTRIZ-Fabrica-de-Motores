# -*- coding: utf-8 -*-
"""PULSOS DE TEXTURA E PINCEL (Claude, 08/11, pedido do Douglas: "se não existe regras de textura e pincel, pesquisa todas que existem
e dá para ele como verdades; ele pode criar novas além destas").

Fonte do levantamento: as famílias de técnicas de estilização artística da literatura de renderização não fotorrealista (NPR),
como organizadas em Kyprianidis, Collomosse, Wang e Isenberg, "State of the 'Art': A Taxonomy of Artistic Stylization Techniques for
Images and Video", IEEE TVCG 19(5), 2013. Cada técnica clássica virou um pulso simples, determinístico (semente fixa) e com prova:
  FILTROS QUE PRESERVAM BORDA (abstração):  kuwahara (Kuwahara 1976), oleo (pintura a óleo por moda de intensidade),
                                            abstracao (bilateral, Tomasi e Manduchi 1998), cel (desenho animado: tons em degraus)
  LINHAS:                                   contorno_xdog (XDoG, Winnemöller 2012), lapis (esboço a lápis por "color dodge")
  TRAÇOS (stroke-based):                    pinceladas (traços na direção da borda, à la Hertzmann 1998), pontilhismo (pontos,
                                            Seurat), hachura (linhas cruzadas por tom), meio_tom (retícula de pontos), dither (Bayer)
  REGIÕES:                                  vitral (células de Voronoi com chumbo), pixel_arte (blocos com poucos níveis)
  MÍDIA E SUPERFÍCIE:                       tela (trama de tela), papel (granulação de aquarela), escurecer_bordas (borda de
                                            pigmento da aquarela, Curtis 1997), relevo (gravura/emboss), arrasto (esfumar ao longo
                                            do fluxo da imagem, carvão/pastel), brilho_difuso (bloom), aberracao (deslocamento de canais)
Todos: x float RGB 0..1 -> x float RGB 0..1."""
import math

import numpy as np

LUMA_TX = np.array([0.299, 0.587, 0.114], np.float32)


def _tx_lum(x):
    return x @ LUMA_TX


def _tx_box(a, r):
    from scipy.ndimage import uniform_filter
    size = (2 * r + 1, 2 * r + 1) + ((1,) if a.ndim == 3 else ())
    return uniform_filter(a, size=size, mode='reflect')


def _tx_gauss(a, s):
    from scipy.ndimage import gaussian_filter
    sig = (s, s, 0) if a.ndim == 3 else (s, s)
    return gaussian_filter(a, sigma=sig, mode='reflect')


def _tx_grad(l):
    from scipy.ndimage import sobel
    return sobel(l, 1, mode='reflect'), sobel(l, 0, mode='reflect')


# ---------------------------------------------------------------- abstração (preserva borda)
def p_kuwahara(x, raio=3):
    """Kuwahara: para cada pixel, das 4 janelas em quadrante, fica a média da janela de menor variância (pincel de óleo)."""
    r = int(raio)
    l = _tx_lum(x)
    pad = np.pad(x, ((r, r), (r, r), (0, 0)), mode='reflect')
    lp = np.pad(l, r, mode='reflect')
    h, w = l.shape
    m_ = _tx_box(pad, r // 2 if r > 1 else 1)
    v_ = _tx_box(lp ** 2, r // 2 if r > 1 else 1) - _tx_box(lp, r // 2 if r > 1 else 1) ** 2
    d = max(1, r // 2)
    melhor_v = np.full((h, w), np.inf, np.float32)
    out = np.zeros_like(x)
    for dy in (-d, d):
        for dx in (-d, d):
            vv = v_[r + dy:r + dy + h, r + dx:r + dx + w]
            mm = m_[r + dy:r + dy + h, r + dx:r + dx + w]
            sel = vv < melhor_v
            melhor_v = np.where(sel, vv, melhor_v)
            out[sel] = mm[sel]
    return out


def p_oleo(x, raio=3, niveis=16):
    """pintura a óleo: no raio, a intensidade mais frequente vence; a cor é a média dos pixels dessa intensidade."""
    l = np.clip(_tx_lum(x), 0, 1)
    b = np.minimum((l * niveis).astype(int), niveis - 1)
    melhor_c = np.zeros(l.shape, np.float32)
    out = np.zeros_like(x)
    for k in range(int(niveis)):
        m = (b == k).astype(np.float32)
        c = _tx_box(m, int(raio))
        soma = _tx_box(x * m[..., None], int(raio))
        sel = c > melhor_c
        melhor_c = np.where(sel, c, melhor_c)
        out[sel] = (soma[sel] / np.maximum(c[sel][:, None], 1e-6))
    return out


def p_abstracao(x, raio=5, sigma_cor=0.12, repeticoes=2):
    """bilateral: suaviza dentro das regiões e mantém as bordas (abstração de cor, base de aquarela e desenho)."""
    import cv2
    y = x.astype(np.float32)
    for _ in range(int(repeticoes)):
        y = cv2.bilateralFilter(y, d=2 * int(raio) + 1, sigmaColor=float(sigma_cor), sigmaSpace=float(raio))
    return y


def p_cel(x, niveis=4, suavidade=0.0):
    """desenho animado: a luminância vira degraus (niveis), a cor (croma) fica."""
    l = _tx_lum(x)[..., None]
    q = np.floor(np.clip(l, 0, 0.9999) * niveis) / max(1, niveis - 1)
    q = np.clip(q, 0, 1)
    return np.clip(x - l + q, 0, 1)


# ---------------------------------------------------------------- linhas
def p_contorno_xdog(x, sigma=1.0, k=1.6, p=18.0, eps=0.6, phi=10.0, mistura=1.0):
    """XDoG: diferença de gaussianas realçada com limiar suave -> linhas de tinta; multiplica sobre a imagem (mistura 0..1)."""
    l = _tx_lum(x)
    g1, g2 = _tx_gauss(l, sigma), _tx_gauss(l, sigma * k)
    d = (1 + p) * g1 - p * g2
    t = np.where(d >= eps, 1.0, 1.0 + np.tanh(phi * (d - eps)))
    linhas = np.clip(t, 0, 1)[..., None]
    return x * (1 - mistura + mistura * linhas)


def p_lapis(x, raio=6.0):
    """esboço a lápis: cinza / (1 - desfoque(negativo do cinza)) ("color dodge")."""
    l = _tx_lum(x)
    inv_b = _tx_gauss(1 - l, float(raio))
    s = np.clip(l / np.maximum(1 - inv_b, 1e-3), 0, 1)
    return np.repeat(s[..., None], 3, -1)


# ---------------------------------------------------------------- traços
def p_pinceladas(x, tamanho=5, comprimento=9, semente=3, fundo_raio=3.0):
    """traços de pincel: centros em grade com tremor (semente fixa); cor = imagem suavizada no centro; direção = ao longo da borda
    (perpendicular ao gradiente). Ordem dos traços sorteada com a mesma semente."""
    import cv2
    h, w = x.shape[:2]
    base = _tx_gauss(x, float(fundo_raio))
    gx, gy = _tx_grad(_tx_gauss(_tx_lum(x), 2.0))
    tela = (base * 255).astype(np.uint8).copy()
    r = np.random.default_rng(int(semente))
    passo = max(2, int(tamanho))
    pts = [(y0, x0) for y0 in range(0, h, passo) for x0 in range(0, w, passo)]
    r.shuffle(pts)
    for y0, x0 in pts:
        yy = int(min(h - 1, max(0, y0 + r.integers(-passo // 2, passo // 2 + 1))))
        xx = int(min(w - 1, max(0, x0 + r.integers(-passo // 2, passo // 2 + 1))))
        ang = math.atan2(gy[yy, xx], gx[yy, xx]) + math.pi / 2
        dx, dy = math.cos(ang) * comprimento / 2, math.sin(ang) * comprimento / 2
        cor = tuple(int(v) for v in (base[yy, xx] * 255))
        cv2.line(tela, (int(xx - dx), int(yy - dy)), (int(xx + dx), int(yy + dy)), cor, thickness=max(1, int(tamanho) // 2 + 1),
                 lineType=cv2.LINE_AA)
    return tela.astype(np.float32) / 255.0


def p_pontilhismo(x, passo=5, raio=2, semente=5, fundo=0.95):
    """pontilhismo: pontos de cor local sobre fundo claro, em grade com tremor (semente fixa)."""
    import cv2
    h, w = x.shape[:2]
    base = _tx_gauss(x, 1.0)
    tela = np.full((h, w, 3), int(fundo * 255), np.uint8)
    r = np.random.default_rng(int(semente))
    for y0 in range(0, h, int(passo)):
        for x0 in range(0, w, int(passo)):
            yy = int(min(h - 1, max(0, y0 + r.integers(-1, 2))))
            xx = int(min(w - 1, max(0, x0 + r.integers(-1, 2))))
            cv2.circle(tela, (xx, yy), int(raio), tuple(int(v) for v in base[yy, xx] * 255), -1, lineType=cv2.LINE_AA)
    return tela.astype(np.float32) / 255.0


def p_hachura(x, espacamento=6, niveis=4, espessura=1):
    """hachura: quanto mais escuro o tom, mais famílias de linhas (45°, 135°, 0°, 90°) se cruzam; tinta preta sobre papel branco."""
    h, w = x.shape[:2]
    l = _tx_lum(x)
    yy, xx = np.mgrid[0:h, 0:w]
    e = max(2, int(espacamento))
    fam = [((xx + yy) % e) < espessura, ((xx - yy) % e) < espessura, (yy % e) < espessura, (xx % e) < espessura]
    tinta = np.zeros((h, w), bool)
    for i in range(min(int(niveis), 4)):
        limiar = 1 - (i + 1) / (min(int(niveis), 4) + 1)
        tinta |= fam[i] & (l < limiar)
    return np.repeat(np.where(tinta, 0.08, 0.97)[..., None], 3, -1).astype(np.float32)


def p_meio_tom(x, passo=6, angulo=45.0):
    """retícula (meio-tom): grade girada; cada célula vira um ponto preto de área proporcional ao escuro."""
    h, w = x.shape[:2]
    l = _tx_gauss(_tx_lum(x), passo / 3.0)
    a = math.radians(angulo)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xx * math.cos(a) + yy * math.sin(a)) / passo
    v = (-xx * math.sin(a) + yy * math.cos(a)) / passo
    du, dv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    dist = np.sqrt(du * du + dv * dv)
    raio = np.sqrt(np.clip(1 - l, 0, 1) / math.pi)
    return np.repeat(np.where(dist < raio, 0.05, 0.97)[..., None], 3, -1).astype(np.float32)


def p_dither(x, niveis=2):
    """pontilhado ordenado (matriz de Bayer 4x4): poucos níveis por canal, padrão regular de pontos."""
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16.0 - 0.5
    h, w = x.shape[:2]
    t = np.tile(B, (h // 4 + 1, w // 4 + 1))[:h, :w][..., None]
    n = max(2, int(niveis))
    return np.round(np.clip(x + t / (n - 1), 0, 1) * (n - 1)) / (n - 1)


# ---------------------------------------------------------------- regiões
def p_vitral(x, celulas=120, semente=9, chumbo=0.12):
    """vitral: células de Voronoi (pontos sorteados com semente fixa), cada uma com a cor média; bordas escuras (chumbo)."""
    from scipy.spatial import cKDTree
    from scipy.ndimage import sobel
    h, w = x.shape[:2]
    r = np.random.default_rng(int(semente))
    pts = np.c_[r.uniform(0, h, int(celulas)), r.uniform(0, w, int(celulas))]
    yy, xx = np.mgrid[0:h, 0:w]
    _, lab = cKDTree(pts).query(np.c_[yy.ravel(), xx.ravel()])
    lab = lab.reshape(h, w)
    out = np.zeros_like(x)
    for c in range(3):
        soma = np.bincount(lab.ravel(), x[..., c].ravel(), minlength=int(celulas))
        cnt = np.bincount(lab.ravel(), minlength=int(celulas))
        out[..., c] = (soma / np.maximum(cnt, 1))[lab]
    borda = (np.abs(sobel(lab.astype(np.float32), 0)) + np.abs(sobel(lab.astype(np.float32), 1))) > 0
    out[borda] = chumbo
    return out


def p_pixel_arte(x, tamanho=8, niveis=6):
    """pixel arte: blocos de tamanho fixo com a cor média e poucos níveis por canal."""
    h, w = x.shape[:2]
    t = max(2, int(tamanho))
    hh, ww = (h // t) * t, (w // t) * t
    y = x.copy()
    blocos = x[:hh, :ww].reshape(hh // t, t, ww // t, t, 3).mean((1, 3))
    n = max(2, int(niveis))
    blocos = np.round(blocos * (n - 1)) / (n - 1)
    y[:hh, :ww] = np.repeat(np.repeat(blocos, t, 0), t, 1)
    return y


# ---------------------------------------------------------------- mídia e superfície
def p_tela(x, forca=0.08, periodo=4.0, semente=13):
    """trama de tela de pintura: fios cruzados (senos) + fibra (ruído fixo), multiplicando a imagem."""
    h, w = x.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    trama = 0.5 * (np.sin(2 * math.pi * xx / periodo) * np.sin(2 * math.pi * yy / periodo)) + 0.5
    fibra = _tx_gauss(np.random.default_rng(int(semente)).random((h, w)).astype(np.float32), 0.7)
    t = 1 - forca * (0.6 * trama + 0.4 * fibra)
    return x * t[..., None]


def p_papel(x, forca=0.06, escala=2.0, semente=17):
    """granulação de papel de aquarela: o pigmento se junta nos vales do papel (ruído de várias escalas, semente fixa)."""
    h, w = x.shape[:2]
    r = np.random.default_rng(int(semente))
    g = sum(_tx_gauss(r.random((h, w)).astype(np.float32), escala * s) * (1 / s) for s in (1, 2, 4))
    g = (g - g.mean()) / (g.std() + 1e-6)
    return x * (1 - forca * np.clip(g, -2, 2)[..., None] * (1 - _tx_lum(x))[..., None])


def p_escurecer_bordas(x, forca=0.35, raio=1.5):
    """borda de pigmento (aquarela): onde a cor muda, o pigmento acumula e escurece."""
    gx, gy = _tx_grad(_tx_gauss(_tx_lum(x), float(raio)))
    m = np.clip(np.sqrt(gx * gx + gy * gy) * 2, 0, 1)
    return x * (1 - forca * m)[..., None]


def p_relevo(x, forca=1.0, angulo=135.0, mistura=1.0):
    """relevo (gravura): a luminância vira altura e é iluminada de um ângulo; mistura 1 = só o relevo cinza."""
    gx, gy = _tx_grad(_tx_lum(x))
    a = math.radians(angulo)
    e = np.clip(0.5 + forca * 0.25 * (gx * math.cos(a) + gy * math.sin(a)), 0, 1)
    r3 = np.repeat(e[..., None], 3, -1)
    return x * (1 - mistura) + r3 * mistura


def p_arrasto(x, passos=6, distancia=1.0):
    """esfumar (carvão, pastel, pincel seco): a cor é arrastada ao longo do fluxo da imagem (tangente da borda), passos fixos."""
    import cv2
    h, w = x.shape[:2]
    gx, gy = _tx_grad(_tx_gauss(_tx_lum(x), 2.0))
    n = np.sqrt(gx * gx + gy * gy) + 1e-6
    tx, ty = -gy / n, gx / n
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    acc, y = x.copy(), x.astype(np.float32)
    for i in range(1, int(passos) + 1):
        for s in (1, -1):
            mx = (xx + s * i * distancia * tx).astype(np.float32)
            my = (yy + s * i * distancia * ty).astype(np.float32)
            acc = acc + cv2.remap(y, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / (2 * int(passos) + 1)


def p_brilho_difuso(x, limiar=0.7, raio=6.0, forca=0.6):
    """bloom: o que passa do limiar de luz é desfocado e somado (brilho que vaza)."""
    claro = np.clip(x - limiar, 0, 1) / max(1e-3, 1 - limiar)
    return x + forca * _tx_gauss(claro, float(raio))


def p_aberracao(x, desloc=2):
    """aberração cromática: vermelho para um lado, azul para o outro (lente barata)."""
    d = int(desloc)
    y = x.copy()
    y[..., 0] = np.roll(x[..., 0], d, axis=1)
    y[..., 2] = np.roll(x[..., 2], -d, axis=1)
    return y


# ---------------------------------------------------------------- pintura por regiões (09/11: o efeito que saiu no item 10 das fotos difíceis)
def p_pintura_regioes(x, cores=64, area_min=0.00025, simplifica=0.004, base=24):
    """pintura por regiões: paleta (corte mediano, `cores` cores) -> cada mancha de cor vira um polígono simplificado (tolerância
    `simplifica`×perímetro) preenchido chapado, do maior para o menor, sobre uma base de tons borrada (grade `base`×`base`);
    manchas menores que `area_min` da imagem desaparecem. Dá facetas de tinta chapada com borda poligonal (estilo "Arcane")."""
    import cv2
    from PIL import Image as _I
    u8 = (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = u8.shape[:2]
    q = _I.fromarray(u8).quantize(colors=int(cores), method=_I.Quantize.MEDIANCUT, dither=_I.Dither.NONE)
    mapa = np.asarray(q)
    pal = np.asarray(q.getpalette(), np.uint8).reshape(-1, 3)[:int(cores)]
    out = np.asarray(_I.fromarray(u8).resize((int(base), int(base)), _I.BOX).resize((w, h), _I.BILINEAR)).copy()
    pecas = []
    for k in np.unique(mapa):
        n, cc, stats, _ = cv2.connectedComponentsWithStats((mapa == k).astype(np.uint8), connectivity=4)
        for j in range(1, n):
            area = int(stats[j][4])
            if area < area_min * h * w:
                continue
            mask = (cc == j).astype(np.uint8)
            cts, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
            if hier is None:
                continue
            ext = [c for i, c in enumerate(cts) if hier[0][i][3] < 0]
            if not ext:
                continue
            ext = max(ext, key=cv2.contourArea)
            bur = [c for i, c in enumerate(cts) if hier[0][i][3] >= 0 and cv2.contourArea(c) > 0.0005 * h * w]
            pecas.append((area, ext, bur, pal[k]))
    for area, ext, bur, rgb in sorted(pecas, key=lambda p: -p[0]):
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [cv2.approxPolyDP(ext, simplifica * cv2.arcLength(ext, True), True)], 1)
        for b in bur:
            cv2.fillPoly(m, [cv2.approxPolyDP(b, simplifica * cv2.arcLength(b, True), True)], 0)
        out[m.astype(bool)] = rgb
    return out.astype(np.float32) / 255.0


PULSOS_TEXTURA = {
    'pintura_regioes': (p_pintura_regioes, ['região', 'pintura', 'faceta'], 'imagem maior que a grade da base'),
    'kuwahara': (p_kuwahara, ['pincel', 'abstração'], 'imagem maior que 2·raio'),
    'oleo': (p_oleo, ['pincel', 'abstração'], 'imagem maior que 2·raio'),
    'abstracao': (p_abstracao, ['abstração', 'suave'], 'imagem com pixels'),
    'cel': (p_cel, ['desenho', 'tom'], 'imagem com pixels'),
    'contorno_xdog': (p_contorno_xdog, ['linha', 'tinta'], 'imagem com bordas (não uniforme)'),
    'lapis': (p_lapis, ['linha', 'desenho'], 'imagem com bordas (não uniforme)'),
    'pinceladas': (p_pinceladas, ['pincel', 'traço'], 'imagem maior que o traço'),
    'pontilhismo': (p_pontilhismo, ['traço', 'ponto'], 'imagem maior que o passo'),
    'hachura': (p_hachura, ['traço', 'linha', 'tom'], 'imagem com pixels'),
    'meio_tom': (p_meio_tom, ['ponto', 'impressão'], 'imagem maior que o passo'),
    'dither': (p_dither, ['ponto', 'impressão'], 'imagem com pixels'),
    'vitral': (p_vitral, ['região', 'mosaico'], 'imagem maior que as células'),
    'pixel_arte': (p_pixel_arte, ['região', 'bloco'], 'imagem maior que o bloco'),
    'tela': (p_tela, ['textura', 'superfície'], 'imagem com pixels'),
    'papel': (p_papel, ['textura', 'superfície'], 'imagem com pixels'),
    'escurecer_bordas': (p_escurecer_bordas, ['aquarela', 'borda'], 'imagem com bordas'),
    'relevo': (p_relevo, ['textura', 'luz'], 'imagem com bordas'),
    'arrasto': (p_arrasto, ['pincel', 'esfumado'], 'imagem com pixels'),
    'brilho_difuso': (p_brilho_difuso, ['luz', 'brilho'], 'imagem com partes claras'),
    'aberracao': (p_aberracao, ['lente', 'cor'], 'imagem com pixels'),
}
PROVA_PARAMS_TEXTURA = {n: {} for n in PULSOS_TEXTURA}
FILTROS_BASE_TEXTURA = {      # estilos clássicos montados só com pulsos básicos (selados como fórmula conhecida)
    # ★ DOUGLAS 09/11 (ênfase): "gostei do efeito de pintura do item 10, lembrou Arcane; salve como filtro de pintura". Era o efeito
    # colateral da reconstrução por regiões (vetorizar.reconstruir) na foto 010 da pasta MAIS DIFICIL; aqui vira filtro de verdade,
    # com os mesmos parâmetros (64 cores, área mínima 0,025 %, simplificação 0,4 % do perímetro, base 24×24). Interessante como
    # ESTILO; não serve para reprodução exata (para isso o detalhe fino tem de ficar).
    'pintura arcane': {'receita': [{'pulso': 'pintura_regioes', 'params': {'cores': 64, 'area_min': 0.00025, 'simplifica': 0.004, 'base': 24}}],
                       'etiquetas': ['pintura', 'faceta', 'região', 'Arcane', 'estilo', 'Douglas gostou'],
                       'o_que_faz': 'FILTRO DE PINTURA (estilo Arcane) ★ Douglas 09/11 gostou e pediu para guardar com ênfase: manchas de cor '
                                    'viram facetas chapadas de borda poligonal sobre base de tons borrada; é estilo, não reprodução exata'},
    'pintura a óleo': {'receita': [{'pulso': 'oleo', 'params': {'raio': 3, 'niveis': 16}}, {'pulso': 'tela', 'params': {'forca': 0.06}}],
                       'etiquetas': ['pincel', 'óleo', 'tela'], 'o_que_faz': 'cor por moda de intensidade (óleo) e trama de tela'},
    'kuwahara': {'receita': [{'pulso': 'kuwahara', 'params': {'raio': 4}}], 'etiquetas': ['pincel', 'abstração'],
                 'o_que_faz': 'média da janela mais uniforme (pinceladas largas)'},
    'aquarela': {'receita': [{'pulso': 'abstracao', 'params': {'raio': 5, 'sigma_cor': 0.15, 'repeticoes': 3}},
                             {'pulso': 'escurecer_bordas', 'params': {'forca': 0.35}}, {'pulso': 'papel', 'params': {'forca': 0.08}}],
                 'etiquetas': ['aquarela', 'pincel', 'papel'], 'o_que_faz': 'cor abstraída, borda de pigmento e granulação do papel'},
    'lápis': {'receita': [{'pulso': 'lapis', 'params': {'raio': 6.0}}], 'etiquetas': ['desenho', 'linha'], 'o_que_faz': 'esboço a lápis (color dodge)'},
    'quadrinhos': {'receita': [{'pulso': 'abstracao', 'params': {'raio': 4, 'sigma_cor': 0.12}}, {'pulso': 'cel', 'params': {'niveis': 4}},
                               {'pulso': 'contorno_xdog', 'params': {}}],
                   'etiquetas': ['desenho', 'tinta', 'cel'], 'o_que_faz': 'cores em degraus e contorno de tinta (XDoG)'},
    'pontilhismo': {'receita': [{'pulso': 'pontilhismo', 'params': {'passo': 5, 'raio': 2}}], 'etiquetas': ['ponto', 'Seurat'],
                    'o_que_faz': 'pontos de cor sobre fundo claro'},
    'pinceladas': {'receita': [{'pulso': 'pinceladas', 'params': {'tamanho': 5, 'comprimento': 9}}, {'pulso': 'tela', 'params': {'forca': 0.05}}],
                   'etiquetas': ['pincel', 'traço'], 'o_que_faz': 'traços na direção das bordas, sobre tela'},
    'hachura': {'receita': [{'pulso': 'hachura', 'params': {'espacamento': 6}}], 'etiquetas': ['traço', 'gravura'], 'o_que_faz': 'linhas cruzadas por tom'},
    'meio-tom': {'receita': [{'pulso': 'meio_tom', 'params': {'passo': 6}}], 'etiquetas': ['impressão', 'ponto'], 'o_que_faz': 'retícula de jornal'},
    'vitral': {'receita': [{'pulso': 'vitral', 'params': {'celulas': 120}}], 'etiquetas': ['mosaico', 'região'], 'o_que_faz': 'células de Voronoi com chumbo'},
    'pixel arte': {'receita': [{'pulso': 'pixel_arte', 'params': {'tamanho': 8, 'niveis': 6}}], 'etiquetas': ['bloco', 'jogo antigo'],
                   'o_que_faz': 'blocos com poucos níveis'},
    'carvão': {'receita': [{'pulso': 'lapis', 'params': {'raio': 4.0}}, {'pulso': 'arrasto', 'params': {'passos': 5}},
                           {'pulso': 'papel', 'params': {'forca': 0.1}}], 'etiquetas': ['desenho', 'esfumado'], 'o_que_faz': 'esboço esfumado no papel'},
    'gravura': {'receita': [{'pulso': 'relevo', 'params': {'forca': 1.0}}], 'etiquetas': ['textura', 'relevo'], 'o_que_faz': 'relevo iluminado'},
}
