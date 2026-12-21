# -*- coding: utf-8 -*-
"""PULSOS DE FILTRO DE IMAGEM (Claude, 08/11, pedido do Douglas: "regras e diretrizes por geração de imagem"; filtro = lista de regras).

Ideia do Douglas: um modelo treinado de filtro guarda, nos pesos, regras de como mudar a imagem. Em vez de carregar gigas de pesos,
extrair essas regras em forma simples (etiquetas de efeito + passos), dar ao Nerael como regras de ensino, e deixar as regras básicas
com peso alto (verdades): ele não muda as básicas, mas cria filtros novos combinando-as.

Aqui ficam as PEÇAS BÁSICAS (pulsos simples, regra dos átomos: cada um faz uma coisa só, com matemática exata e conferível):
  cada pulso tem: o que faz (fórmula), as etiquetas de efeito, a pré-condição ("dá para aplicar nesta imagem?") e o teste que o prova.
Uma RECEITA de filtro = pulsos em ordem com parâmetros (faixa 2: a ordem muda o resultado). As receitas podem ser aprendidas,
criadas e alteradas; os pulsos básicos não (são verdades)."""
import math

import numpy as np

LUMA = np.array([0.299, 0.587, 0.114], np.float32)      # pesos de luminância (ITU-R BT.601)


def _f32(a):
    a = np.asarray(a)
    return a[..., :3].astype(np.float32) / (255.0 if a.dtype == np.uint8 or a.max() > 1.5 else 1.0)


def _u8(x):
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def _lum(x):
    return x @ LUMA


def _gauss(raio):
    s = max(0.3, float(raio))
    r = int(math.ceil(3 * s))
    k = np.exp(-(np.arange(-r, r + 1) ** 2) / (2 * s * s))
    return k / k.sum()


def _conv_sep(x, k):
    from scipy.ndimage import convolve1d
    y = convolve1d(x, k, axis=0, mode='reflect')
    return convolve1d(y, k, axis=1, mode='reflect')


# ------------------------------------------------------------------ pulsos (todos: x float RGB 0..1 -> x float RGB 0..1)
def p_brilho(x, d=0.0):
    """soma d a todos os canais."""
    return x + d


def p_contraste(x, k=1.0, centro=0.5):
    """afasta (k>1) ou aproxima (k<1) do centro."""
    return (x - centro) * k + centro


def p_gama(x, g=1.0):
    """x^g (g<1 clareia meios-tons, g>1 escurece)."""
    return np.power(np.clip(x, 0, 1), g)


def p_curva(x, canal='rgb', pontos=((0, 0), (1, 1))):
    """curva de tom por canal: pontos (entrada, saída), interpolação linear (monótona quando os pontos são)."""
    xs, ys = zip(*sorted(pontos))
    y = x.copy()
    idx = {'r': [0], 'g': [1], 'b': [2], 'rgb': [0, 1, 2]}[canal]
    for i in idx:
        y[..., i] = np.interp(x[..., i], xs, ys)
    return y


def p_matriz_cor(x, m=((1, 0, 0), (0, 1, 0), (0, 0, 1)), b=(0, 0, 0)):
    """mistura de canais: saída = M · cor + b (sépia, frio, quente, troca de canais)."""
    return x @ np.asarray(m, np.float32).T + np.asarray(b, np.float32)


def p_saturacao(x, k=1.0):
    """k=0 cinza, k=1 igual, k>1 mais viva (em torno da luminância)."""
    l = _lum(x)[..., None]
    return l + (x - l) * k


def p_cinza(x):
    """luminância nos três canais (BT.601)."""
    return np.repeat(_lum(x)[..., None], 3, -1)


def p_inverter(x):
    return 1.0 - x


def p_desfoque(x, raio=1.0):
    """gaussiano separável (raio = sigma em pixels)."""
    return _conv_sep(x, _gauss(raio)[:, None].ravel()) if x.ndim == 2 else np.stack([_conv_sep(x[..., c], _gauss(raio)) for c in range(3)], -1)


def p_nitidez(x, forca=0.5, raio=1.0):
    """máscara de nitidez: x + força·(x − desfocado)."""
    return x + forca * (x - p_desfoque(x, raio))


def p_vinheta(x, forca=0.3, raio=0.75):
    """escurece as bordas: fator 1 − força·(d/raio)^2 fora do centro (d = distância normalizada ao centro)."""
    h, w = x.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - (h - 1) / 2) / (h / 2)) ** 2) / math.sqrt(2)
    f = 1 - forca * np.clip(d / max(1e-3, raio), 0, 1.5) ** 2
    return x * f[..., None]


def p_grao(x, forca=0.03, semente=7):
    """ruído de filme (gaussiano, mesmo nos 3 canais), semente fixa = efeito reproduzível."""
    r = np.random.default_rng(int(semente)).normal(0, 1, x.shape[:2]).astype(np.float32)
    return x + forca * r[..., None]


def p_posterizar(x, niveis=4):
    n = max(2, int(niveis))
    return np.round(x * (n - 1)) / (n - 1)


def _hsv(x):
    mx, mn = x.max(-1), x.min(-1)
    d = mx - mn + 1e-8
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
    s = np.where(mx > 1e-8, (mx - mn) / (mx + 1e-8), 0)
    return h % 1.0, s, mx


def _rgb(h, s, v):
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    tab = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]
    res = np.zeros(h.shape + (3,), np.float32)
    for k, (a, b, c) in enumerate(tab):
        m = i == k
        res[m] = np.stack([a[m], b[m], c[m]], -1)
    return res


def p_matiz_seletivo(x, setores=None):
    """por faixa de matiz (6 setores: vermelho, amarelo, verde, ciano, azul, magenta): desloca o matiz, multiplica saturação e brilho.
    setores = {indice: [desloc_matiz, fator_sat, fator_brilho]}; entre setores a mudança é suave (interpolada)."""
    if not setores:
        return x
    h, s, v = _hsv(x)
    tab = np.array([setores.get(str(k), setores.get(k, [0, 1, 1])) for k in range(6)], np.float32)
    pos = h * 6
    i0 = np.floor(pos).astype(int) % 6
    i1 = (i0 + 1) % 6
    w = (pos - np.floor(pos))[..., None]
    # peso pelo centro do setor: o setor k é centrado em k/6
    p = tab[i0] * (1 - w) + tab[i1] * w
    peso = s[..., None]                      # cor sem saturação (cinza) não tem matiz para mudar
    dh = p[..., 0] * peso[..., 0]
    fs = 1 + (p[..., 1] - 1) * peso[..., 0]
    fv = 1 + (p[..., 2] - 1) * peso[..., 0]
    return _rgb((h + dh) % 1.0, np.clip(s * fs, 0, 1), np.clip(v * fv, 0, 1))


def p_regras_de_cor(x, pontos=None, n=5):
    """regras locais de cor: n³ pontos da caixa de cores; cada ponto é uma regra 'cor perto de P ganha o deslocamento D'
    (entre pontos vizinhos, mistura proporcional à distância = interpolação trilinear). pontos = lista n³ de [dr, dg, db] (ordem r,g,b
    com r variando mais rápido)."""
    if not pontos:
        return x
    from scipy.ndimage import map_coordinates
    D = np.asarray(pontos, np.float32).reshape(n, n, n, 3)      # índice [b][g][r]
    c = np.clip(x.reshape(-1, 3), 0, 1) * (n - 1)
    coords = [c[:, 2], c[:, 1], c[:, 0]]
    d = np.stack([map_coordinates(D[..., k], coords, order=1, mode='nearest') for k in range(3)], -1)
    return x + d.reshape(x.shape)


def p_espelhar(x):
    return x[:, ::-1]


def p_girar(x, quartos=1):
    return np.rot90(x, -int(quartos))


PULSOS = {
    'brilho': (p_brilho, ['luz'], 'imagem com pixels'),
    'contraste': (p_contraste, ['luz', 'contraste'], 'imagem com pixels'),
    'gama': (p_gama, ['luz', 'tom'], 'imagem com pixels'),
    'curva': (p_curva, ['tom', 'cor'], 'imagem com pixels'),
    'matriz_cor': (p_matriz_cor, ['cor'], 'imagem com 3 canais'),
    'saturacao': (p_saturacao, ['cor'], 'imagem colorida (em imagem cinza não muda nada)'),
    'cinza': (p_cinza, ['cor'], 'imagem com 3 canais'),
    'inverter': (p_inverter, ['cor', 'luz'], 'imagem com pixels'),
    'desfoque': (p_desfoque, ['nitidez'], 'imagem maior que o raio'),
    'nitidez': (p_nitidez, ['nitidez'], 'imagem maior que o raio'),
    'vinheta': (p_vinheta, ['luz', 'moldura'], 'imagem com pixels'),
    'grao': (p_grao, ['textura'], 'imagem com pixels'),
    'posterizar': (p_posterizar, ['cor', 'estilo'], 'imagem com pixels'),
    'matiz_seletivo': (p_matiz_seletivo, ['cor', 'estilo'], 'imagem colorida'),
    'regras_de_cor': (p_regras_de_cor, ['cor', 'tom', 'estilo'], 'imagem com 3 canais'),
    'espelhar': (p_espelhar, ['geometria'], 'imagem com pixels'),
    'girar': (p_girar, ['geometria'], 'imagem com pixels'),
}


def pode_aplicar(nome, x):
    """Pré-condições (regra básica: 'dá para aplicar este filtro nesta imagem?'). Volta (sim/não, motivo)."""
    x = _f32(x)
    if x.size == 0 or float(x.std()) < 1e-4:
        return False, 'a imagem está vazia (uma cor só): não há o que filtrar'
    if nome == 'saturacao':
        cor = float(np.abs(x - _lum(x)[..., None]).mean())
        if cor < 1e-3:
            return False, 'a imagem já é cinza: saturação não muda nada'
    if nome in ('desfoque', 'nitidez') and min(x.shape[:2]) < 8:
        return False, 'imagem pequena demais para desfocar/afiar'
    if nome == 'cinza' and float(np.abs(x - _lum(x)[..., None]).mean()) < 1e-3:
        return False, 'a imagem já está em tons de cinza'
    return True, 'ok'


def aplicar_receita(img, receita):
    """receita = [{'pulso': nome, 'params': {...}}, ...] em ordem. Volta imagem uint8 e o rastro (o que cada pulso fez)."""
    x = _f32(img)
    rastro = []
    for passo in receita:
        fn = PULSOS[passo['pulso']][0]
        antes = float(x.mean())
        x = np.clip(fn(x, **(passo.get('params') or {})), 0, 1)
        rastro.append({'pulso': passo['pulso'], 'media_antes': round(antes, 4), 'media_depois': round(float(x.mean()), 4)})
    return _u8(x), rastro


def psnr(a, b):
    a, b = _f32(a), _f32(b)
    if a.shape != b.shape:
        return 0.0
    mse = float(((a - b) ** 2).mean())
    return 99.0 if mse <= 1e-12 else 10 * math.log10(1.0 / mse)


# ------------------------------------------------------------------ verdades: prova de cada pulso básico e filtros-base exatos
PROVA_PARAMS = {
    'brilho': {'d': 0.1}, 'contraste': {'k': 1.3}, 'gama': {'g': 0.8}, 'curva': {'canal': 'rgb', 'pontos': [(0, 0.05), (0.5, 0.6), (1, 0.95)]},
    'matriz_cor': {'m': [[0.393, 0.769, 0.189], [0.349, 0.686, 0.168], [0.272, 0.534, 0.131]]}, 'saturacao': {'k': 0.5}, 'cinza': {},
    'inverter': {}, 'desfoque': {'raio': 1.5}, 'nitidez': {'forca': 0.8, 'raio': 1.0}, 'vinheta': {'forca': 0.4, 'raio': 0.8},
    'grao': {'forca': 0.03, 'semente': 7}, 'posterizar': {'niveis': 4}, 'matiz_seletivo': {'setores': {'0': [0.05, 1.2, 1.0]}},
    'regras_de_cor': {'pontos': [[0.02, 0.0, -0.02]] * 8, 'n': 2}, 'espelhar': {}, 'girar': {'quartos': 1},
}
SEPIA = [[0.393, 0.769, 0.189], [0.349, 0.686, 0.168], [0.272, 0.534, 0.131]]
FILTROS_BASE = {      # fórmulas exatas e conhecidas: viram verdades (ele usa e combina; não altera)
    'sépia': {'receita': [{'pulso': 'matriz_cor', 'params': {'m': SEPIA}}], 'etiquetas': ['cor', 'antigo', 'quente'],
              'o_que_faz': 'mistura os canais com a matriz sépia padrão (tom marrom de foto antiga)'},
    'preto e branco': {'receita': [{'pulso': 'cinza'}], 'etiquetas': ['cor', 'clássico'], 'o_que_faz': 'troca cada cor pela luminância (BT.601)'},
    'negativo': {'receita': [{'pulso': 'inverter'}], 'etiquetas': ['cor', 'luz'], 'o_que_faz': 'inverte cada canal (1 - valor)'},
    'espelho': {'receita': [{'pulso': 'espelhar'}], 'etiquetas': ['geometria'], 'o_que_faz': 'troca esquerda por direita'},
    'desfocado': {'receita': [{'pulso': 'desfoque', 'params': {'raio': 2.0}}], 'etiquetas': ['nitidez'], 'o_que_faz': 'desfoque gaussiano de raio 2'},
    'nítido': {'receita': [{'pulso': 'nitidez', 'params': {'forca': 0.8, 'raio': 1.0}}], 'etiquetas': ['nitidez'], 'o_que_faz': 'máscara de nitidez'},
    'pôster': {'receita': [{'pulso': 'posterizar', 'params': {'niveis': 4}}], 'etiquetas': ['cor', 'estilo'], 'o_que_faz': '4 níveis por canal'},
}


def imagem_prova():
    """imagem fixa (sem acaso) para provar que cada pulso continua fazendo exatamente o que faz."""
    yy, xx = np.mgrid[0:32, 0:32] / 31.0
    a = np.stack([xx, yy, (xx + yy) / 2], -1)
    a[8:16, 8:16] = (0.9, 0.2, 0.1)
    a[18:26, 18:26] = (0.1, 0.4, 0.9)
    return (a * 255 + 0.5).astype(np.uint8)


def prova_pulso(nome):
    import hashlib
    out, _ = aplicar_receita(imagem_prova(), [{'pulso': nome, 'params': PROVA_PARAMS.get(nome, {})}])
    return hashlib.sha256(out.tobytes()).hexdigest()
