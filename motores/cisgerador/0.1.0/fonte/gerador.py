# -*- coding: utf-8 -*-
"""
Gerador: transforma a análise (analisador.py) num site HTML/CSS/JS.

Modos de reconstrução
  fiel      : fundo extraído + recortes exatos da imagem; botões/esferas viram elementos reais clicáveis
  misto     : fundo + recortes para esferas/ícones; botões e campos recriados em CSS com o texto lido
  recriado  : tudo em CSS/HTML (painéis, textos, botões, esferas em gradiente); só ícones ficam recortados
Bases visuais: css (puro), tailwind, bootstrap
Animação: css, gsap, nenhuma   | extras: entrada 3D, fundo 3D (Three.js)
"""
import os, json, math, html, shutil, time
import numpy as np
import cv2
from analisador import escrever_imagem, cor_media
import vetorizador as VZ
import esfera_v3 as E3
import layout as LAYOUT
from interface_modern import tipo_input
from estilos_dom import estilo as estilo_dom

MAX_ASSET = 2400

CDN = dict(
    tailwind='<script src="https://cdn.tailwindcss.com/3.4.16"></script>',
    bootstrap_css='<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css">',
    bootstrap_js='<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>',
    gsap='<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>',
    three='<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>',
)

# esfera a partir deste raio (fração da largura) usa o motor V4 (malha 3D + luz do símbolo + calibração);
# antes era 0,05 e as esferas do catálogo (0,03–0,05) perdiam o ícone de dentro
R_V4 = 0.03
Z = dict(painel=3, info=3, area=3, cartao=4, texto=5, particula=5, trajetoria=2, orbita=2, esfera=6, seta=7, botao_icone=8, campo=8, botao=9)

OPCOES_PADRAO = dict(modo="misto", base="css", animacao="css", entrada3d=True, fundo3d=False,
                     extrair_fundo=True, texto_selecionavel=True, relampagos=False, titulo="Site gerado da imagem")   # (17/11) raio só quando você marca nuvem



def _copia_2x(rec, alfa):
    """(17/11) cópia exata em 2×: cor por repetição de pixel (no tamanho 1:1 o navegador mostra os pixels da imagem sem
    borrar), alpha (borda suave) ampliado suave. Antes era tudo Lanczos e o botão saía menos nítido que na imagem."""
    cor = cv2.resize(rec, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    a = cv2.resize(np.asarray(alfa, np.float32), (cor.shape[1], cor.shape[0]), interpolation=cv2.INTER_LINEAR)
    return np.dstack([cor, np.clip(a, 0, 255).astype(np.uint8)])

def rgb(c, a=None):
    c = [int(max(0, min(255, v))) for v in (c or [200, 200, 200])]
    return "rgb(%d %d %d)" % tuple(c) if a is None else "rgb(%d %d %d / %.2f)" % (c[0], c[1], c[2], a)


def clarear(c, f):
    return [int(v + (255 - v) * f) for v in c]


def escurecer(c, f):
    return [int(v * (1 - f)) for v in c]


def esc(t):
    return html.escape(t or "", quote=True)


# ------------------------------------------------------------------ recortes com transparência
def _cor_esfera(img, cx, cy, r):
    """(11/11) cor principal da esfera (a parte mais viva do disco) em #rrggbb: usada na troca de cor e na linha de luz."""
    H, W = img.shape[:2]
    x0, x1, y0, y1 = int(max(0, cx - r)), int(min(W, cx + r + 1)), int(max(0, cy - r)), int(min(H, cy + r + 1))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return "#ffffff"
    p = img[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    m = (np.hypot(xx - cx, yy - cy) <= max(1.0, r * 0.85)).reshape(-1)
    p = p[m] if m.sum() >= 4 else p
    mx, mn = p.max(axis=1), p.min(axis=1)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    pe = sat * mx
    k = pe >= np.percentile(pe, 70)
    c = p[k].mean(axis=0) if k.sum() else p.mean(axis=0)
    c = c * (235.0 / max(1.0, float(c.max())))      # cor cheia (a luz da esfera, não o tom escuro da borda)
    return "#%02x%02x%02x" % (int(c[2]), int(c[1]), int(c[0]))


def _sprite(img, forma, pad_px, vb, escuro):
    """forma: máscara 0/1 do objeto no recorte. Brilho (glow) ao redor vira transparência suave."""
    forma = (forma > 0).astype(np.uint8)
    d = cv2.distanceTransform(1 - forma, cv2.DIST_L2, 3)
    a_in = np.clip(1.0 - d / 1.8, 0, 1)
    alpha = a_in
    if escuro:
        V = img.max(axis=2).astype(np.float32)
        glow = np.clip((V - vb) / max(1.0, 255.0 - vb) * 1.7, 0, 1) * np.clip(1.0 - d / max(1.0, pad_px), 0, 1)
        alpha = np.maximum(a_in, glow)
    out = np.dstack([img, (alpha * 255).astype(np.uint8)])
    return out


ARQ_RECORTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aprendizado", "recorte_esfera.json")


def _nivel_recorte_aprendido():
    """Nível de precisão do recorte de esfera que o Douglas aprovou por último (botão "ainda não ficou bom")."""
    try:
        return int(json.load(open(ARQ_RECORTE, encoding="utf-8")).get("nivel") or 0)
    except Exception:
        return 0


def aprender_nivel_recorte(nivel, info=None):
    try:
        d = json.load(open(ARQ_RECORTE, encoding="utf-8")) if os.path.exists(ARQ_RECORTE) else {}
    except Exception:
        d = {}
    d["nivel"] = int(nivel)
    h = d.setdefault("historico", [])
    h.append(dict(nivel=int(nivel), info=info or {}, quando=time.strftime("%Y-%m-%d %H:%M")))
    d["historico"] = h[-200:]
    os.makedirs(os.path.dirname(ARQ_RECORTE), exist_ok=True)
    with open(ARQ_RECORTE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(ARQ_RECORTE + ".tmp", ARQ_RECORTE)


def _por_anel(d, passos, *valores):
    """Agrupa os pixels por anel [p, p+1) (passos de 1 px a partir de passos[0]). Devolve, para cada anel, os valores
    (se um array) ou uma tupla com os valores de cada array. Mesmo resultado que (d >= p) & (d < p + 1), bem mais rápido."""
    n = len(passos)
    if not n:
        return []
    p0 = passos[0]
    # mesmo critério das máscaras: d >= p_ e d < p_ + 1 (com p_ = p0 + i) → i = floor(d - p0)
    k = np.floor(d - p0).astype(np.int64)
    sel = (k >= 0) & (k < n)
    # cuidado com a ponta de ponto flutuante: confere d >= p0 + k
    kk = k[sel]
    ordem = np.argsort(kk, kind="stable")
    ks = kk[ordem]
    lim = np.searchsorted(ks, np.arange(n + 1))
    vs = [v[sel][ordem] for v in valores]
    if len(vs) == 1:
        return [vs[0][lim[i]:lim[i + 1]] for i in range(n)]
    return [tuple(v[lim[i]:lim[i + 1]] for v in vs) for i in range(n)]


def raio_do_halo(img, cx, cy, r, ate=3.2):
    """Até onde vai a luz da esfera em volta (mediana por anel: linhas e estrelas não contam). px da própria imagem."""
    H, W = img.shape[:2]
    jan = int(r * (ate + 0.8)) + 3
    x0, y0, x1, y1 = max(0, int(cx - jan)), max(0, int(cy - jan)), min(W, int(cx + jan) + 1), min(H, int(cy + jan) + 1)
    V = img[y0:y1, x0:x1].max(axis=2).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    longe = (d >= ate * r) & (d < (ate + 0.6) * r)
    if longe.sum() < 10:
        return r * 1.35, None, None
    bg = float(np.median(V[longe]))
    passos = np.arange(r, ate * r, 1.0)
    # (12/11) mediana por anel numa passada só (antes: uma máscara da janela inteira por anel = lento)
    med = np.array([np.median(g) if len(g) >= 4 else bg for g in _por_anel(d, passos, V)]) if len(passos) else np.array([])
    pico = max(bg + 1.0, float(med[:3].max()) if len(med) else bg + 1)
    fim = r * 1.15
    for p_, m_ in zip(passos, med):
        if m_ - bg < 0.12 * (pico - bg):
            fim = max(fim, p_); break
    else:
        fim = ate * r
    return float(min(fim, ate * r)), bg, pico


def sprite_esfera(img, cx, cy, r, nivel=0):
    """(11/10 21:25, Douglas) recorte de esfera que vai andar: SÓ a esfera + a luz redonda dela.
    A luz em volta vem da MEDIANA por anel (cor e alfa), então órbitas, o fio que desce e estrelas vizinhas NÃO vão
    junto (antes o alfa vinha do brilho de cada pixel e levava as linhas: "linha para baixo", "área muito maior").
    nivel (botão "ainda não ficou bom"): 1 = borda do disco medida no gradiente; 2 = halo mais curto e borda mais justa."""
    H, W = img.shape[:2]
    rh, bg, pico = raio_do_halo(img, cx, cy, r)
    if nivel >= 2:
        rh = r + (rh - r) * 0.6
    rd = r * 1.02
    if nivel >= 1:      # borda real do disco: onde o brilho médio do anel cai mais rápido perto de r
        try:
            jan = int(r * 1.6) + 2
            x0, y0 = max(0, int(cx - jan)), max(0, int(cy - jan))
            V = img[y0:int(cy + jan) + 1, x0:int(cx + jan) + 1].max(axis=2).astype(np.float32)
            yy, xx = np.mgrid[y0:y0 + V.shape[0], x0:x0 + V.shape[1]]
            d = np.hypot(xx - cx, yy - cy)
            ps = np.arange(r * 0.8, r * 1.3, 0.5)
            m = np.array([np.median(V[(d >= p_) & (d < p_ + 0.7)]) for p_ in ps])
            g = np.diff(m)
            rd = float(ps[int(np.argmin(g)) + 1]) + 0.5
        except Exception:
            pass
    pad = int(math.ceil(rh + 2))
    x0, y0, x1, y1 = max(0, int(cx - pad)), max(0, int(cy - pad)), min(W, int(cx + pad) + 1), min(H, int(cy + pad) + 1)
    rec = img[y0:y1, x0:x1].astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    a_in = np.clip((rd - d) / 1.2 + 0.5, 0, 1)
    cor = rec.copy()
    alfa_h = np.zeros(d.shape, np.float32)
    if bg is not None and rh > rd + 1:
        V = rec.max(axis=2)
        passos = np.arange(math.floor(rd), math.ceil(rh) + 1, 1.0)
        cores, alf = [], []
        for rc, vv in _por_anel(d, passos, rec.reshape(d.shape + (3,)), V):
            if len(vv) < 4:
                cores.append(cores[-1] if cores else np.zeros(3, np.float32)); alf.append(0.0); continue
            cores.append(np.median(rc, axis=0))
            alf.append(float(np.clip((np.median(vv) - bg) / max(1.0, 255.0 - bg) * 1.7, 0, 1)))
        cores = np.array(cores, np.float32); alf = np.array(alf, np.float32)
        alf *= np.clip(1 - (passos - rd) / max(1.0, rh - rd), 0, 1) ** 0.8     # some até o fim do halo
        idx = np.clip(d - passos[0], 0, len(passos) - 1)
        i0 = np.floor(idx).astype(int); i1 = np.minimum(i0 + 1, len(passos) - 1); t = idx - i0
        alfa_h = alf[i0] * (1 - t) + alf[i1] * t
        cor_h = cores[i0] * (1 - t[..., None]) + cores[i1] * t[..., None]
        fora = (d > rd)[..., None]
        cor = np.where(fora, cor_h, cor)
    alfa = np.maximum(a_in, alfa_h * (d > rd - 1))
    out = np.dstack([np.clip(cor, 0, 255).astype(np.uint8), (alfa * 255).astype(np.uint8)])
    return out, [x0, y0, x1 - x0, y1 - y0], dict(halo=round(rh / r, 2), disco=round(rd / r, 3), nivel=nivel)


def esfera_limpa(img, cx, cy, r, bbo, inf, escala=4):
    """(11/11 22:30, Douglas: "ela é uma esfera, não um recorte de papel") esfera que ANDA: em vez de recortar a
    imagem (que levava o fundo escuro e pedaços de linha junto), desenha uma esfera 3D limpa com as cores dela:
    corpo com luz e sombra, borda brilhante (fresnel), reflexo e um brilho em volta só de LUZ (nada escuro)."""
    rd = float(inf.get("disco") or 1.0) * r
    rh = max(rd * 1.25, float(inf.get("halo") or 1.6) * r)
    H, W = img.shape[:2]
    x0_, x1_, y0_, y1_ = int(max(0, cx - rd)), int(min(W, cx + rd + 1)), int(max(0, cy - rd)), int(min(H, cy + rd + 1))
    p = img[y0_:y1_, x0_:x1_].reshape(-1, 3).astype(np.float32)
    yy, xx = np.mgrid[y0_:y1_, x0_:x1_]
    m = (np.hypot(xx - cx, yy - cy) <= max(1.0, rd * 0.95)).reshape(-1)
    p = p[m] if m.sum() >= 4 else p
    mx, mn = p.max(axis=1), p.min(axis=1)
    pe = (mx - mn) / np.maximum(mx, 1.0) * mx
    L = p[pe >= np.percentile(pe, 70)].mean(axis=0) if len(p) else np.array([255, 200, 120], np.float32)
    L = L * (245.0 / max(1.0, float(L.max())))                                  # cor da luz (BGR)
    D = L * 0.22
    S = float(escala)
    w, h = int(round(bbo[2] * S)), int(round(bbo[3] * S))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    X = (xx + 0.5) / S + bbo[0] - cx
    Y = (yy + 0.5) / S + bbo[1] - cy
    d = np.hypot(X, Y)
    nd = np.clip(d / max(rd, 0.5), 0, 1)
    z = np.sqrt(np.clip(1 - nd * nd, 0, 1))
    nx, ny = X / max(rd, 0.5), Y / max(rd, 0.5)
    l = np.array([-0.45, -0.55, 0.70]); l /= np.linalg.norm(l)
    lam = np.clip(nx * l[0] + ny * l[1] + z * l[2], 0, 1)
    hv = l + np.array([0, 0, 1.0]); hv /= np.linalg.norm(hv)
    spec = np.clip(nx * hv[0] + ny * hv[1] + z * hv[2], 0, 1) ** 38
    fres = (1 - z) ** 2.2
    corpo = D + (L - D) * (0.30 + 0.70 * lam)[..., None]
    corpo += (L * 1.1 + 45) * (fres * 0.85)[..., None]
    corpo += L * (0.22 * z ** 3)[..., None]
    corpo += 255 * (spec * 0.85)[..., None]
    a_in = np.clip((rd - d) * S / 1.5 + 0.5, 0, 1)
    fora = np.clip((d - rd) / max(0.5, rh - rd), 0, 1)
    g = np.exp(-fora * 3.2) * (1 - fora) ** 1.5 * 0.62 * (d > rd - 1.0 / S)
    cor_g = L * 0.8 + 50
    alfa = a_in + g * (1 - a_in)
    cor = (corpo * a_in[..., None] + cor_g * (g * (1 - a_in))[..., None]) / np.maximum(alfa, 1e-4)[..., None]
    return np.dstack([np.clip(cor, 0, 255).astype(np.uint8), (np.clip(alfa, 0, 1) * 255).astype(np.uint8)])


def _recorte(img, b, pad):
    H, W = img.shape[:2]
    x0 = int(max(0, math.floor(b[0] - pad))); y0 = int(max(0, math.floor(b[1] - pad)))
    x1 = int(min(W, math.ceil(b[0] + b[2] + pad))); y1 = int(min(H, math.ceil(b[1] + b[3] + pad)))
    return x0, y0, x1, y1


def _forma_retangulo(h, w, bx, by, bw, bh, raio):
    m = np.zeros((h, w), np.uint8)
    r = int(max(0, min(raio, bw / 2, bh / 2)))
    x0, y0, x1, y1 = int(bx), int(by), int(bx + bw), int(by + bh)
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 1, -1)
    cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 1, -1)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        if r > 0:
            cv2.circle(m, (cx, cy), r, 1, -1)
    return m


def ajustar_forma_botao(rec, bx, by, bw, bh, raio=None):
    """(13/11, Douglas) A FORMA de verdade do botão dentro da marcação (que pode pegar ou não a bordinha):
    cada lado anda até a borda mais forte perto dele e o raio do canto é medido nos 4 cantos (não chuta pílula/círculo).
    Devolve (bx, by, bw, bh, raio, confiança 0..1) em pixels do recorte."""
    H_, W_ = rec.shape[:2]
    if H_ < 8 or W_ < 8 or bw < 6 or bh < 6:
        return bx, by, bw, bh, raio or 0.0, 0.0
    L = cv2.GaussianBlur(cv2.cvtColor(rec, cv2.COLOR_BGR2LAB).astype(np.float32), (0, 0), 1.0)
    gx = sum(cv2.Sobel(L[..., c], cv2.CV_32F, 1, 0, ksize=3) ** 2 for c in range(3)) ** 0.5
    gy = sum(cv2.Sobel(L[..., c], cv2.CV_32F, 0, 1, ksize=3) ** 2 for c in range(3)) ** 0.5
    g = np.sqrt(gx * gx + gy * gy)
    lado = min(bw, bh)
    alcance = max(2, int(round(0.14 * lado)))

    def melhor(fixo_eixo, pos0, a, b, horizontal):
        best, bp = -1.0, pos0
        for d in range(-alcance, alcance + 1):
            p_ = int(round(pos0 + d))
            if horizontal:
                if not 0 <= p_ < H_:
                    continue
                v = float(gy[p_, max(0, int(a)):min(W_, int(b))].mean()) if int(b) > int(a) else 0
            else:
                if not 0 <= p_ < W_:
                    continue
                v = float(gx[max(0, int(a)):min(H_, int(b)), p_].mean()) if int(b) > int(a) else 0
            v *= 1.0 - 0.15 * abs(d) / alcance        # perto da marcação ganha um pouco no empate
            if v > best:
                best, bp = v, p_
        return bp, best

    x0, y0, x1, y1 = bx, by, bx + bw, by + bh
    m = 0.3
    yt, st = melhor(0, y0, x0 + m * bw, x1 - m * bw, True)
    yb, sb = melhor(0, y1, x0 + m * bw, x1 - m * bw, True)
    xl, sl = melhor(0, x0, y0 + m * bh, y1 - m * bh, False)
    xr, sr = melhor(0, x1, y0 + m * bh, y1 - m * bh, False)
    if yb - yt < 0.6 * bh or xr - xl < 0.6 * bw:
        yt, yb, xl, xr = y0, y1, x0, x1
    nw, nh = xr - xl, yb - yt
    base = float(np.median(g)) + 1e-3
    # raio: o que acende mais borda nos 4 arcos
    melhor_r, melhor_v = raio if raio is not None else 0.2 * min(nw, nh), -1.0
    for f in np.linspace(0.04, 0.5, 24):
        r = f * min(nw, nh)
        vals = []
        for cx, cy, a0 in ((xl + r, yt + r, 180), (xr - r, yt + r, 270), (xr - r, yb - r, 0), (xl + r, yb - r, 90)):
            for t in np.linspace(a0 + 12, a0 + 78, 7):
                px_ = int(round(cx + r * math.cos(math.radians(t)))); py_ = int(round(cy + r * math.sin(math.radians(t))))
                if 0 <= px_ < W_ and 0 <= py_ < H_:
                    vals.append(g[py_, px_])
        v = float(np.mean(vals)) if vals else 0.0
        if v > melhor_v:
            melhor_v, melhor_r = v, r
    conf = float(np.clip((min(st, sb, sl, sr) / base - 1.5) / 4.0, 0, 1)) * float(np.clip((melhor_v / base - 1.2) / 3.0, 0, 1))
    return float(xl), float(yt), float(nw), float(nh), float(melhor_r), round(conf, 3)


# ------------------------------------------------------------------ fundo (extração)
def preencher_piramide(img, buraco):
    """Preenche o buraco 'puxando' as cores de fora por uma pirâmide (push-pull): sem riscos radiais."""
    peso = (~buraco).astype(np.float32)
    cor = img.astype(np.float32) * peso[:, :, None]
    niveis = []
    c, p = cor, peso
    while min(p.shape) > 4:
        niveis.append((c, p))
        c = cv2.pyrDown(c)
        p = cv2.pyrDown(p)
    niveis.append((c, p))
    # do menor para o maior: onde falta peso, usa o nível de baixo
    c_ac, p_ac = niveis[-1]
    est = c_ac / np.maximum(p_ac[:, :, None], 1e-4)
    for c, p in reversed(niveis[:-1]):
        est = cv2.pyrUp(est, dstsize=(c.shape[1], c.shape[0]))
        w = np.clip(p * 4, 0, 1)[:, :, None]
        est = (c / np.maximum(p[:, :, None], 1e-4)) * w + est * (1 - w)
    est = np.clip(est, 0, 255).astype(np.uint8)
    # devolve um pouco da textura (grão) da imagem para não ficar liso demais
    ruido = img.astype(np.float32) - cv2.GaussianBlur(img, (0, 0), 2).astype(np.float32)
    ruido = cv2.blur(np.abs(ruido).mean(axis=2) * peso, (41, 41)) / np.maximum(cv2.blur(peso, (41, 41)), 0.05)
    grao = np.random.default_rng(7).normal(0, 1, img.shape[:2]).astype(np.float32) * np.clip(ruido, 0, 12) * 0.2
    est = np.clip(est.astype(np.float32) + grao[:, :, None], 0, 255).astype(np.uint8)
    return np.where(buraco[:, :, None], est, img)


def extrair_fundo(img, mascara):
    """Remove os objetos marcados na máscara e preenche com o que há em volta (inpaint OpenCV)."""
    if mascara.max() == 0:
        return img.copy()
    H, W = img.shape[:2]
    f = min(1.0, 2000.0 / max(H, W))      # resolução cheia: o remendo não fica pixelado
    sm = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
    ms = cv2.resize(mascara, (sm.shape[1], sm.shape[0]), interpolation=cv2.INTER_NEAREST) if f < 1 else mascara
    ms = cv2.dilate(ms, np.ones((3, 3), np.uint8), 2)
    pint = preencher_piramide(sm, ms > 0)
    grande = cv2.resize(pint, (W, H), interpolation=cv2.INTER_CUBIC) if f < 1 else pint
    m = cv2.GaussianBlur((mascara > 0).astype(np.float32), (0, 0), 2.5)
    m = np.clip(m * 1.6, 0, 1)[:, :, None]
    return (img.astype(np.float32) * (1 - m) + grande.astype(np.float32) * m).astype(np.uint8)


def estilo_medido(img, b, raio, texto_caixa, cor_texto, W, fs, info=False):
    """CSS do botão/área medido da imagem: borda neon, brilho externo, gradiente do miolo, brilho interno, texto."""
    md = VZ.medir_caixa(img, b, raio, texto_caixa)
    cb = md["cor_borda"]
    esp = max(1.0, 0.045 * b[3]) / W * 100
    g = max(md["raio_glow"], 0.25 * b[3]) / W * 100
    fg = md["forca_glow"]
    faixas = md["faixas"] or [(0.5, [20, 20, 40])]
    # miolo = cor do centro (vidro escuro) + reflexo claro em cima; o neon de dentro vem do brilho interno
    meio = [c for o, c in faixas if 0.3 <= o <= 0.7] or [faixas[len(faixas) // 2][1]]
    base = [int(np.median([c[k] for c in meio]) * 0.62) for k in range(3)]
    topo, fundo = faixas[0][1], faixas[-1][1]
    grad = ("linear-gradient(180deg,rgb(255 255 255 / .10),rgb(255 255 255 / 0) 45%%),"
            "linear-gradient(180deg,%s,%s 50%%,%s)") % (rgb(topo, 0.8), rgb(base, 0.8), rgb(fundo, 0.8))
    cor_neon = md.get("cor_neon") or cb
    hb = b[3] / W * 100
    sombras = ["0 0 %.3fcqw %s" % (hb * 0.12, rgb(cor_neon, 1)),
               "0 0 %.3fcqw %s" % (max(g, hb * 0.5) * 1.0, rgb(cor_neon, 0.75)),
               "inset 0 0 %.3fcqw %s" % (hb * 0.12, rgb(cor_neon, 1)),
               "inset 0 0 %.3fcqw %s" % (hb * 0.32, rgb(cor_neon, 0.8)),
               "inset 0 0 %.3fcqw %s" % (hb * 0.65, rgb(cor_neon, min(0.6, 0.3 + md["brilho_interno"])))]
    ct = cor_texto or [255, 255, 255]
    if sum(ct) < sum(base) + 120:        # texto mais escuro que o fundo do botão foi leitura errada da cor
        ct = [255, 255, 255]
    # letra do botão: altura medida, mas presa entre 28% e 36% da altura do botão (o OCR varia)
    fs = b[3] / W * 100 * 0.33
    return ("--c:%s;--t:%s;--fs:%.3fcqw;border-radius:%.3fcqw;background:%s;border:max(1px,%.3fcqw) solid %s;"
            "box-shadow:%s;--sombra:%s") % (
        rgb(cb), rgb(ct), fs, raio / W * 100, grad, esp, rgb(cb), ",".join(sombras) or "none", ",".join(sombras) or "none")


def mascara_nuvens(img, els, auto=True):
    """Onde há nuvem: regiões claras, de cor suave e grandes (sem os objetos da interface) + áreas marcadas à mão."""
    H, W = img.shape[:2]
    m = np.zeros((H, W), np.uint8)
    if auto:
        f = 480.0 / max(H, W)
        sm = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
        Hh, S, V = hsv[:, :, 0].astype(int), hsv[:, :, 1], hsv[:, :, 2]
        # rosa/roxo/laranja/branco suaves (nuvem), não o azul-escuro do espaço
        cor_ok = (Hh >= 125) | (Hh <= 25)
        base = ((V > 110) & (S < 235) & cor_ok).astype(np.uint8) * 255
        # nuvem é textura macia: pouca borda forte por área
        borda = cv2.Canny(cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY), 80, 160)
        dens = cv2.blur((borda > 0).astype(np.float32), (9, 9))
        base[dens > 0.35] = 0
        base = cv2.morphologyEx(base, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        base = cv2.morphologyEx(base, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        for el in els:     # tira a interface (botões, painéis, textos, esferas)
            if el["tipo"] in ("nuvem", "particula", "trajetoria", "orbita"):
                continue
            x, y, w, h = el["caixa"]
            cv2.rectangle(base, (int(x * sm.shape[1]) - 4, int(y * sm.shape[0]) - 4),
                          (int((x + w) * sm.shape[1]) + 4, int((y + h) * sm.shape[0]) + 4), 0, -1)
            if el["tipo"] == "esfera" and el.get("cx") is not None:
                # (10/11, Douglas: "aplicou efeito de raio na esfera branca") o brilho e os raios em volta de uma
                # esfera não são nuvem
                cv2.circle(base, (int(el["cx"] * sm.shape[1]), int(el["cy"] * sm.shape[0])), int(el.get("r", 0) * sm.shape[1] * 1.9), 0, -1)
        n, lab, st, _ = cv2.connectedComponentsWithStats(base, 8)
        keep = np.zeros_like(base)
        for i in range(1, n):
            if st[i, 4] >= 0.006 * base.size:
                keep[lab == i] = 255
        m = cv2.resize(keep, (W, H), interpolation=cv2.INTER_LINEAR)
    for el in els:
        if el["tipo"] == "nuvem" and not el.get("ignorar"):
            x, y, w, h = el["caixa"]
            if len(el.get("contorno") or []) >= 3:      # nuvem com o formato achado (automática) ou desenhado
                cv2.fillPoly(m, [np.array([[int(a * W), int(b * H)] for a, b in el["contorno"]], np.int32)], 255)
            else:
                cv2.ellipse(m, (int((x + w / 2) * W), int((y + h / 2) * H)), (int(w * W / 2), int(h * H / 2)), 0, 0, 360, 255, -1)
    if m.max() == 0:
        return m
    k = int(max(3, 0.02 * max(H, W))) | 1
    return cv2.GaussianBlur(m, (k, k), 0)


# ------------------------------------------------------------------ geração

def _luz_do_planeta(sp, bbo, cx, cy, r, el, pasta, so_luzinhas=False):
    """Camada de luz do lado já iluminado do planeta (cores dele, mais fortes) + pontinhos de cidade no lado escuro."""
    h, w = sp.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx + bbo[0] - cx, yy + bbo[1] - cy) / max(1.0, r)
    disco = d < 0.98
    bgr = sp[..., :3]
    hsv = cv2.cvtColor(np.ascontiguousarray(bgr), cv2.COLOR_BGR2HSV).astype(np.float32)
    V = hsv[..., 2]
    if disco.sum() < 30:
        return ""
    v1, v2 = np.percentile(V[disco], 70), np.percentile(V[disco], 97)
    m = np.clip((V - v1) / max(1.0, v2 - v1), 0, 1) * disco
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(1.0, r * 0.06))
    out = ""
    if not so_luzinhas:
        luz = hsv.copy(); luz[..., 2] = np.clip(V * 1.35 + 18, 0, 255); luz[..., 1] = np.clip(hsv[..., 1] * 1.15, 0, 255)
        rgb = cv2.cvtColor(luz.astype(np.uint8), cv2.COLOR_HSV2BGR)
        a = np.clip(m * 255 * 0.95, 0, 255).astype(np.uint8)
        arq = "assets/luz_%s.png" % el["id"]
        escrever_imagem(os.path.join(pasta, arq), np.dstack([rgb, a]))
        out = '<img class="pl-luz" src="%s" alt="" aria-hidden="true" draggable="false">' % arq
    pf = el.get("pl_fx") or {}
    qt = pf.get("luzinhas") or ("poucas" if pf.get("civilizacao", True) and not so_luzinhas else "nenhuma")
    if qt != "nenhuma":
        # (17/11, doug) só onde o planeta APARECE (recorte com alpha: metade fora da imagem e o que está na frente ficam de fora)
        vis = disco & (d < 0.92)
        if sp.shape[2] == 4:
            vis &= sp[..., 3] > 160
        onde = pf.get("luzinhas_onde") or "escuro"
        escuro = vis & (V < np.percentile(V[vis], 55)) if onde == "escuro" and vis.sum() > 30 else vis
        ys, xs = np.where(escuro)
        if len(xs) > 20:
            rng = np.random.default_rng(abs(hash(el["id"])) % (2 ** 32))
            por = {"poucas": 7000.0, "medias": 2500.0, "muitas": 900.0}.get(qt, 2500.0)
            n_ = int(min(140, max(4, len(xs) / por)))
            for i in rng.choice(len(xs), size=min(len(xs), n_), replace=False):
                out += '<i class="pl-civ" style="left:%.2f%%;top:%.2f%%;--d:%.1fs;--a:%.1fs"></i>' % (
                    xs[i] / w * 100, ys[i] / h * 100, rng.uniform(3, 9), rng.uniform(0, 8))
    return out

def _tam(p):
    """tamanho de um arquivo; 0 para o que sumiu ou é link quebrado (ex.: trava do perfil do navegador no Mac/Linux)"""
    try:
        return os.path.getsize(p)
    except OSError:
        return 0


GIRAR_CSS = """
#cis-gire{position:fixed;inset:0;z-index:2147483000;display:none;flex-direction:column;align-items:center;justify-content:center;gap:18px;
  background:#0b0814f2;color:#fff;font:600 18px/1.4 system-ui,sans-serif;text-align:center;padding:24px}
#cis-gire .cg-ic{width:64px;height:100px;border:4px solid #fff;border-radius:12px;animation:cisGire 1.8s ease-in-out infinite}
@keyframes cisGire{0%,25%{transform:rotate(0)}60%,100%{transform:rotate(-90deg)}}
html.cis-movel.cis-empe.cis-gir-aviso #cis-gire{display:flex}
html.cis-movel.cis-empe.cis-gir-aviso body{overflow:hidden}
html.cis-movel.cis-empe.cis-gir-forcar body{position:fixed;top:0;left:100vw;width:100vh;height:100vw;transform:rotate(90deg);transform-origin:0 0;overflow:auto}
"""
GIRAR_JS = """<div id="cis-gire" aria-live="polite"><div class="cg-ic"></div><div>Gire seu celular para ver o site deitado</div></div>
<script>(function(){var m=%s,h=document.documentElement;h.classList.add('cis-gir-'+m);
var movel=/[?&]movel=1/.test(location.search)||matchMedia('(pointer:coarse)').matches||/Mobi|Android|iPhone|iPad|Tablet/i.test(navigator.userAgent);
if(movel)h.classList.add('cis-movel');
function ver(){h.classList.toggle('cis-empe',innerHeight>innerWidth);}ver();addEventListener('resize',ver);addEventListener('orientationchange',ver);
if(m==='forcar'&&movel){addEventListener('pointerdown',function f(){removeEventListener('pointerdown',f);try{var r=h.requestFullscreen&&h.requestFullscreen();
 if(r&&r.then)r.then(function(){if(screen.orientation&&screen.orientation.lock)screen.orientation.lock('landscape').catch(function(){});}).catch(function(){});}catch(e){}});}})();</script>
"""


def _tapa_clique(el, els):
    """(30/11) a caixa deste texto cobre algum item clicável (botão, ícone, cartão, campo) em 30% ou mais dele?"""
    x, y, w, h = [float(v) for v in el.get("caixa") or (0, 0, 0, 0)]
    for q in els:
        if q is el or q.get("ignorar") or q.get("tipo") not in ("botao", "botao_icone", "cartao", "campo", "esfera") or not q.get("caixa"):
            continue
        qx, qy, qw, qh = [float(v) for v in q["caixa"]]
        ix = max(0.0, min(x + w, qx + qw) - max(x, qx))
        iy = max(0.0, min(y + h, qy + qh) - max(y, qy))
        if ix * iy >= 0.3 * max(1e-9, qw * qh) or ix * iy >= 0.5 * max(1e-9, w * h):
            return True
    return False


def gerar_site(img_original, analise, pasta, opcoes=None):
    t0 = time.time()
    VZ._ID[0] = 0          # ids de filtros/gradientes começam do zero: gerar 2 vezes = mesmo site (teste de idempotência)
    cv2.setRNGSeed(20261109)   # k-means das cores dos ícones usa sorteio: semente fixa = mesmo resultado sempre
    np.random.seed(20261109)
    op = dict(OPCOES_PADRAO)
    op.update(opcoes or {})
    # (27/11, doug) SCANNER DO SITE: primeiro passo obrigatório, ANTES de qualquer efeito. Olha a página, acha o tipo do site
    # (fórmula de pontos), tira o efeito que a regra do tipo não deixa (com o motivo em "ignorado_por"), segue a receita do
    # tipo com orçamento e confere. Efeito posto pelo próprio doug fica. Desligar: opção "scanner": False (tipos_site.py).
    try:
        import tipos_site as _TS
        _TS.scanner_antes_dos_efeitos(img_original, analise, op, pasta)
    except Exception:
        import traceback; traceback.print_exc()
    # (01/12, catálogo rodada 2, Claude) CATÁLOGO NO SITE: os itens do catálogo das classes medidas e ligadas (catalogo.INFLUI) que
    # a análise não tinha viram elementos (origem "catalogo"): desenho da imagem com área de clique por cima, como qualquer
    # botão achado. Inclui as regras gerais tiradas das marcações do doug (cada palavra da fileira de menu é um botão, cada
    # foto da grade é link, fileira de desenhos e setas do carrossel são botões). Antes da família (o botão novo herda o efeito
    # dos irmãos). Desligar: opção "catalogo": False (o que o catálogo pôs numa geração anterior sai do mesmo jeito).
    try:
        import catalogo as _CAT
        if op.get("catalogo", True):
            _CAT.ligar_no_site(img_original, analise, os.path.basename(os.path.normpath(pasta)))
        else:
            _CAT.ligar_no_site(img_original, analise, influi=())
    except Exception:
        import traceback; traceback.print_exc()
    # (01/12, regra do doug) BOTÕES IGUAIS TÊM O MESMO EFEITO: família de repetidos do mesmo formato (fileira/coluna)
    # copia o efeito do que tem (o do doug primeiro) para os outros (familia_efeitos.py). Depois do scanner, para a regra
    # do tipo não tirar o efeito herdado. Desligar: opção "familia_efeito": False.
    if op.get("familia_efeito", True):
        try:
            import familia_efeitos as _FE
            _FE.unificar(analise)
        except Exception:
            import traceback; traceback.print_exc()
    # (17/11, doug) PESO do site (mostrador de RAM): médio/leve enxugam os efeitos para pesar menos na RAM
    if op.get("peso") == "medio":
        op.update(relampagos=False, entrada3d=False, fundo3d=False, cursor_fx="")
    elif op.get("peso") == "leve":
        op.update(relampagos=False, entrada3d=False, fundo3d=False, cursor_fx="", animacao="nenhuma")
    modo = op["modo"]
    os.makedirs(os.path.join(pasta, "assets"), exist_ok=True)
    # limpa assets antigos dos elementos
    for nome in os.listdir(os.path.join(pasta, "assets")):
        if nome.startswith("e") and nome.endswith(".png"):
            os.remove(os.path.join(pasta, "assets", nome))
    Ho, Wo = img_original.shape[:2]
    fa = min(1.0, MAX_ASSET / max(Ho, Wo))
    img = cv2.resize(img_original, None, fx=fa, fy=fa, interpolation=cv2.INTER_AREA) if fa < 1 else img_original
    H, W = img.shape[:2]
    escuro = analise.get("fundo_escuro", True)
    V = img.max(axis=2)
    vb = float(np.percentile(V, 40))
    els = [e for e in analise["elementos"] if not e.get("ignorar")]
    # (12/11) tirar o plano de fundo (marca-texto manter/remover): os objetos mantidos vão por cima do fundo novo ANTES de tudo
    if any(e.get("tipo") == "tirar_fundo" for e in els):
        try:
            import fundo_tirar as TF
            img_original, _fora_tf = TF.aplicar(els, img_original, pasta)
            els = [q for q in els if q.get("id") not in set(_fora_tf)]
            img = cv2.resize(img_original, None, fx=fa, fy=fa, interpolation=cv2.INTER_AREA) if fa < 1 else img_original
            V = img.max(axis=2); vb = float(np.percentile(V, 40))
        except Exception:
            import traceback; traceback.print_exc()
        els = [e for e in els if e.get("tipo") != "tirar_fundo"]
    # (12/11) paleta / padrão por área (cada área com a sua)
    if any(e.get("tipo") == "paleta" for e in els):
        try:
            import paleta_area as PA
            img_original = PA.aplicar(els, img_original, pasta)
            img = cv2.resize(img_original, None, fx=fa, fy=fa, interpolation=cv2.INTER_AREA) if fa < 1 else img_original
            V = img.max(axis=2); vb = float(np.percentile(V, 40))
        except Exception:
            import traceback; traceback.print_exc()
        els = [e for e in els if e.get("tipo") != "paleta"]
    # (11/11) pincel mágico "sumir objeto": o lugar pintado é refeito com a textura da vizinhança ANTES de tudo
    # (assim fundo, recortes e efeitos já nascem sem o objeto)
    if any(e.get("tipo") == "sumir" for e in els):
        try:
            import sumir as SM
            # (17/11, doug) ORDEM: esfera que ANDA (ligada a um percurso / órbita) primeiro é recortada e anima no
            # caminho; o pincel mágico que passa por cima dela só limpa o que SOBRAR, na 2ª passada (depois que a esfera
            # saiu do fundo). Antes o pincel apagava a esfera primeiro e não sobrava esfera para andar.
            Ho_, Wo_ = img_original.shape[:2]
            _moveis = [q for q in els if q.get("tipo") in ("esfera", "planeta", "estrela") and q.get("cx") is not None and not q.get("ignorar")
                       and (q.get("percurso_id") or q.get("movimento") in ("percurso", "orbita", "orbitar"))]
            _adiados = set()
            if _moveis:
                yy_, xx_ = np.mgrid[0:Ho_, 0:Wo_]
                for e_ in els:
                    if e_.get("tipo") != "sumir" or not e_.get("tracos"):
                        continue
                    m_ = SM.mascara_dos_tracos(e_, Wo_, Ho_) > 0
                    for q in _moveis:
                        cx_, cy_, r_ = q["cx"] * Wo_, q["cy"] * Ho_, max(2.0, q["r"] * Wo_) * 1.3
                        if m_[(xx_ - cx_) ** 2 + (yy_ - cy_) ** 2 <= r_ * r_].any():
                            _adiados.add(e_.get("id"))
                            break
            _ids_mov = {q.get("id") for q in _moveis}
            _els1 = [q for q in els if q.get("id") not in _adiados and q.get("id") not in _ids_mov]
            img_original = SM.aplicar(_els1, img_original, pasta)
            _apagados = set(SM.ids_cobertos(_els1, img_original.shape[1], img_original.shape[0]))
            els = [q for q in els if q.get("id") not in _apagados]      # o objeto sumiu da imagem: não recorta / anima de novo
            img = cv2.resize(img_original, None, fx=fa, fy=fa, interpolation=cv2.INTER_AREA) if fa < 1 else img_original
            V = img.max(axis=2); vb = float(np.percentile(V, 40))
        except Exception:
            import traceback; traceback.print_exc()
    # (12/11, Douglas) ferramenta de texto: o texto trocado é reescrito NA IMAGEM no mesmo estilo (fonte aprendida)
    if any(e.get("tipo") == "texto_editado" for e in els):
        try:
            import fontes_cis as FC
            img_original = FC.aplicar(els, img_original, pasta)
            img = cv2.resize(img_original, None, fx=fa, fy=fa, interpolation=cv2.INTER_AREA) if fa < 1 else img_original
            V = img.max(axis=2); vb = float(np.percentile(V, 40))
        except Exception:
            import traceback; traceback.print_exc()
        els = [e for e in els if e.get("tipo") != "texto_editado"]
    # (11/11 22:42, Douglas) percurso em cima de uma linha que JÁ existe na imagem: "usar a de baixo" (a linha some
    # da imagem e só aparece por onde a bolinha passa) ou "substituir" (some de vez; fica a linha de luz desenhada)
    _linhas_img = {}
    _cm_ = [e for e in els if e.get("tipo") == "percurso" and e.get("linha_img") in ("usar", "substituir") and len(e.get("pontos") or []) >= 2]
    if _cm_:
        try:
            import sumir as SM
            img_original, _linhas_img = SM.linha_da_imagem(img_original, pasta, _cm_, els)
            img = cv2.resize(img_original, None, fx=fa, fy=fa, interpolation=cv2.INTER_AREA) if fa < 1 else img_original
            V = img.max(axis=2); vb = float(np.percentile(V, 40))
        except Exception:
            import traceback; traceback.print_exc()
    _sumir_els = [e for e in els if e.get("tipo") == "sumir"]
    _pincel2 = None
    els = [e for e in els if e.get("tipo") != "sumir"]
    # (12/11) componentes de site (carrossel, formulário...): não são recortes da imagem, entram prontos no fim
    # (17/11) barra de nível do jogo: não é recorte; entra pronta no fim (programável)
    _barras_jogo = [e for e in els if e.get("tipo") == "barra_jogo" and not e.get("ignorar")]
    # (17/11) controles de arrastar e chaves: recortados da imagem, funcionam no site (controles_site.py)
    _controles = [e for e in els if e.get("tipo") in ("deslizante", "chave") and not e.get("ignorar")]
    els = [e for e in els if e.get("tipo") not in ("deslizante", "chave")]
    els = [e for e in els if e.get("tipo") != "barra_jogo"]
    # (17/11, doug) efeitos de tela marcados (raio de pulso, anéis de luz/água, pulso de plasma): não são recortes
    _fx_tela = [e for e in els if e.get("tipo") in ("pulso_raio", "aneis", "plasma") and not e.get("ignorar") and e.get("caixa")]
    els = [e for e in els if e.get("tipo") not in ("pulso_raio", "aneis", "plasma")]
    # (17/11, doug) vagas da fila de combinação: você marca UMA, o CIS acha as irmãs na mesma fileira
    _vagas = [e for e in els if e.get("tipo") == "vaga" and not e.get("ignorar") and e.get("caixa")]
    els = [e for e in els if e.get("tipo") != "vaga"]
    _comps = [e for e in els if e.get("tipo") == "componente"]
    els = [e for e in els if e.get("tipo") != "componente"]
    # (10/11, Douglas) percurso é um item SEPARADO (caminho imaginário): esferas se ligam a ele por percurso_id
    _caminhos = {e["id"]: e for e in els if e.get("tipo") == "percurso" and len(e.get("pontos") or []) >= 2}
    # (17/11, doug) esferas em cima das linhas dos percursos andam neles; planeta tapa a bolinha no lado de trás da órbita
    try:
        _Hp, _Wp = img.shape[:2]
        _asp = _Hp / float(_Wp)

        def _amostra(c, k=400):
            P = np.array(c["pontos"], np.float64)
            if c.get("fechado"):
                P = np.vstack([P, P[:1]])
            Q = P.copy(); Q[:, 1] *= _asp                      # distância em "largura" (proporção real)
            seg = np.hypot(*np.diff(Q, axis=0).T)
            tot = float(seg.sum()) or 1e-9
            acc = np.concatenate([[0], np.cumsum(seg)]) / tot
            u = np.linspace(0, 1, k)
            return u, np.interp(u, acc, P[:, 0]), np.interp(u, acc, P[:, 1])
        _grandes = [q for q in els if q.get("tipo") == "esfera" and q.get("cx") is not None and not q.get("ignorar")
                    and float(q.get("r") or 0) >= 0.03 and not q.get("percurso_id")]
        _ligadas = []
        for c in _caminhos.values():
            if c.get("travado") or c.get("fixado"):
                continue
            u, px, py = _amostra(c)
            for q in els:
                if (q.get("tipo") != "esfera" or q.get("cx") is None or q.get("ignorar") or q.get("percurso_id") or q.get("planeta")
                        or q.get("travado") or q.get("fixado") or float(q.get("r") or 1) >= 0.02
                        or (q.get("movimento") or "auto") not in ("auto", "fixo", "nenhum") or q.get("sem_percurso_auto")):
                    continue
                d = np.hypot(px - q["cx"], (py - q["cy"]) * _asp)
                if float(d.min()) <= max(1.8 * float(q["r"]), 5.0 / _Wp):
                    q["percurso_id"] = c["id"]; q["movimento"] = "percurso"; q["vinculo_auto"] = True
                    q.setdefault("percurso_fase", "auto")
                    q["revisao"] = "estava em cima da linha do percurso %s: passou a andar nele (desligue com 'sem percurso automático')" % c["id"]
                    _ligadas.append(q["id"])
            # trechos "por baixo": abaixo da camada do planeta que cruzam; lado de cima do planeta = trás da órbita
            oc = c.setdefault("ocultos", []) if (c.get("ocultos") or _grandes) else None
            if oc is None:
                continue
            for o in oc:
                if o.get("modo") != "baixo":
                    continue
                de, ate = float(o.get("de", 0)) / 100, float(o.get("ate", 0)) / 100
                sel = (u >= de) & (u <= ate) if ate >= de else (u >= de) | (u <= ate)
                for g in _grandes:
                    if (np.hypot(px[sel] - g["cx"], (py[sel] - g["cy"]) * _asp) <= g["r"] * 1.35).any():      # 1,35: o brilho em volta do planeta também tapa
                        cam_g = int(g.get("camada") or 6)
                        if int(o.get("nivel") or 9) > cam_g:
                            o["nivel"] = cam_g; o["nivel_auto"] = True
            if not any(o.get("auto_tras") for o in oc) and not any(o.get("modo") == "baixo" and not o.get("auto_tras") for o in oc):
                for g in _grandes:
                    atras = (np.hypot(px - g["cx"], (py - g["cy"]) * _asp) <= g["r"] * 1.35) & (py < g["cy"])
                    if not atras.any():
                        continue
                    idx = np.where(atras)[0]
                    blocos = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
                    for bl in blocos:
                        if len(bl) >= 3:
                            oc.append(dict(de=round(float(u[bl[0]]) * 100, 1), ate=round(float(u[bl[-1]]) * 100, 1), tempo=None,
                                           modo="baixo", nivel=int(g.get("camada") or 6), auto_tras=True))
        if _ligadas:
            print("percurso automático: %s" % _ligadas)
    except Exception:
        import traceback; traceback.print_exc()
    # (17/11, doug: "era só usar as mesmas imagens, não mudar nada") esfera/partícula/trajetória que o CIS achou sozinho
    # e que ninguém configurou (sem movimento, sem efeito, sem percurso, não herdada) NÃO entra no site: o lugar fica a
    # imagem original, igual. Continua na análise (aparece no editor para você animar se quiser).
    if not op.get("refazer_achados"):
        def _so_imagem(e):
            if e.get("tipo") not in ("esfera", "particula", "trajetoria", "orbita"):
                return False
            if e.get("manual") or e.get("editado") or e.get("herdado_de") or e.get("percurso_id") or e.get("planeta"):
                return False
            if (e.get("movimento") or "auto") not in ("auto", "fixo", "nenhum", "parado"):
                return False
            if any((e.get("fxo") or {}).get(k) for k in ("passar", "clicar", "sempre", "mouse", "site")):
                return False
            return not e.get("ignorar")
        _iguais = [e for e in els if _so_imagem(e)]
        if _iguais:
            els = [e for e in els if not _so_imagem(e)]
            avisos_ger = locals().get("avisos_ger")
    # esfera marcada que o programa NÃO achou na imagem só existe se ele mandou criar ("se não achar, crie")
    els = [e for e in els if e.get("tipo") != "percurso" and not (e.get("tipo") == "esfera" and e.get("nao_achada") and not e.get("criar_se_nao_achar"))]
    # (10/11, Douglas) estrela pulsando: fica no fundo como está; o site soma por cima a luz dela pulsando (estrelas.py)
    _estrelas = [e for e in els if e.get("tipo") == "estrela"]
    # (10/11, Douglas) nuvem feita pelo programa (ferramenta "Fazer nuvem"): não existe na imagem, é desenhada por cima
    _nuv_ger = [e for e in els if e.get("tipo") == "nuvem_gerada"]
    # (10/11 21:25) estrelas que ele marcou viram modelo: as parecidas entram como sugestão (✨ apague se não quiser)
    try:
        _minhas = sorted(e["id"] for e in analise["elementos"] if e.get("tipo") == "estrela" and not e.get("sugestao"))
        if _minhas and analise.get("estrelas_sugeridas_de") != _minhas and op.get("sugerir_estrelas", True):
            import estrelas as _ES
            _sug = _ES.sugerir_estrelas(img, analise)
            analise["elementos"] = [e for e in analise["elementos"] if not (e.get("tipo") == "estrela" and e.get("sugestao"))]
            _k = 0
            for q in _sug:
                _k += 1
                while any(e["id"] == "es%d" % _k for e in analise["elementos"]):
                    _k += 1
                q["id"] = "es%d" % _k
                analise["elementos"].append(q)
            analise["sugestoes_estrela"] = [dict(id=q["id"], cx=q["cx"], cy=q["cy"]) for q in _sug]
            analise["estrelas_sugeridas_de"] = _minhas
            els = [e for e in els if not (e.get("tipo") == "estrela" and e.get("sugestao"))] + [q for q in _sug]
            _estrelas = [e for e in els if e.get("tipo") == "estrela"]
    except Exception:
        import traceback; traceback.print_exc()
    # (11/11, Douglas) vento: aprende os estilos que ele usa e, uma vez por trabalho, procura fitas de vento
    # desenhadas na imagem e sugere um vento ✨ parecido (apagar não faz voltar)
    try:
        import vento as _VT
        _VT.aprender(analise["elementos"], os.path.basename(os.path.normpath(pasta)))
        if op.get("sugerir_vento", False) and not analise.get("ventos_procurados"):     # (17/11) vento só se pedir
            analise["ventos_procurados"] = True
            _kv = 0
            for q in _VT.detectar(img, analise["elementos"]):
                v_ = q["vento"]; _kv += 1
                while any(e["id"] == "va%d" % _kv for e in analise["elementos"]):
                    _kv += 1
                v_["id"] = "va%d" % _kv
                analise["elementos"].append(v_); els.append(v_)
    except Exception:
        import traceback; traceback.print_exc()
    # (10/11 21:28) galáxia (efeito de luz por cima) e planeta com luz de "nascer do Sol": astros.py
    _galaxias = [e for e in els if e.get("tipo") == "galaxia"]
    # (10/11 21:25) anti-borrão (desenho nítido por cima) e vento (canvas por cima): nitido.py e vento.py
    _nitidos = [e for e in els if e.get("tipo") == "nitido"]
    _ventos = [e for e in els if e.get("tipo") == "vento" and (e.get("vento") or {}).get("tipo") not in ("replica", "pincel")]
    _ventos_pin = [e for e in els if e.get("tipo") == "vento" and (e.get("vento") or {}).get("tipo") == "pincel"]   # vento_pincel.py
    _ventos_rep = [e for e in els if e.get("tipo") == "vento" and (e.get("vento") or {}).get("tipo") == "replica"]   # vento_replica.py
    els = [e for e in els if e.get("tipo") not in ("estrela", "nuvem_gerada", "imagem", "galaxia", "nitido", "vento", "treino")]   # treino = marcação do treino focado (não vai para o site)   # "imagem" = parte do desenho (aprendizado)
    # (10/11, Douglas) "planeta" marcado à mão = esfera-planeta: fica como na imagem (e ensina o detector), a não ser que ganhe movimento
    for e in els:
        if e.get("tipo") == "planeta":
            e["tipo"] = "esfera"; e["planeta"] = True; e["_tipo_planeta"] = True
            if e.get("cx") is None:
                x_, y_, w_, h_ = e["caixa"]; e["cx"], e["cy"], e["r"] = x_ + w_ / 2, y_ + h_ / 2, w_ / 2
    _site_perc = {}

    def _caminho_de(e):
        """Caminho que o elemento segue: o percurso separado ligado (percurso_id) ou, para marcações antigas,
        os pontos guardados no próprio item (vira um caminho só dele)."""
        c = _caminhos.get(e.get("percurso_id") or "")
        if c is not None:
            pid = c["id"]
            _info_perc(c)
            _extras_perc(c)
            return dict(id=pid)
        return _caminho_antigo(e)

    def _info_perc(c):
            pid = c["id"]
            if pid not in _site_perc:
                _al = c.get("alcas") or []
                _site_perc[pid] = dict(pts=[[float(a), float(b)] for a, b in c["pontos"]], fechado=bool(c.get("fechado")),
                                       alcas=[(dict(o=[float(v) for v in a_["o"]], i=[float(v) for v in a_["i"]]) if a_ and a_.get("o") is not None else None) for a_ in _al],
                                       T=float(c.get("tempo_volta") or 8), suave=float(c.get("suavidade") if c.get("suavidade") is not None else 0.5),
                                       ocultos=[[float(o.get("de", 0)) / 100, float(o.get("ate", 0)) / 100,
                                                 (float(o["tempo"]) if o.get("tempo") not in (None, "") else None),
                                                 ("baixo" if o.get("modo") == "baixo" else "sumir"), int(o.get("nivel") or 9)]
                                                for o in (c.get("ocultos") or []) if abs(float(o.get("ate", 0)) - float(o.get("de", 0))) > 0.01])

    def _extras_perc(c):
        """(11/11, Douglas) linha de luz, órbita em volta de uma esfera (passa por trás dela), troca de órbita
        (depois de N voltas passa para outro percurso) e troca de cor perto de outras esferas."""
        P = _site_perc.get(c["id"])
        if P is None or P.get("_ext"):
            return
        P["_ext"] = 1
        lz = c.get("luz") or {}
        if (lz.get("estilo") or "nenhuma") != "nenhuma":
            P["luz"] = lz
        o = c.get("orbita") or {}
        ce = next((q for q in els if q.get("id") == o.get("centro") and q.get("cx") is not None), None) if o.get("centro") else None
        if ce is not None:
            P["orb"] = dict(id=ce["id"], cx=float(ce["cx"]), cy=float(ce["cy"]), r=float(ce["r"]), ang=float(o.get("ang") or 0),
                            atras=("baixo" if o.get("atras") == "baixo" else "cima"), cruza=bool(o.get("cruza")))
        d = c.get("depois") or {}
        if d.get("id") in _caminhos and d["id"] != c["id"]:
            P["depois"] = dict(id=d["id"], voltas=max(1, int(d.get("voltas") or 1)))
            _info_perc(_caminhos[d["id"]]); _extras_perc(_caminhos[d["id"]])
        if c.get("cor_troca") in ("pega", "perto"):
            P["cor_troca"] = c["cor_troca"]
        if c["id"] in _linhas_img:
            P["linha"] = dict(src=_linhas_img[c["id"]], tempo=float(c.get("linha_tempo") or 1.6), larg=float(c.get("linha_larg") or 8))

    def _caminho_antigo(e):
        ps = [p_ for p_ in (e.get("percursos") or []) if len(p_) >= 2]
        if not ps:
            return None
        pid = "v_" + (e.get("percurso_grupo") or e["id"])
        if pid not in _site_perc:
            ini_, fim_ = float(e.get("percurso_sumir") or 0), float(e.get("percurso_reaparecer") or 0)
            _site_perc[pid] = dict(pts=[pt for p_ in ps for pt in p_], fechado=False, T=float(e.get("velocidade") or 6) * len(ps),
                                   suave=float(e.get("percurso_suavidade") if e.get("percurso_suavidade") is not None else 0.55),
                                   ocultos=[[ini_ / 100, fim_ / 100, None]] if fim_ > ini_ else [])
        if e.get("percurso_fase") in (None, ""):
            e["percurso_fase"] = 0
        return dict(id=pid)

    _ha_percurso = any(q.get("percurso_id") and not q.get("ignorar") for q in els)

    def _fica_no_lugar(e):
        """O movimento não tira o objeto do lugar (o que está atrás dele na imagem pode continuar no fundo)."""
        if e.get("percurso_id") or e.get("percursos"):
            return False
        if (e.get("fxo") or {}).get("mouse") in ("seguir", "seguir_leve", "paralaxe", "fugir", "ima") or (e.get("fxo") or {}).get("site") == "clique_vai":
            return False
        return (e.get("movimento") or "auto") in ("auto", "fixo", "nenhum", "parado", "girar", "girar3d", "pulsar", "brilhar", "respirar")
    for e in els:
        if e["tipo"] == "esfera" and not e.get("ignorar"):
            ap = e.get("aparencia") or "auto"
            # esfera achada na imagem (pequena) = CÓPIA EXATA dela, que passa a andar; refazer em 3D só se pedir.
            # (10/11) "cópia exata" vale para QUALQUER esfera (até as grandes); e esfera pequena ligada a um percurso
            # também vira cópia no automático (é a imagem real andando, e é bem mais leve que 3D)
            _mexe_pl = e.get("planeta") and (e.get("percurso_id") or (e.get("movimento") or "auto") not in ("auto", "fixo") or e.get("fxo")
                                             or (e.get("pl_fx") or {}).get("luzinhas") not in (None, "", "nenhuma"))      # (17/11) luzinhas: o planeta vira objeto para piscar por cima
            # (10/11 20:15, Douglas) esfera grande que NÃO sai do lugar = cópia exata da imagem por cima da própria
            # imagem (o fundo não é apagado): sem rebarba preta no neon, e o desenho (o cérebro) fica nítido como na
            # imagem. Refazer em 3D só se ele escolher "refazer em 3D".
            _grande_parada = (ap == "auto" and e.get("r", 0) >= R_V4 and not e.get("planeta") and modo in ("misto", "recriado")
                              and _fica_no_lugar(e) and not e.get("v3_editado") and not e.get("v3_estilo"))
            # (10/11 20:15) com esfera andando num percurso, as outras esferas paradas parecidas viram OBJETOS (cópia
            # exata, sem buraco): quem anda passa por trás delas em vez de sumir ou passar por cima do desenho
            _obj_parada = (ap == "auto" and _ha_percurso and not e.get("planeta") and e.get("r", 0) >= 0.004 and _fica_no_lugar(e)
                           and not e.get("v3_editado"))
            if ap == "copia" or _grande_parada or _obj_parada or (ap == "auto" and _mexe_pl) or (ap == "auto" and e.get("r", 0) < R_V4 and not e.get("planeta") and (
                    (e.get("manual") and (e.get("deteccao") or {}).get("achou")) or e.get("percurso_id"))):
                e["_copia"] = True
                e["_parada"] = _fica_no_lugar(e)
                if e.get("precisao_recorte") in (None, ""):
                    e["_precisao_aprendida"] = True
                    e["precisao_recorte"] = _nivel_recorte_aprendido()
    for e in els:          # esfera sem centro (marcada/aprendida só pela caixa): centro e raio pela caixa
        if e["tipo"] in ("esfera", "particula") and "cx" not in e:
            x_, y_, w_, h_ = e["caixa"]
            e["cx"], e["cy"], e["r"] = x_ + w_ / 2, y_ + h_ / 2, w_ / 2
    # o resultado não pode depender de quantas vezes já foi gerado: "absorvida" é recalculada aqui
    for e in els:
        e.pop("absorvida", None)
        e.pop("_decoracao", None)
        e.pop("_so_clique", None)
    # (10/11 15:03, Douglas) áreas marcadas "intocado": fica como na imagem — nada de dentro é refeito;
    # "manter por cima": cópia exata da imagem na camada mais alta (feitas no fim)
    _intocadas = [e["caixa"] for e in els if e["tipo"] == "intocado"]
    for e in els:
        if e["tipo"] in ("intocado", "manter"):
            e["_decoracao"] = True
    for e in els:
        if e["tipo"] in ("intocado", "manter", "efeito", "nuvem"):
            continue
        ex_, ey_, ew_, eh_ = e["caixa"]
        if any(c[0] <= ex_ + ew_ / 2 <= c[0] + c[2] and c[1] <= ey_ + eh_ / 2 <= c[1] + c[3] for c in _intocadas):
            e["_decoracao"] = True
            e["_intocado"] = True
            if e["tipo"] in ("botao", "botao_icone"):
                e["_so_clique"] = True     # botão dentro do intocado continua clicável (o desenho é o da imagem)
    _grandes0 = [e for e in els if e["tipo"] == "esfera" and e.get("r", 0) >= 0.05]
    _caixas = [e["caixa"] for e in els if e["tipo"] in ("info", "painel", "cartao", "botao", "campo")]
    _textos = [e["caixa"] for e in els if e["tipo"] == "texto"]
    # ---- o que NÃO refazer (10/11 13:41, Douglas: "tem lugar que um desenho não precisava ter redesenhado; ele se
    # confundiu com uma esfera e tentou recriar") — esfera só é refeita quando é peça principal da tela:
    #  · grande (r ≥ 0,05 da largura), ou
    #  · parte de uma GRADE de esferas parecidas (catálogo: 6+ do mesmo tamanho).
    # Esfera pequena, de ilustração dentro de um quadro, ou DENTRO de outra esfera fica o desenho da imagem.
    _esf = [e for e in els if e["tipo"] == "esfera" and not e.get("manual") and not e.get("editado_area") and not e.get("v3_editado") and not e.get("_copia")]
    def _na_grade(e):
        return sum(1 for q in _esf if abs(q.get("r", 0) - e.get("r", 0)) <= 0.25 * max(e.get("r", 0), 1e-6)) >= 6
    for e in _esf:
        r_ = e.get("r", 0)
        dentro_de_outra = any(g is not e and g.get("r", 0) > 1.3 * r_ and math.hypot((e["cx"] - g["cx"]) * W, (e["cy"] - g["cy"]) * H) < g["r"] * W * 0.9
                              for g in els if g["tipo"] == "esfera")
        if dentro_de_outra or r_ < R_V4 or (r_ < 0.05 and not _na_grade(e)):     # pequena (< 0,03) nunca é refeita
            e["_decoracao"] = True
            e["_preservada"] = "dentro de outra esfera" if dentro_de_outra else "pequena / ilustração"
    _grade = [e for e in _esf if not e.get("_decoracao") and e.get("r", 0) < 0.05]
    for e in els:
        bx, by, bw, bh = e["caixa"]
        ccx, ccy = bx + bw / 2, by + bh / 2
        if e.get("_preservada"):
            continue
        if e["tipo"] in ("cartao", "info", "painel") and not e.get("manual") and bw <= 0.25 and sum(
                1 for q in _grade if bx <= q["cx"] <= bx + bw and by <= q["cy"] <= by + bh and q.get("r", 0) * 2 >= 0.35 * bw) == 1:
            # card do catálogo (uma esfera da grade dentro): o card inteiro é botão (clique seleciona o nó)
            e["_decoracao"] = True
            e["_so_clique"] = True
            e["_card"] = True
            continue
        # (01/12, regra do doug: botões iguais têm o mesmo efeito) irmão de um botão que o doug marcou: desenha IGUAL a ele
        # (recorte da imagem com o mesmo efeito ao passar o mouse), não como área de clique crua por cima
        # (01/12, regras gerais das marcações do doug: "faltou efeito no botão" nos itens 3, 5, 7 e 10, "muito superficiais")
        # todo botão achado é desenhado como o botão que o doug aprovou no item 10: o RECORTE da imagem (desenho intacto,
        # 2× Lanczos) que ganha efeito ao passar o mouse. A área de clique crua por cima só com a opção botao_com_efeito=False.
        if e["tipo"] == "botao" and not e.get("manual") and not e.get("editado_area") and not e.get("editado") and op.get("botao_da_imagem", True) \
                and not e.get("como_modelo") and not op.get("botao_com_efeito", True):
            # (10/11 13:02, Douglas: "o desenho do botão você cagou: o quadrado e as duas setas borrados, pixelados";
            # "Ir para a bancada" saía "bancada" com a lateral quebrada) botão achado = o DESENHO da imagem, intacto,
            # com área clicável (e brilho ao passar o mouse) por cima. Refazer em CSS só se ele editar o botão.
            e["_decoracao"] = True
            e["_so_clique"] = True
            continue
        if e["tipo"] == "painel" and not e.get("manual") and 2.0 <= (bw * W) / max(1.0, bh * H) <= 9 and 0.03 <= bh <= 0.14 and any(
                q["tipo"] == "botao" and abs((q["caixa"][1] + q["caixa"][3] / 2) - ccy) < 0.5 * bh and 0.7 < q["caixa"][3] / max(1e-6, bh) < 1.4 for q in els):
            # (10/11, Douglas: "Ver no catálogo não virou botão") pílula na mesma fileira e do tamanho de um botão = botão
            e["_decoracao"] = True
            e["_so_clique"] = True
            continue
        if e.get("promovido") and not e.get("manual") and not e.get("editado_area"):
            # botão achado na conferência (pílula que passava como outra coisa): fica CLICÁVEL, mas o desenho
            # continua o da imagem (refazer em CSS baixava a semelhança — medido nas 6 páginas)
            e["_decoracao"] = True
            e["_so_clique"] = True
            continue
        if e["tipo"] == "esfera" and e.get("planeta") and ((not e.get("manual") and not e.get("editado_area")) or
                (not e.get("_copia") and (e.get("movimento") or "auto") == "auto" and not e.get("percurso_id") and not e.get("fxo"))):
            # planeta distante: fica como está na imagem (Douglas, 10/11: refazer em 3D girando não compensa o custo)
            e["_decoracao"] = True
            continue
        if e["tipo"] == "particula" and not e.get("manual"):
            # bolinha dentro de uma caixa de informação/botão é o ÍCONE da caixa (fica do fundo), não esfera de vidro;
            # dentro de um TEXTO é o buraco de uma letra (o "b" de "Combine" virava esfera)
            # (10/11 13:41) e qualquer outra bolinha solta também: fica o desenho da imagem (refeita saía feia;
            # o "O" do PRETO virava bolinha). Só anda/refaz se ele marcar.
            e["_decoracao"] = True
        elif e["tipo"] == "botao_icone" and not e.get("manual") and not (e.get("texto") or "").strip() and not e.get("editado_area"):
            # "botão de ícone" sem texto, redondo, no meio das órbitas de uma esfera grande = satélite/planeta (decoração)
            asp = (bw * W) / max(1.0, bh * H)
            perto = any(math.hypot((ccx - g["cx"]) * W, (ccy - g["cy"]) * H) < 2.8 * g["r"] * W for g in _grandes0)
            if 0.6 <= asp <= 1.6 and perto:
                e["_decoracao"] = True
            # (18/11, conferência v5: 170 ícones de redes/atalhos sumiam do site) ícone de uma FILEIRA de ícones iguais
            # (achado pela revisão) é clicável mesmo dentro de um painel: desenho da imagem + área de clique por cima
            elif "fileira" in str(e.get("revisao") or "") or e.get("origem_ui"):
                e["_decoracao"] = True
                e["_so_clique"] = True
            # dentro de outro botão/painel = é o ícone DELE (fica do fundo junto com ele)
            elif any(c[0] <= ccx <= c[0] + c[2] and c[1] <= ccy <= c[1] + c[3] for c in _caixas):
                e["_decoracao"] = True
            else:
                # isolado (sem texto nem botão por perto): planeta/lua/pedra da arte, não botão de ícone
                viz = [q for q in els if q is not e and q["tipo"] in ("texto", "botao", "campo", "botao_icone", "info", "painel")]
                def _perto(q):
                    qx, qy, qw, qh = q["caixa"]
                    dx = max(0.0, max(qx - (bx + bw), bx - (qx + qw))) * W
                    dy = max(0.0, max(qy - (by + bh), by - (qy + qh))) * H
                    return math.hypot(dx, dy) < 1.5 * max(bw * W, bh * H)
                if not any(_perto(q) for q in viz):
                    e["_decoracao"] = True
                    e["_so_clique"] = True     # continua clicável (área invisível), mas o desenho fica o da imagem
            if not e.get("_decoracao"):
                # (10/11, Douglas: "um quadradinho perdido flutuando", "outro desenho perdido no canto") botão de ícone
                # refeito saía como placa recortada; fica o desenho da imagem com área clicável por cima
                e["_decoracao"] = True
                e["_so_clique"] = True

    def px(b):
        return [b[0] * W, b[1] * H, b[2] * W, b[3] * H]

    # (01/12) efeito no objeto (foto / ícone / botão comum) decidido por FAMÍLIA de botões iguais (efeito_objeto_botao.py)
    if op.get("efeito_no_objeto", True):
        try:
            import efeito_objeto_botao as _EOB0
            _EOB0.decidir(img_original, [e for e in els if not e.get("_decoracao")])
        except Exception:
            import traceback; traceback.print_exc()
    mascara_uso = np.zeros((H, W), np.uint8)
    mascara_total = np.zeros((H, W), np.uint8)
    nodos, svg, textos_sel = [], [], []
    cont = {}
    # esferas no esquema do Editor V3: mede os parâmetros (se o usuário ainda não ajustou) e absorve as partículas em órbita
    rede_master = None
    if modo in ("misto", "recriado"):
        parts = [e for e in els if e["tipo"] == "particula" and not e.get("_decoracao")]
        grandes = [e for e in els if e["tipo"] == "esfera" and e.get("r", 0) >= 0.05 and not e.get("_copia")]
        # esferas pequenas perto de uma grande viram satélites dela (orbitam pelas linhas da imagem)
        pequenas = [e for e in els if e["tipo"] == "esfera" and e.get("r", 0) < R_V4 and not e.get("planeta") and not e.get("_copia") and not e.get("percurso_id")]
        v4s = [e for e in els if e["tipo"] == "esfera" and e.get("r", 0) >= R_V4 and not e.get("planeta") and not e.get("_copia")]
        # 1) camadas internas (rede / símbolo / letra) de cada esfera V4; a rede mais nítida vira a rede de todas
        melhor_dens = -1
        for e in v4s:
            # centro e raio exatos pelo aro branco (o centro da detecção pode estar deslocado alguns pixels)
            if not e.get("_aro_ok") and not e.get("editado_area"):
                try:
                    aj = VZ.ajustar_aro_branco(img, e["cx"] * W, e["cy"] * H, e["r"] * W)
                except Exception:
                    aj = None
                if aj:
                    e["cx"], e["cy"] = aj[0] / W, aj[1] / H
                    e["_rb_aro"] = aj[2] / (e["r"] * W)
                    e["_aro_ok"] = True
            cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
            try:
                # a borda de verdade (raioBorda) vem da medição; as camadas internas ficam dentro dela
                if e.get("v3_editado") and (e.get("v3") or {}).get("raioBorda"):
                    rb_c = float(e["v3"]["raioBorda"])
                elif e.get("_rb_aro"):
                    rb_c = float(e["_rb_aro"]) * 1.02          # o aro medido fica a ~0.978 do raio da esfera desenhada
                else:
                    rb_c = float(E3.medir(img, cx, cy, r, "", [])[0].get("raioBorda", 0.85))
                cam = VZ.camadas_esfera(img, cx, cy, r, rb_c)
            except Exception:
                cam = None
            e["_camadas"] = cam
            if cam and cam["densidade"] > melhor_dens and cam["n_rede"] > 60:
                melhor_dens, rede_master = cam["densidade"], cam["rede"]
        for e in els:
            if e["tipo"] != "esfera":
                continue
            cx, cy, r = e["cx"] * W, e["cy"] * H, e["r"] * W
            perto = [dict(cx=q["cx"] * W, cy=q["cy"] * H, r=q["r"] * W, cor=q.get("cor")) for q in parts
                     if not q.get("absorvida") and math.hypot(q["cx"] * W - cx, q["cy"] * H - cy) < 1.9 * r]
            if e in grandes:
                for q in pequenas:
                    dq = math.hypot(q["cx"] * W - cx, q["cy"] * H - cy)
                    if not q.get("absorvida") and 1.05 * r < dq < 2.3 * r:
                        perto.append(dict(cx=q["cx"] * W, cy=q["cy"] * H, r=q["r"] * W, cor=q.get("cor"), _el=q))
                # bolinhas luminosas em volta que o detector geral não marcou
                try:
                    rb_e = float((e.get("v3") or {}).get("raioBorda", 0.85)) if e.get("v3_editado") else 0.85
                    for q in VZ.satelites_em_volta(img, cx, cy, r, rb_e, W):
                        if any(c[0] * W <= q["cx"] <= (c[0] + c[2]) * W and c[1] * H <= q["cy"] <= (c[1] + c[3]) * H for c in _textos):
                            continue      # "bolinha" que é o buraco de uma letra
                        if not any(math.hypot(q["cx"] - p_["cx"], q["cy"] - p_["cy"]) < 1.5 * max(q["r"], p_["r"]) for p_ in perto):
                            # não pode ser outra esfera grande nem estar dentro de outra
                            if any(math.hypot(q["cx"] - g["cx"] * W, q["cy"] - g["cy"] * H) < g["r"] * W * 1.05 for g in grandes if g is not e):
                                continue
                            perto.append(q)
                except Exception:
                    pass
            # corpo de cada satélite pela borda (o detector mede corpo + aura + pedaço da órbita: saía 1,5× maior)
            for q in perto:
                try:
                    q["cx"], q["cy"], q["r"] = VZ.refinar_bolinha(img, q["cx"], q["cy"], q["r"])
                except Exception:
                    pass
            try:
                # a letra entra como rótulo só quando o detalhe vetorizado está desligado (o detalhe já traz a letra)
                p_med, sats_med = E3.medir(img, cx, cy, r, (e.get("texto") or "") if e.get("sem_detalhe") else "", perto)
            except Exception:
                p_med, sats_med = dict(E3.PADRAO), []
            if not e.get("v3") or not e.get("v3_editado"):
                e["v3"] = p_med
                if e.get("_rb_aro"):
                    e["v3"]["raioBorda"] = round(float(e["_rb_aro"]) * 1.02, 4)
            else:
                # o que o usuário ajustou vence; as medidas (perfil, cor do brilho) continuam vindo da imagem
                e["v3"] = dict(p_med, **{k: v for k, v in e["v3"].items() if k in E3.PADRAO})
            if not e.get("v3_sats_editado"):
                e["v3_sats"] = sats_med
            for q in parts:
                if math.hypot(q["cx"] * W - cx, q["cy"] * H - cy) < 1.9 * r and not (math.hypot(q["cx"] * W - cx, q["cy"] * H - cy) < 0.6 * r):
                    q["absorvida"] = True
            # órbitas medidas das esferas menores (seguem as linhas da imagem)
            if e in grandes and perto:
                # (10/11, Douglas: "as esferas coloridas em volta de cada uma é que devem girar, fazendo o percurso da
                # linha, passando por TRÁS da esfera") TODAS as bolinhas em volta desta esfera (a que está mais perto
                # dela do que de outra) andam num anel inclinado medido pelas próprias bolinhas: elipse centrada na
                # esfera ajustada aos pontos; cada bolinha num anel parecido que passa exatamente por ela. A parte de
                # cima do anel fica atrás da esfera (some), a de baixo na frente: ilusão de 3D.
                import colorsys
                def _matiz(c):
                    if not c:
                        return None
                    h_, s_, v_ = colorsys.rgb_to_hsv(*[min(255, max(0, float(x))) / 255.0 for x in c[:3]])
                    return h_ if s_ > 0.25 and v_ > 0.25 else None
                def _custo(q, g):
                    # distância em raios × (1 + diferença de cor): conta vermelha fica com a esfera vermelha
                    d_ = math.hypot(q["cx"] - g["cx"] * W, q["cy"] - g["cy"] * H) / (g["r"] * W)
                    hq, hg = _matiz(q.get("cor")), _matiz((g.get("v3") or {}).get("_cor_rgb") or g.get("cor"))
                    dh = 0.0 if hq is None or hg is None else min(abs(hq - hg), 1 - abs(hq - hg)) * 2
                    return d_ * (1 + 1.5 * dh)
                def _minha(q):
                    # conta de OUTRA cor (planeta, estrela, conta da vizinha) não gira em volta desta
                    hq, he = _matiz(q.get("cor")), _matiz((e.get("v3") or {}).get("_cor_rgb") or e.get("cor"))
                    if hq is None or he is None or min(abs(hq - he), 1 - abs(hq - he)) > 0.09:
                        return False
                    c_ = _custo(q, e)
                    return all(c_ <= _custo(q, g) for g in grandes if g is not e)
                # conta dentro de texto, botão, campo ou caixa (que não seja a própria moldura da esfera) é pingo de
                # letra/ícone (página 14: o "0" de "01" e o ícone de "Primária" viravam bolinhas girando)
                _caixas_q = [o_["caixa"] for o_ in els if o_ is not e and o_["tipo"] in ("texto", "botao", "botao_icone", "campo", "info", "painel", "cartao")
                             and not (o_["tipo"] in ("painel", "cartao", "info") and o_["caixa"][0] * W <= cx <= (o_["caixa"][0] + o_["caixa"][2]) * W
                                      and o_["caixa"][1] * H <= cy <= (o_["caixa"][1] + o_["caixa"][3]) * H)]
                def _livre(q):
                    return not any(c_[0] * W <= q["cx"] <= (c_[0] + c_[2]) * W and c_[1] * H <= q["cy"] <= (c_[1] + c_[3]) * H for c_ in _caixas_q)
                contas = [q for q in perto if _minha(q) and _livre(q) and (q["r"] >= 0.004 * W or q.get("_el")) and q["r"] <= 0.45 * r]
                # (10/11 12:56, Douglas: "ficou horrível... era melhor ter deixado parada") a órbita AUTOMÁTICA saiu:
                # adivinhar a linha errava o caminho e o buraco borrado ficava feio. As contas ficam como na imagem;
                # só andam quando ele marca (✨ Efeitos → "orbitar", com o caminho desenhado em cima da linha).
                e["_contas"] = contas          # guardadas para a direção "orbitar" (efeitos.py)
                orbs = []
                # trecho de órbita que cai DENTRO de outra esfera grande não é linha de órbita (é o desenho da outra esfera)
                for o in orbs:
                    bons = []
                    an_ = math.radians(o["ang"])
                    for q0, q1 in o.get("arcos") or []:
                        qs = list(range(int(q0), int(q1) + 1, 3)) or [int(q0)]
                        dentro = 0
                        for q in qs:
                            t_ = math.radians(q)
                            px_, py_ = o["a"] * r * math.cos(t_), o["b"] * r * math.sin(t_)
                            X, Y = cx + px_ * math.cos(an_) - py_ * math.sin(an_), cy + px_ * math.sin(an_) + py_ * math.cos(an_)
                            if any(math.hypot(X - g["cx"] * W, Y - g["cy"] * H) < g["r"] * W for g in grandes if g is not e):
                                dentro += 1
                        if dentro <= len(qs) * 0.3:
                            bons.append([q0, q1])
                    o["arcos"] = bons
                for o in orbs:
                    o["_r"] = r
                    if o["sat"].get("_el") is not None:
                        o["sat"]["_el"]["absorvida"] = True
                e["_orbitas"] = orbs
                e["orbitas"] = [dict(a=round(o["a"], 3), b=round(o["b"], 3), ang=o["ang"], fase=round(o["fase"], 1), score=o["score"],
                                     r=round(o["sat"]["r"] / r, 3), cor=o["sat"].get("cor")) for o in orbs]
    # (10/11, Douglas: "placa retangular se movimentando que não é para ter") seta achada sozinha fica no fundo, parada;
    # só anda quando ele marca o movimento (direção "mover") ou desenha a seta
    for e in els:
        if e["tipo"] in ("seta", "trajetoria") and not e.get("manual") and not e.get("curva") and (e.get("movimento") or "auto") == "auto":
            e["_decoracao"] = True
    # (10/11, Douglas: "ali é uma área com barra de rolagem; ele tem que identificar e transformar em lista")
    # barra de rolagem achada ao lado da grade de cards → a grade vira LISTA que rola (se ele não marcou uma)
    if not any(e["tipo"] == "efeito" and (e.get("efeito") or {}).get("nome") == "lista" for e in els):
        try:
            cards = [e["caixa"] for e in els if e.get("_card")]
            if len(cards) >= 4:
                # a grade pelos cards que têm esfera (painéis grandes ficam de fora pelo tamanho)
                gx0 = min(c[0] for c in cards); gy0 = min(c[1] for c in cards)
                gx1 = max(c[0] + c[2] for c in cards); gy1 = max(c[1] + c[3] for c in cards)
                esf_g = [e for e in els if e["tipo"] == "esfera" and not e.get("_decoracao") and e.get("r", 0) < 0.05]
                if esf_g:
                    gx0 = max(gx0, min(e["cx"] - 1.6 * e["r"] for e in esf_g))
                Vg = img.max(axis=2)
                ya, yb = int(gy0 * H), int(min(1.0, gy1 + 0.25) * H)
                melhor = None
                for xx in range(int((gx1 - 0.008) * W), min(W - 2, int((gx1 + 0.02) * W))):
                    col = (Vg[ya:yb, xx] > 110).mean()
                    viz = max((Vg[ya:yb, xx - 3] > 110).mean(), (Vg[ya:yb, xx + 2] > 110).mean())
                    if col > 0.45 and col - viz > 0.15:
                        melhor = (xx, col)
                        break           # a primeira faixa fina logo depois da grade é a barra (mais longe é borda de painel)
                if melhor:
                    xx = melhor[0]
                    linhas_b = np.nonzero(Vg[ya:yb, xx] > 110)[0]
                    fundo_y = (ya + int(linhas_b.max())) / H if len(linhas_b) else gy1
                    # não passa por cima do painel de baixo (ex.: "Ordem de combinação"): para no topo dele
                    for q in els:
                        qx, qy, qw, qh = q["caixa"]
                        if q["tipo"] in ("painel", "info", "cartao", "botao", "campo") and qw >= 0.3 and gy1 - 0.08 < qy < fundo_y:
                            fundo_y = min(fundo_y, qy - 0.004)
                    els.append(dict(id="auto_lista", tipo="efeito", auto=True,
                                    caixa=[max(0.0, gx0 - 0.004), max(0.0, gy0 - 0.004), min((xx + 4) / W, gx1 + 0.012) - gx0 + 0.004, fundo_y - gy0 + 0.004],
                                    efeito=dict(nome="lista", linhas_extra=1)))
        except Exception:
            import traceback; traceback.print_exc()
    # direções da ferramenta ✨ Efeitos (texto pulsante, objeto girando/parado...): efeitos.py
    fx_css, fx_js = "", ""
    if any(e["tipo"] == "efeito" or e.get("z") for e in els):     # (orbitar: as contas guardadas em _contas)
        try:
            import efeitos as FX
            fx_nodos, fx_css, fx_js, fx_rem = FX.aplicar(els, img_original, pasta, modo, R_V4, escala_trab=W / float(Wo))
            nodos += fx_nodos
            esc_ = W / float(Wo)          # efeitos mede na imagem cheia; o fundo é feito na resolução de trabalho
            for item in fx_rem:
                if item[0] == "circulo":
                    _, exn, eyn, rrn = item
                    cv2.circle(mascara_uso, (int(exn * esc_), int(eyn * esc_)), max(2, int(rrn * esc_)), 255, -1)
                elif item[0] == "elipse":
                    _, exn, eyn, rxn, ryn = item
                    cv2.ellipse(mascara_uso, (int(exn * esc_), int(eyn * esc_)), (max(1, int(rxn * esc_)), max(1, int(ryn * esc_))), 0, 0, 360, 255, -1)
                else:
                    _, mx0, my0, mm_ = item
                    hh_, ww_ = max(1, int(mm_.shape[0] * esc_)), max(1, int(mm_.shape[1] * esc_))
                    mm2 = cv2.resize(mm_ * 255, (ww_, hh_), interpolation=cv2.INTER_NEAREST)
                    mm2 = cv2.dilate(mm2, np.ones((3, 3), np.uint8))
                    X0, Y0 = int(mx0 * esc_), int(my0 * esc_)
                    sub = mascara_uso[Y0:Y0 + hh_, X0:X0 + ww_]
                    sub |= mm2[:sub.shape[0], :sub.shape[1]]
            # elementos com direção de objeto levam a configuração para o site (gatilho, ação, paralaxe...)
            for e_ in els:
                if e_.get("_fx"):
                    e_["_fx_attr"] = " data-fx='%s'" % json.dumps(e_["_fx"]).replace("'", "&#39;")
        except Exception:
            import traceback; traceback.print_exc()
    ordem = sorted(els, key=lambda e: (e["caixa"][1] + e["caixa"][3] / 2))
    n = max(1, len(ordem))
    # (13/11, Douglas: "todos têm o mesmo padrão") o canto arredondado dos botões é medido em todos; o padrão (mediana dos
    # que mediram bem) vale para os que mediram mal. Nada de círculos de tamanhos diferentes.
    _raio_padrao_botoes = {}
    try:
        _rels = []
        _fo = img_original.shape[1] / float(W)
        for e_ in els:
            if e_.get("tipo") in ("botao", "botao_icone") and e_.get("manter_desenho", True) and not e_.get("ignorar"):
                bx_ = px(e_["caixa"]); pd_ = max(2.0, 0.10 * bx_[3])
                X0_, Y0_ = int(max(0, (bx_[0] - pd_) * _fo)), int(max(0, (bx_[1] - pd_) * _fo))
                X1_, Y1_ = int(min(img_original.shape[1], (bx_[0] + bx_[2] + pd_) * _fo)), int(min(img_original.shape[0], (bx_[1] + bx_[3] + pd_) * _fo))
                r_ = img_original[Y0_:Y1_, X0_:X1_]
                if r_.size:
                    q_ = ajustar_forma_botao(r_, bx_[0] * _fo - X0_, bx_[1] * _fo - Y0_, bx_[2] * _fo, bx_[3] * _fo)
                    if q_[5] >= 0.25:
                        _rels.append(q_[4] / max(1.0, min(q_[2], q_[3])))
        if _rels:
            _raio_padrao_botoes["rel"] = float(np.median(_rels))
    except Exception:
        import traceback; traceback.print_exc()
    for i, el in enumerate(ordem):
        if el.get("_decoracao"):
            if el.get("_so_clique"):
                b_ = px(el["caixa"])
                # (10/11, Douglas: "o botão Iniciar Jornada ficou borrado") botões/campos clicáveis vinham só do fundo
                # (JPEG reduzido, borra ao ampliar): põe por cima uma CÓPIA EXATA em alta resolução (original, 2×) com
                # borda suave — o desenho, o texto e o brilho do texto continuam idênticos. O clique continua no div.
                copia = ""
                if el.get("tipo") in ("botao", "botao_icone", "campo") and not el.get("_intocado"):
                    try:
                        fo = Wo / float(W)
                        x_, y_, w_, h_ = el["caixa"]
                        x0 = int(max(0, math.floor(x_ * Wo))); y0 = int(max(0, math.floor(y_ * Ho)))
                        x1 = int(min(Wo, math.ceil((x_ + w_) * Wo))); y1 = int(min(Ho, math.ceil((y_ + h_) * Ho)))
                        rec = img_original[y0:y1, x0:x1]
                        if rec.size:
                            a_ = np.full(rec.shape[:2], 255.0, np.float32)
                            f_ = max(1, int(min(rec.shape[:2]) * 0.06))     # borda suave: emenda invisível com o fundo
                            a_[:f_, :] *= np.linspace(0, 1, f_)[:, None]; a_[-f_:, :] *= np.linspace(1, 0, f_)[:, None]
                            a_[:, :f_] *= np.linspace(0, 1, f_)[None, :]; a_[:, -f_:] *= np.linspace(1, 0, f_)[None, :]
                            # (17/11, banca de críticos: "ícone do botão borrado", 0,48x) Lanczos 2× + o navegador reduzindo
                            # de volta para 1× borrava (medido no Edge: 0,74x da nitidez). Cor em 2× por repetição de pixel
                            # (1:1 fica idêntico à imagem); só a borda suave (alpha) amplia suave.
                            big_ = _copia_2x(rec, a_)
                            arq_ = "assets/copia_%s.png" % el["id"]
                            escrever_imagem(os.path.join(pasta, arq_), big_)
                            # (17/11) o recorte vai em pixels inteiros (x0..x1) e a caixa do botão em fração: o <img> fica
                            # exatamente em cima dos pixels de onde saiu (antes ficava meio pixel deslocado e o navegador
                            # reamostrava = borrão; medido 0,48x da nitidez no ícone do botão)
                            _bx = (x0 / float(Wo) - x_) / max(w_, 1e-9) * 100; _by = (y0 / float(Ho) - y_) / max(h_, 1e-9) * 100
                            _bw = (x1 - x0) / float(Wo) / max(w_, 1e-9) * 100; _bh = (y1 - y0) / float(Ho) / max(h_, 1e-9) * 100
                            copia = '<img class="copia-exata" src="%s" alt="" draggable="false" style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%">' % (arq_, _bx, _by, _bw, _bh)
                    except Exception:
                        import traceback; traceback.print_exc()
                nodos.append((Z.get(el["tipo"], 5), '<div class="el botao icone so-clique" id="%s" data-tipo="%s" data-nome="%s" data-z="%d" data-clicavel role="button" tabindex="0" aria-label="%s" '
                              'style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%"><div class="mov">%s</div></div>' % (
                                  el["id"], el["tipo"], esc(el.get("texto") or el["id"]), int(el.get("camada") or Z.get(el["tipo"], 5)), esc(el.get("texto") or "botão"),
                                  b_[0] / W * 100, b_[1] / H * 100, b_[2] / W * 100, b_[3] / H * 100, copia)))
            continue          # decoração da imagem (ícone de caixa, satélite confundido): fica do fundo, sem nada por cima
        # (27/11, doug: "o certo era só um leve movimento na imagem") receita do tipo do site (tipos_site.aplicar_receita):
        # a imagem principal "respira" (zoom lento de 3%%, 10 s, dentro da própria moldura). É uma cópia exata do pedaço da
        # imagem, parada no mesmo lugar (o fundo continua por baixo: sem buraco) e sem pegar clique.
        if el.get("movimento") == "respirar" and el.get("tipo") in ("imagem", "painel") and el.get("caixa"):
            try:
                x_, y_, w_, h_ = el["caixa"][:4]
                x0 = int(max(0, math.floor(x_ * Wo))); y0 = int(max(0, math.floor(y_ * Ho)))
                x1 = int(min(Wo, math.ceil((x_ + w_) * Wo))); y1 = int(min(Ho, math.ceil((y_ + h_) * Ho)))
                rec = img_original[y0:y1, x0:x1]
                if rec.size:
                    arq_ = "assets/respira_%s.jpg" % el["id"]
                    cv2.imwrite(os.path.join(pasta, arq_), rec, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    nodos.append((Z.get(el["tipo"], 5), '<div class="el respira" id="%s" data-tipo="%s" data-nome="%s" data-mov="respirar" '
                                  'style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;overflow:hidden;pointer-events:none;border-radius:%.3fcqw">'
                                  '<div class="mov" style="position:absolute;inset:0"><img class="copia-exata" src="%s" alt="" draggable="false" '
                                  'style="position:absolute;left:0;top:0;width:100%%;height:100%%"></div></div>' % (
                                      el["id"], el["tipo"], esc(el.get("texto") or "imagem principal"), x0 / float(Wo) * 100, y0 / float(Ho) * 100,
                                      (x1 - x0) / float(Wo) * 100, (y1 - y0) / float(Ho) * 100, (el.get("raio_borda") or 0.0) * 100, arq_)))
                    continue
            except Exception:
                import traceback; traceback.print_exc()
        tipo = el["tipo"]
        cont[tipo] = cont.get(tipo, 0) + 1
        b = px(el["caixa"])
        ent = round(0.15 + 0.9 * i / n, 2)
        cor = el.get("cor") or [200, 200, 255]
        nome = el.get("texto") or ("%s %s" % (tipo, el["id"]))
        # ---------- máscaras de remoção
        mk = np.zeros((H, W), np.uint8)
        if tipo == "esfera":
            cx, cy, r = el["cx"] * W, el["cy"] * H, el["r"] * W
            if el.get("_copia") and el.get("_parada"):
                pass        # cópia que fica no lugar: o fundo continua com a própria imagem dela por baixo (sem buraco)
            elif el.get("_copia"):
                # a aura vai junto com a cópia; o lugar é refeito SÓ pelo apagador (que tira o halo e continua as
                # órbitas). Antes ia também para o extrair_fundo, que borrava antes: ficavam "retalhos".
                cv2.circle(mk, (int(cx), int(cy)), int(r * 1.35) + 1, 255, -1)
                mascara_total |= mk
                mk = np.zeros((H, W), np.uint8)
            elif modo != "fiel" and (el.get("v3") or {}).get("raioBorda") and el.get("r", 0) >= R_V4 and not el.get("planeta"):
                # esfera V4: tira só o disco da esfera; a aura de fora da imagem fica no fundo (é a aura verdadeira)
                cv2.circle(mk, (int(cx), int(cy)), int(r * float(el["v3"]["raioBorda"]) * 1.02), 255, -1)
            else:
                cv2.circle(mk, (int(cx), int(cy)), int(r * (1.03 if modo != "fiel" else 1.12)), 255, -1)
        elif tipo in ("trajetoria", "orbita", "painel", "info", "nuvem", "area"):
            pass
        else:
            pd = 0.12 * b[3] if tipo in ("botao", "campo", "botao_icone") else 0.08 * b[3]
            cv2.rectangle(mk, (int(b[0] - pd), int(b[1] - pd)), (int(b[0] + b[2] + pd), int(b[1] + b[3] + pd)), 255, -1)
        if tipo not in ("cartao", "nuvem", "area"):
            mascara_total |= mk
        remover = {"fiel": ("esfera", "seta", "botao", "botao_icone", "campo"),
                   "misto": ("esfera", "seta", "botao", "botao_icone", "campo"),
                   "recriado": ("esfera", "seta", "botao", "botao_icone", "campo", "texto")}[modo]
        # texto só é refeito quando a leitura é boa e não é um título decorativo gigante
        texto_refazer = tipo == "texto" and modo == "recriado" and el.get("conf", 0) >= 70 and \
            (el.get("texto_h") or 0) * W < 0.045 * H and len(el.get("texto") or "") >= 2
        if tipo == "texto" and not texto_refazer:
            remover = ()
        if tipo == "seta" and el.get("curva") and el.get("manual"):
            mk[:] = 0           # seta desenhada por cima: não tira nada do fundo
        # (13/11, Douglas) botão que mantém o desenho é uma CAMADA por cima: a cópia exata fica sobre a própria imagem,
        # então o fundo NÃO é apagado nem borrado em volta (o borrão grande em volta dos botões vinha daqui).
        if tipo in ("botao", "botao_icone") and el.get("manter_desenho", True):
            remover = ()
        if tipo in remover:
            mascara_uso |= mk

        estilo_pos = lambda bb: "left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%" % (
            bb[0] / W * 100, bb[1] / H * 100, bb[2] / W * 100, bb[3] / H * 100)

        def salvar_sprite(forma_fn, pad):
            x0, y0, x1, y1 = _recorte(img, b, pad)
            rec = img[y0:y1, x0:x1]
            forma = forma_fn(rec.shape[0], rec.shape[1], b[0] - x0, b[1] - y0)
            sp = _sprite(rec, forma, pad, vb, escuro)
            arq = "assets/%s.png" % el["id"]
            escrever_imagem(os.path.join(pasta, arq), sp)
            return arq, [x0, y0, x1 - x0, y1 - y0]

        mov = el.get("_mov_fx") or el.get("movimento") or "auto"     # _mov_fx: direção ✨ (não fica gravada no elemento)
        cam_el = _caminho_de(el)
        if cam_el:
            mov = "percurso"
        if mov == "auto" and tipo == "esfera" and modo in ("misto", "recriado") and el.get("r", 0) >= R_V4 and not el.get("planeta") and not el.get("v3_estilo"):
            mov = "fixo"         # esfera V4: o giro é o da malha dentro do canvas; balançar a caixa inteira entortava o disco (bug, 10/11)
        elif mov == "auto" and tipo == "esfera":
            # (17/11, doug: "o planeta balança e não tem nada marcado") automático = PARADO. Antes o automático escolhia
            # escondido "girar3d" (vai e volta 30°) para esfera grande/planeta e "flutuar" para as outras. Movimento agora
            # só o que estiver marcado (lista de movimentos dentro de ✨ efeitos).
            mov = "fixo"
        if mov == "pulsar" and tipo == "esfera" and el.get("planeta"):
            mov = "pulsar-luz"   # (10/11 20:15, Douglas) planeta "pulsar" = PULSO DE LUZ (ele fica do mesmo tamanho, atrás da nuvem)
        atr = 'id="%s" data-tipo="%s" data-nome="%s" data-mov="%s"' % (el["id"], tipo, esc(nome), esc(mov))
        atr += el.get("_fx_attr") or ""
        _fxo = {k: v for k, v in (el.get("fxo") or {}).items() if v not in (None, "", "nenhum")}
        if any(_fxo.get(k) for k in ("passar", "clicar", "sempre", "mouse", "site")):
            atr += " data-fxo='%s'" % esc(json.dumps(_fxo, ensure_ascii=False))     # efeitos de objeto (web/fx_objeto.js)
        atr += ' data-z="%d"' % int(el.get("camada") or Z.get(tipo, 5))
        if tipo == "esfera" and el.get("cx") is not None:
            try:
                atr += ' data-cor="%s" data-esf="[%.4f,%.4f,%.4f]"' % (el.get("cor_esfera") or _cor_esfera(img, el["cx"] * W, el["cy"] * H, el["r"] * W),
                                                                    float(el["cx"]), float(el["cy"]), float(el["r"]))
            except Exception:
                pass
        if el.get("camada"):
            atr += ' data-camada="%d"' % int(el["camada"])
        if el.get("z"):
            atr += ' data-zmais="%d"' % int(el["z"])
        if (el.get("_direcao") or {}).get("nome") == "girar":
            atr += ' data-dir-vel="%.2f" data-dir-sentido="%s"' % (float(el["_direcao"].get("velocidade") or 4), esc(el["_direcao"].get("sentido") or "horario"))
        if cam_el:
            # anda no caminho (item separado) no relógio compartilhado; fase "auto" = começa onde está desenhada
            fz = el.get("percurso_fase")
            atr += " data-perc='%s' data-centro='%s' data-perc-fase='%s'" % (
                esc(cam_el["id"]), json.dumps([el["caixa"][0] + el["caixa"][2] / 2, el["caixa"][1] + el["caixa"][3] / 2]),
                "auto" if fz in (None, "", "auto") else "%.4f" % float(fz))
            if el.get("percurso_na_frente"):
                atr += ' data-perc-tras="0"'      # (11/11) padrão = passa POR TRÁS dos botões/objetos; isto liga "na frente"
        fs = (el.get("texto_h") or 0.012) * 100 / 0.75  # cqw

        if tipo == "esfera":
            if el.get("absorvida"):
                continue      # esfera pequena que virou satélite em órbita da esfera grande
            r = el["r"] * W
            cx, cy = el["cx"] * W, el["cy"] * H
            extra = " principal" if el.get("principal") else ""
            if el.get("_copia"):
                # (10/11, Douglas) esfera marcada e ACHADA: é a esfera da imagem (recorte exato, com a aura em
                # transparência) que se move — nada de bola opaca refeita com metade do fundo
                # recorte na resolução ORIGINAL (nítido) e só a esfera + a luz redonda dela (sprite_esfera)
                fo_ = img_original.shape[1] / float(W)
                # (10/11 20:15, Douglas) planeta/esfera ATRÁS de nuvem ou de outro planeta: vira camadas. O que está na
                # frente é recortado e vai por cima; a parte escondida dele é refeita com a superfície dele mesmo.
                src_, oc_inf = img_original, None
                try:
                    import oclusao as OC
                    if not el.get("planeta") or el.get("sem_oclusao"):
                        raise StopIteration
                    A_ = (cx * fo_, cy * fo_, r * fo_)
                    outros_ = []
                    for q in els:
                        if q is el or q.get("tipo") != "esfera" or q.get("ignorar") or q.get("cx") is None or q.get("r", 0) < 0.25 * el["r"]:
                            continue
                        B_ = (q["cx"] * W * fo_, q["cy"] * H * fo_, q["r"] * W * fo_)
                        if OC.quem_na_frente(img_original, A_, B_) == "B":
                            outros_.append(B_)
                            el["_atras"] = True
                    oc_inf = OC.achar(img_original, *A_, outros=outros_)
                    if oc_inf and oc_inf["frac"] > 0.01:
                        src_ = OC.reconstruir(img_original, oc_inf)
                        el["oclusao"] = dict(escondido=round(oc_inf["frac"] * 100, 1), nuvem_na_frente=round(oc_inf["frac_frente"] * 100, 1), planetas_na_frente=len(outros_))
                    else:
                        oc_inf = None
                except StopIteration:
                    oc_inf = None
                except Exception:
                    import traceback; traceback.print_exc(); oc_inf = None
                sp_, bbo_, inf_cp = sprite_esfera(src_, cx * fo_, cy * fo_, r * fo_, int(el.get("precisao_recorte") or 0))
                if (not el.get("_parada") and not el.get("planeta") and (el.get("aparencia") or "auto") in ("auto", "limpa")
                        and (cam_el or mov not in ("auto", "fixo"))):
                    try:
                        sp_ = esfera_limpa(src_, cx * fo_, cy * fo_, r * fo_, bbo_, inf_cp)
                        extra += " esfera-limpa"
                    except Exception:
                        import traceback; traceback.print_exc()
                if el.get("_parada"):
                    # fica no lugar: a luz em volta já está no fundo (é a mesma imagem); levar a luz junto dobrava o brilho
                    hh_, ww_ = sp_.shape[:2]
                    yy_, xx_ = np.mgrid[0:hh_, 0:ww_]
                    dd_ = np.hypot(xx_ + bbo_[0] - cx * fo_, yy_ + bbo_[1] - cy * fo_)
                    # (11/11, Douglas: "recorte muito largo, sobreposto com a imagem do outro") só o corpo da esfera:
                    # o anel em volta tinha as bolinhas que agora andam, e a cópia parada as deixava duplicadas
                    rd_ = min(1.0, float(inf_cp.get("disco") or 1.0)) * r * fo_
                    al_ = sp_[..., 3].astype(np.float32) * np.clip((rd_ - dd_) / 1.5 + 0.5, 0, 1)
                    for q_ in els:
                        if q_ is el or q_.get("tipo") != "esfera" or q_.get("cx") is None or _fica_no_lugar(q_):
                            continue
                        dq_ = np.hypot(xx_ + bbo_[0] - q_["cx"] * Wo, yy_ + bbo_[1] - q_["cy"] * Ho)
                        rq_ = max(3.0, float(q_.get("r") or 0.004) * Wo * 1.7)
                        al_ *= np.clip((dq_ - rq_) / (0.5 * rq_) + 0.5, 0, 1)
                    sp_[..., 3] = al_.astype(np.uint8)
                elif oc_inf is not None:
                    sp_ = OC.cortar_halo(sp_, bbo_, oc_inf)
                if oc_inf is not None:
                    if oc_inf["frac_frente"] > 0.004:
                        fp_, fbb_ = OC.frente_png(img_original, oc_inf)
                        if fp_ is not None:
                            arqf_ = "assets/frente_%s.png" % el["id"]
                            escrever_imagem(os.path.join(pasta, arqf_), fp_)
                            zf_ = 2 * int(el.get("camada") or Z.get("esfera", 6)) + 1
                            nodos.append((Z[tipo] + 0.5, '<div class="frente-ocl" aria-hidden="true" data-de="%s" style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;z-index:%d"><img src="%s" alt="" draggable="false"></div>' % (
                                el["id"], fbb_[0] / fo_ / W * 100, fbb_[1] / fo_ / H * 100, fbb_[2] / fo_ / W * 100, fbb_[3] / fo_ / H * 100, zf_, arqf_)))
                el["recorte_info"] = inf_cp
                arq = "assets/%s.png" % el["id"]
                escrever_imagem(os.path.join(pasta, arq), sp_)
                bb = [bbo_[0] / fo_, bbo_[1] / fo_, bbo_[2] / fo_, bbo_[3] / fo_]
                inner = '<img src="%s" alt="%s" draggable="false">' % (arq, esc(el.get("texto") or "esfera"))
                _qt_luz = (el.get("pl_fx") or {}).get("luzinhas") or "nenhuma"
                if el.get("planeta") and ((el.get("movimento") or "") == "pulsar" or _qt_luz != "nenhuma"):
                    # (11/11, Douglas) pulso de luz SÓ no lado que já é claro no planeta (o resto não muda) e umas
                    # piscadinhas bem pequenas no lado escuro ("tem civilização ali")
                    try:
                        inner += _luz_do_planeta(sp_, bbo_, cx * fo_, cy * fo_, r * fo_, el, pasta, so_luzinhas=(el.get("movimento") or "") != "pulsar")
                    except Exception:
                        import traceback; traceback.print_exc()
                extra += " copia-exata"
            elif modo in ("misto", "recriado") and el.get("r", 0) >= R_V4 and not el.get("planeta") and not el.get("v3_estilo"):
                # esfera V4 (fórmula do Douglas): malha 3D fina + símbolo/letra copiados em alta resolução + órbitas
                R = 1.5 * r
                bb = [cx - R, cy - R, 2 * R, 2 * R]
                v3p = el.get("v3") or {}
                cam = el.get("_camadas") or {}
                simb_img = letra_img = None
                # recortes do desenho na resolução ORIGINAL (não na reduzida)
                fo = img_original.shape[1] / float(W)
                cxo, cyo, ro = cx * fo, cy * fo, r * fo
                try:
                    stops_fundo = VZ.perfil_fundo(img_original, cxo, cyo, ro, float(v3p.get("raioBorda", 0.85)))
                except Exception:
                    stops_fundo = v3p.get("bodyStops")
                try:
                    borda4 = VZ.luz_da_borda(img_original, cxo, cyo, ro, float(v3p.get("raioBorda", 0.85)), stops_fundo)
                except Exception:
                    borda4 = None
                mask_desenho = np.zeros(img_original.shape[:2], np.uint8)   # símbolo + letra (os pontos de luz deles já vêm na camada de luz)
                sem_simbolo = (cam.get("_mask_simbolo") is None or cam["_mask_simbolo"].sum() == 0) and                               (cam.get("_mask_letra") is None or cam["_mask_letra"].sum() == 0)
                for nome_c, chave in (("simbolo", "_mask_simbolo"), ("letra", "_mask_letra")):
                    mk_ = cam.get(chave)
                    if nome_c == "simbolo" and (sem_simbolo or el.get("r", 0) < 0.05):
                        # esfera de catálogo (média): o ícone fica no MEIO; a busca de símbolo de esfera grande
                        # (símbolo no alto + letra embaixo) não acha ou acha só o miolo claro
                        full = VZ.mascara_icone_central(img_original, cxo, cyo, ro, float(v3p.get("raioBorda", 0.85)))
                        if mk_ is not None and mk_.sum() > 0:
                            mo = cv2.resize(mk_, (int(round(mk_.shape[1] * fo)), int(round(mk_.shape[0] * fo))), interpolation=cv2.INTER_NEAREST)
                            ox, oy = int(round(cxo - ro * 1.02)), int(round(cyo - ro * 1.02))
                            hh_, ww_ = mo.shape
                            ya, yb = max(0, oy), min(full.shape[0], oy + hh_)
                            xa, xb = max(0, ox), min(full.shape[1], ox + ww_)
                            if yb > ya and xb > xa:
                                full[ya:yb, xa:xb] |= mo[ya - oy:yb - oy, xa - ox:xb - ox]
                        if full.sum() == 0:
                            continue
                    elif mk_ is None or mk_.sum() == 0:
                        continue
                    else:
                        # máscara está no recorte 2r×2r da imagem de análise; leva para a original
                        mo = cv2.resize(mk_, (int(round(mk_.shape[1] * fo)), int(round(mk_.shape[0] * fo))), interpolation=cv2.INTER_NEAREST)
                        full = np.zeros(img_original.shape[:2], np.uint8)
                        ox, oy = int(round(cxo - ro * 1.02)), int(round(cyo - ro * 1.02))
                        hh_, ww_ = mo.shape
                        ya, yb = max(0, oy), min(full.shape[0], oy + hh_)
                        xa, xb = max(0, ox), min(full.shape[1], ox + ww_)
                        if yb > ya and xb > xa:
                            full[ya:yb, xa:xb] = mo[ya - oy:yb - oy, xa - ox:xb - ox]
                    mask_desenho |= full
                    rb_c = float(v3p.get("raioBorda", 0.85))
                    rgba, cb = VZ.camada_emissao(img_original, cxo, cyo, ro, full, rb_c, pad_frac=0.16 if nome_c == "simbolo" else 0.12, stops=stops_fundo, borda=borda4)
                    if rgba is None:
                        continue
                    arq_c = "assets/%s_%s.png" % (el["id"], nome_c)
                    escrever_imagem(os.path.join(pasta, arq_c), rgba)
                    caixa_n = [(cb[0] - (cxo - ro)) / (2 * ro), (cb[1] - (cyo - ro)) / (2 * ro), cb[2] / (2 * ro), cb[3] / (2 * ro)]
                    item = dict(src=arq_c, caixa=caixa_n)
                    # o DESENHO em si (traço) vai por cima de tudo, cópia exata da imagem; a luz/aura continua somada embaixo
                    try:
                        rt, ct = VZ.camada_traco(img_original, cxo, cyo, ro, rb_c, full)
                        if rt is not None:
                            # (10/11, Douglas: "desenhos das esferas ainda borrados") a tela mostra a imagem maior que a
                            # original (monitor maior, zoom, celular) e o navegador amplia com borrão; vai em 2× (Lanczos)
                            # com nitidez leve só na cor, o alpha (traço) ampliado limpo
                            try:
                                big = cv2.resize(rt, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
                                cor_b = big[:, :, :3].astype(np.float32)
                                cor_b = np.clip(cor_b * 1.5 - cv2.GaussianBlur(cor_b, (0, 0), 1.4) * 0.5, 0, 255)
                                rt = np.dstack([cor_b.astype(np.uint8), big[:, :, 3]])
                            except Exception:
                                pass
                            arq_t = "assets/%s_%s_traco.png" % (el["id"], nome_c)
                            escrever_imagem(os.path.join(pasta, arq_t), rt)
                            item["traco"] = dict(src=arq_t, caixa=[(ct[0] - (cxo - ro)) / (2 * ro), (ct[1] - (cyo - ro)) / (2 * ro), ct[2] / (2 * ro), ct[3] / (2 * ro)])
                    except Exception:
                        pass
                    if nome_c == "simbolo":
                        simb_img = item
                    else:
                        letra_img = item
                # (10/11 12:58, REGRA do Douglas: "o desenho no centro é superior, camada mais alta; todo o resto em
                # subcamadas") UMA camada só com o desenho inteiro do meio (símbolo + letra), cópia exata da imagem com
                # alpha suave pelo brilho do traço, por cima de tudo. As camadas de luz do símbolo/letra por baixo saem
                # (somavam brilho borrado em volta) e o recorte por limiar também (cortava o ícone: átomo/estrela
                # viravam miniatura deles mesmos na página 14).
                try:
                    rb_d = float(v3p.get("raioBorda", 0.85))
                    alfa = VZ.alfa_desenho_central(img_original, cxo, cyo, ro, rb_d)
                    if float(alfa.max()) > 0.3:
                        ys_, xs_ = np.nonzero(alfa > 0.02)
                        xa_, ya_, xb_, yb_ = int(xs_.min()), int(ys_.min()), int(xs_.max()) + 1, int(ys_.max()) + 1
                        rgba_d = np.dstack([img_original[ya_:yb_, xa_:xb_], (alfa[ya_:yb_, xa_:xb_] * 255).astype(np.uint8)])
                        big = cv2.resize(rgba_d, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
                        cor_b = big[:, :, :3].astype(np.float32)
                        cor_b = np.clip(cor_b * 1.35 - cv2.GaussianBlur(cor_b, (0, 0), 1.3) * 0.35, 0, 255)
                        arq_dz = "assets/%s_desenho.png" % el["id"]
                        escrever_imagem(os.path.join(pasta, arq_dz), np.dstack([cor_b.astype(np.uint8), big[:, :, 3]]))
                        caixa_d = [(xa_ - (cxo - ro)) / (2 * ro), (ya_ - (cyo - ro)) / (2 * ro), (xb_ - xa_) / (2 * ro), (yb_ - ya_) / (2 * ro)]
                        simb_img = dict(src=None, caixa=caixa_d, traco=dict(src=arq_dz, caixa=caixa_d))
                        letra_img = None
                        el["_desenho_unico"] = True
                        mask_desenho |= ((alfa > 0.35) * 255).astype(np.uint8)
                        for f_ in ("simbolo", "letra", "simbolo_traco", "letra_traco"):
                            fp_ = os.path.join(pasta, "assets", "%s_%s.png" % (el["id"], f_))
                            if os.path.exists(fp_):
                                os.remove(fp_)
                except Exception:
                    import traceback; traceback.print_exc()
                orbs_cfg = []
                for k_, o in enumerate(el.get("_orbitas") or []):
                    s_ = o["sat"]
                    orbs_cfg.append(dict(a=round(o["a"], 3), b=round(o["b"], 3), ang=o["ang"], fase=round(o["fase"], 1), arcos=o.get("arcos", []),
                                         r=round(s_["r"] / r, 4), cor=s_.get("cor"), dur=o.get("dur") or round(9 + (k_ % 5) * 1.7, 1),
                                         sentido=o.get("sentido") or (1 if k_ % 2 == 0 else -1), mini=bool(o.get("mini")),
                                         lum=round(0.85 + 0.15 * ((k_ * 7) % 3) / 2, 2)))
                cfg4 = dict(cor=E3._rgb(v3p.get("colorMain", "#78a0ff")) if isinstance(v3p.get("colorMain"), str) else cor,
                            corClara=E3._rgb(v3p.get("colorLight")) if isinstance(v3p.get("colorLight"), str) else None,
                            raioBorda=float(v3p.get("raioBorda", 0.85)), bodyStops=stops_fundo, glowColor=E3._rgb(v3p["glowColor"]) if v3p.get("glowColor") else None,
                            orbitas=orbs_cfg, semente=i + 1)
                try:
                    mc = VZ.mapa_cores(img_original, cxo, cyo, ro, float(v3p.get("raioBorda", 0.85)))
                    arq_m = "assets/%s_cores.png" % el["id"]
                    # alpha = FORÇA do neon da região (1.0 = normal; a calibração por mimetismo ajusta depois)
                    escrever_imagem(os.path.join(pasta, arq_m), np.dstack([mc, np.full(mc.shape[:2], int(255 / 1.6), np.uint8)]))
                    cfg4["mapaCores"] = arq_m
                    cfg4["mapaForca"] = True
                    # névoa de luz por região (começa apagada; a calibração por mimetismo acende onde falta luz)
                    arq_nv = "assets/%s_nevoa.png" % el["id"]
                    escrever_imagem(os.path.join(pasta, arq_nv), np.zeros((64, 64, 3), np.uint8))
                    cfg4["nevoa"] = arq_nv
                    cfg4["fios"] = [2.0] * 36       # força dos fios de luz concentrada por setor (calibrada depois)
                except Exception:
                    pass
                # medidas finas da própria imagem (mimetismo): pontos de luz nos lugares exatos, luz da borda setor×anel,
                # aro (largura/brancura por setor) e poeira de pontinhos
                rb4 = float(v3p.get("raioBorda", 0.85))
                R4 = ro * rb4
                try:
                    zona = cv2.dilate(mask_desenho, np.ones((max(3, int(R4 * 0.06)) | 1,) * 2, np.uint8))
                    pts4 = []
                    for p_ in VZ.pontos_de_luz(img_original, cxo, cyo, ro, rb4):
                        if p_["d"] > 1.03 or zona[min(zona.shape[0] - 1, int(p_["y"])), min(zona.shape[1] - 1, int(p_["x"]))]:
                            continue
                        pts4.append(dict(x=round((p_["x"] - cxo) / R4, 4), y=round((p_["y"] - cyo) / R4, 4), t=round(p_["tam"] / R4, 4),
                                         i=round(min(1.0, p_["int"] / 120.0), 2), cor=p_["cor"]))
                    cfg4["pontos"] = pts4
                except Exception:
                    pass
                try:
                    if borda4:
                        cfg4["borda"] = borda4
                    cfg4["aro"] = [dict(pos=q["pos"], lb=q["lb"], branco=q["branco"], cor=q["cor"], nucleo=q["nucleo"]) for q in VZ.perfil_aro(img_original, cxo, cyo, ro, rb4, n=24, stops=stops_fundo)]
                    pz = VZ.poeira_de_luz(img_original, cxo, cyo, ro, rb4)
                    cfg4["poeira"] = dict(n=int(min(1500, pz["densidade"] * R4 * R4 * 1.2)), brilho=pz["brilho"])
                except Exception:
                    pass
                # pulso de luz por trás quando a imagem tem aura/raios fortes em volta (10/11, página 20)
                try:
                    pl = VZ.pulso_de_tras(img_original, cxo, cyo, ro, float(v3p.get("raioBorda", 0.85)))
                    if pl or (el.get("_direcao") or {}).get("nome") == "pulsar":
                        cfg4["pulso"] = pl or dict(c1=list(cfg4.get("cor") or [200, 200, 255]), c2=[255, 255, 255], forca=0.7)
                except Exception:
                    pass
                # direção marcada pelo usuário (ferramenta ✨ Efeitos ou coluna movimento): sentido, velocidade, parada
                dg = el.get("_direcao") or {}
                if el.get("movimento") == "nenhum" or dg.get("nome") == "parado":
                    cfg4["parada"] = 1
                elif dg.get("nome") == "girar":
                    cfg4["sentido"] = -1 if dg.get("sentido") == "anti" else 1
                    cfg4["velocidade"] = round(0.2 + float(dg.get("velocidade") or 5) * 0.36, 2)     # 1..10 → ~0,56..3,8 (1 = volta em 90 s)
                letra_txt = el.get("texto") if (el.get("texto") and len(el["texto"]) == 1 and not el.get("_desenho_unico")) else None
                inner = E3.html_v4(cfg4, r / W * 100, simb_img, letra_img, letra_txt, cam.get("caixa_letra"))
                extra += " vetor v4"
                el["v4"] = dict(orbitas=orbs_cfg, simbolo=bool(simb_img), letra=bool(letra_img))
            elif modo in ("misto", "recriado"):
                # esfera no esquema do Editor V3 (7 camadas CSS + satélites) + detalhe luminoso vetorizado por cima
                R = 1.5 * r
                bb = [cx - R, cy - R, 2 * R, 2 * R]
                det = ""
                if not el.get("sem_detalhe"):
                    cam = el.get("_camadas")
                    if cam:
                        v3p = el.get("v3") or {}
                        letra_txt = el.get("texto") if (el.get("texto") and len(el["texto"]) == 1 and el["texto"].isalnum() and el.get("editado")) else None
                        det = E3.svg_camadas(cam, rede_master, v3p.get("colorMain", "#ffffff"), v3p.get("colorLight", "#ffffff"),
                                             float(v3p.get("raioBorda", 1.0)), letra_txt)
                    else:
                        try:
                            det = VZ.svg_detalhe(img, cx, cy, r)
                        except Exception:
                            det = ""
                orb_svg = ""
                if el.get("_orbitas") and not el.get("sem_orbitas"):
                    orb_svg = E3.svg_orbitas(el["_orbitas"], (el.get("v3") or {}).get("colorLight", "#ffffff"))
                inner = E3.html(el.get("v3") or {}, el.get("v3_sats") or [], r / W * 100, det, orbitas_svg=orb_svg)
                # o detalhe cobre o círculo achado; a esfera de verdade é menor (raioBorda): encolhe o detalhe junto
                rb_ = float((el.get("v3") or {}).get("raioBorda", 1.0))
                if det and abs(rb_ - 1.0) > 0.02:
                    inner = inner.replace('class="v3l v3-detalhe" style="inset:0;', 'class="v3l v3-detalhe" style="inset:%.2f%%;' % ((1 - 1 / rb_) * 50 if rb_ > 1 else -(1 / rb_ - 1) * 50))
                extra += " vetor v3"
            else:
                pad = r * 0.35
                def forma_c(h, w, ox, oy, r=r):
                    m = np.zeros((h, w), np.uint8)
                    cv2.circle(m, (int(ox + r), int(oy + r)), int(r * 1.02), 1, -1)
                    return m
                arq, bb = salvar_sprite(forma_c, pad)
                inner = '<img src="%s" alt="%s" draggable="false">' % (arq, esc(el.get("texto") or "esfera"))
            # (11/11, douglas) esfera NÃO reage a clique por padrão (sem contorno, sem seleção, sem aumentar no mouse):
            # só faz o efeito dela. Só vira clicável se tiver ação: link para página, ação de clique ou efeito de mouse/clique.
            _fx_e = el.get("fxo") or {}
            _clic = bool(el.get("link_pagina") or el.get("acao") or el.get("link") or el.get("clicavel")
                         or _fx_e.get("clicar") or _fx_e.get("passar") or _fx_e.get("mouse") or _fx_e.get("site") == "clique_vai")
            _int_e = ' role="button" tabindex="0" data-clicavel' if _clic else ' aria-hidden="true"'
            nodos.append((Z[tipo] - (0.2 if el.get("_atras") else 0), '<div class="el esfera%s%s" %s%s aria-label="%s" style="%s;--ent:%ss;--c:%s;--fase:%.2fs"><div class="mov">%s</div></div>' % (
                extra, "" if _clic else " sem-reacao", atr, _int_e, esc(el.get("texto") or "esfera"), estilo_pos(bb), ent, rgb(cor), (i * 0.37) % 3, inner)))

        elif tipo in ("botao", "botao_icone", "campo"):
            raio = (el.get("raio_borda") or 0.01) * W
            # (10/11, Douglas: "o botão Iniciar Jornada ficou borrado; o desenho e o texto têm que ser mantidos")
            # botão marcado/editado = o DESENHO e o TEXTO da imagem, intactos (luz, brilho e design do texto), em alta
            # resolução (recorte da original + 2× Lanczos). O botão continua um <button> de verdade, clicável. Refazer em
            # CSS só quando o usuário desmarcar "manter desenho" no painel do item.
            # No modo recriado, controles do DOM podem usar CSS medido,
            # mas a escolha explícita de manter desenho continua prioritária.
            css_dom = estilo_dom(el, img_original.shape[1]) if modo == "recriado" else ""
            manter_desenho = tipo in ("botao", "botao_icone") and el.get("manter_desenho", not bool(css_dom))
            if manter_desenho:
                fo = img_original.shape[1] / float(W)
                pad = max(2.0, 0.10 * b[3])
                x0 = int(max(0, math.floor((b[0] - pad) * fo))); y0 = int(max(0, math.floor((b[1] - pad) * fo)))
                x1 = int(min(img_original.shape[1], math.ceil((b[0] + b[2] + pad) * fo)))
                y1 = int(min(img_original.shape[0], math.ceil((b[1] + b[3] + pad) * fo)))
                rec = img_original[y0:y1, x0:x1]
                if rec.size:
                    # (13/11, Douglas) a forma real do botão (borda e cantos medidos), não um círculo/pílula chutado
                    fx_, fy_, fw_, fh_, fr_, fc_ = ajustar_forma_botao(rec, b[0] * fo - x0, b[1] * fo - y0, b[2] * fo, b[3] * fo,
                                                                       raio * fo if el.get("raio_medido") else None)
                    el["forma_medida"] = dict(raio_rel=round(fr_ / max(1.0, min(fw_, fh_)), 3), confianca=fc_)
                    if fc_ < 0.25 and _raio_padrao_botoes.get("rel"):
                        fr_ = _raio_padrao_botoes["rel"] * min(fw_, fh_)      # medição fraca: usa o padrão dos outros botões da página
                    forma = _forma_retangulo(rec.shape[0], rec.shape[1], fx_, fy_, fw_, fh_, fr_)
                    sp = _sprite(rec, forma, pad * fo, vb, escuro)
                    try:
                        # 2× (Lanczos) para o navegador não borrar quando a tela é maior/mais nítida
                        sp = cv2.resize(sp, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
                    except Exception:
                        pass
                    arq = "assets/%s.png" % el["id"]
                    escrever_imagem(os.path.join(pasta, arq), sp)
                    bb = [x0 / fo, y0 / fo, (x1 - x0) / fo, (y1 - y0) / fo]
                    # (01/12, regras gerais das marcações do doug) o efeito vai no OBJETO: foto cresce dentro da moldura,
                    # ícone de cartão (ícone + texto) cresce e brilha; botão comum sobe e brilha (efeito_objeto_botao.py)
                    fx_cls, extra_ic = "", ""
                    if tipo == "botao" and op.get("efeito_no_objeto", True):
                        try:
                            import efeito_objeto_botao as _EOB
                            # decidido antes por FAMÍLIA (botões iguais = mesmo efeito); sem família, o próprio recorte
                            qual, rel_ = el.get("_fx_obj") or (None, None)
                            icx = None
                            if qual is None:
                                qual, icx = _EOB.classificar(rec, fx_, fy_, fw_, fh_)
                            elif qual == "icone" and rel_:
                                icx = (fx_ + rel_[0] * fw_, fy_ + rel_[1] * fh_, rel_[2] * fw_, rel_[3] * fh_)
                            if qual == "foto":
                                fx_cls = " fx-foto"
                            elif qual == "icone" and icx:
                                ix_, iy_, iw_, ih_ = [int(v) for v in icx]
                                ic = rec[iy_:iy_ + ih_, ix_:ix_ + iw_]
                                if ic.size:
                                    bgc = _EOB._fundo(rec[int(fy_):int(fy_ + fh_), int(fx_):int(fx_ + fw_)],
                                                      np.full((max(1, int(fh_)), max(1, int(fw_))), 255, np.uint8))
                                    al = (np.abs(ic.astype(np.int16) - bgc.astype(np.int16)).max(2) > 30).astype(np.uint8) * 255
                                    al = cv2.GaussianBlur(cv2.dilate(al, np.ones((3, 3), np.uint8)), (0, 0), 1.0)
                                    ic4 = cv2.cvtColor(ic, cv2.COLOR_BGR2BGRA)
                                    ic4[:, :, 3] = al
                                    ic4 = cv2.resize(ic4, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
                                    arq_ic = "assets/%s_ic.png" % el["id"]
                                    escrever_imagem(os.path.join(pasta, arq_ic), ic4)
                                    rw_, rh_ = float(x1 - x0), float(y1 - y0)
                                    extra_ic = '<span class="btn-icone" aria-hidden="true" style="left:%.3f%%;top:%.3f%%;width:%.3f%%;height:%.3f%%;background-image:url(%s)"></span>' % (
                                        100 * ix_ / rw_, 100 * iy_ / rh_, 100 * iw_ / rw_, 100 * ih_ / rh_, arq_ic)
                                    fx_cls = " fx-icone"
                        except Exception:
                            import traceback; traceback.print_exc()
                    inner = '<button class="botao-img" type="button" aria-label="%s"><img src="%s" alt="" draggable="false"></button>' % (
                        esc(el.get("texto") or "botão"), arq)
                    nodos.append((Z[tipo], '<div class="el botao%s%s" %s data-clicavel style="%s;--ent:%ss;--c:%s"><div class="mov">%s%s</div></div>' % (
                        " icone" if tipo == "botao_icone" else "", fx_cls, atr, estilo_pos(bb), ent, rgb(cor), inner, extra_ic)))
                    continue
            # botão que o usuário mandar refazer: CSS medido + ícone vetorizado
            recriar = modo in ("misto", "recriado")
            if recriar and tipo == "botao_icone":
                bb = b
                st = estilo_medido(img, b, raio, None, None, W, fs)
                if css_dom:
                    st += ";" + css_dom
                if (el.get("efeito_aprendido") or {}).get("receita_css"):      # (12/11) efeito aprendido (simulado e conferido no navegador)
                    st += ";" + el["efeito_aprendido"]["receita_css"]
                ix0, iy0, ix1, iy1 = _recorte(img, b, -max(1.0, 0.1 * min(b[2], b[3])))
                rec = img[iy0:iy1, ix0:ix1]
                icone = ""
                if rec.size:
                    hv = rec.max(axis=2).astype(np.float32)
                    regiao = cv2.dilate((hv > min(230, np.median(hv) + 45)).astype(np.uint8), np.ones((3, 3), np.uint8))
                    dts, gs, _ = VZ.tracar_camadas(rec, regiao, k=8, eps=0.5, area_min=2, brilho_glow=0.55, prefixo="i")
                    if gs:
                        icone = '<svg class="icone-btn" viewBox="0 0 %d %d" style="height:78%%;width:auto" aria-hidden="true"><defs>%s</defs>%s</svg>' % (
                            rec.shape[1], rec.shape[0], dts, gs)
                inner = '<button class="botao-css so-icone" type="button" aria-label="%s" style="%s">%s</button>' % (esc(nome), st, icone)
            elif recriar:
                bb = b
                tcx = None
                if el.get("texto_caixa"):
                    tq = el["texto_caixa"]
                    tcx = [tq[0] * W, tq[1] * H, tq[2] * W, tq[3] * H]
                st = estilo_medido(img, b, raio, tcx, el.get("cor_texto"), W, fs)
                if css_dom:
                    st += ";" + css_dom
                if (el.get("efeito_aprendido") or {}).get("receita_css"):      # (12/11) efeito aprendido (simulado e conferido no navegador)
                    st += ";" + el["efeito_aprendido"]["receita_css"]
                classes_lib = ""
                if op["base"] == "tailwind":
                    classes_lib = " transition duration-300 ease-out hover:-translate-y-0.5 hover:brightness-125 active:scale-95 focus-visible:ring-2 focus-visible:ring-white/70"
                elif op["base"] == "bootstrap":
                    classes_lib = " btn"
                if tipo == "campo":
                    inner = '<input class="campo-css%s" type="%s" placeholder="%s" aria-label="%s" style="%s">' % (
                        " form-control" if op["base"] == "bootstrap" else "", tipo_input(el), esc(el.get("texto")), esc(el.get("texto")), st)
                    nodos.append((Z[tipo], '<div class="el campo" %s style="%s;--ent:%ss"><div class="mov">%s</div></div>' % (atr, estilo_pos(bb), ent, inner)))
                    continue
                seta = '<span class="seta-fim" aria-hidden="true">→</span>' if el.get("seta_no_fim") else ""
                tip = ' data-bs-toggle="tooltip" title="%s"' % esc(el.get("texto")) if op["base"] == "bootstrap" else ""
                icone = ""
                tc = el.get("texto_caixa")
                if tc:
                    tx, ty, tw, th = tc[0] * W, tc[1] * H, tc[2] * W, tc[3] * H
                    folga = tx - b[0]
                    if folga > 0.9 * b[3]:
                        esq, dir_ = b[0] + 0.3 * b[3], tx - 0.15 * th
                        s = min(b[3] * 0.78, dir_ - esq)
                        cyy = b[1] + b[3] / 2
                        ib = [(esq + dir_) / 2 - s / 2, cyy - s / 2, s, s]
                        ix0, iy0, ix1, iy1 = _recorte(img, ib, 0)
                        rec = img[iy0:iy1, ix0:ix1]
                        if rec.size:
                            # ícone vetorizado em camadas (só os traços claros; o fundo do botão vem do CSS)
                            hv = rec.max(axis=2).astype(np.float32)
                            regiao = (hv > min(235, np.median(hv) + 55)).astype(np.uint8)
                            regiao = cv2.dilate(regiao, np.ones((3, 3), np.uint8))
                            dts, gs, _ = VZ.tracar_camadas(rec, regiao, k=8, eps=0.5, area_min=2, brilho_glow=0.55, prefixo="i")
                            if gs:
                                icone = '<svg class="icone-btn" viewBox="0 0 %d %d" style="height:%.3fcqw;width:%.3fcqw" aria-hidden="true"><defs>%s</defs>%s</svg>' % (
                                    rec.shape[1], rec.shape[0], s / W * 100, s / W * 100, dts, gs)
                inner = '<button class="botao-css%s%s" type="button" style="%s"%s>%s<span class="rotulo">%s</span>%s</button>' % (
                    classes_lib, " tem-seta" if seta and icone else "", st, tip, icone, esc(el.get("texto") or ""), seta)
            else:
                pad = max(4.0, 0.22 * b[3])
                def forma_r(h, w, ox, oy, raio=raio):
                    return _forma_retangulo(h, w, ox, oy, b[2], b[3], raio)
                arq, bb = salvar_sprite(forma_r, pad)
                classes_lib = ""
                if op["base"] == "tailwind":
                    classes_lib = " transition duration-300 ease-out hover:-translate-y-0.5 active:scale-95"
                if tipo == "campo":
                    inner = '<img src="%s" alt="" draggable="false"><input class="campo-sobre" type="%s" aria-label="%s" style="--bg:%s;font-size:%.3fcqw">' % (
                        arq, tipo_input(el), esc(el.get("texto")), rgb(el.get("cor_fundo") or [20, 20, 30]), fs)
                    nodos.append((Z[tipo], '<div class="el campo fiel" %s style="%s;--ent:%ss;--pad:%.2f%%"><div class="mov">%s</div></div>' % (
                        atr, estilo_pos(bb), ent, pad / bb[2] * 100, inner)))
                    continue
                inner = '<button class="botao-img%s" type="button" aria-label="%s"><img src="%s" alt="" draggable="false"></button>' % (
                    classes_lib, esc(el.get("texto") or "botão"), arq)
            nodos.append((Z[tipo], '<div class="el botao%s" %s data-clicavel style="%s;--ent:%ss;--c:%s"><div class="mov">%s</div></div>' % (
                " icone" if tipo == "botao_icone" else "", atr, estilo_pos(bb), ent, rgb(cor), inner)))

        elif tipo == "seta" and el.get("curva"):
            # seta desenhada/ajustada pelo usuário: curva (início, controle, fim) em código, com ponta e luz correndo
            VBW, VBH = 1000.0, 1000.0 * H / W
            (ax, ay), (qx, qy), (bx_, by_) = [(p_[0] * VBW, p_[1] * VBH) for p_ in el["curva"]]
            esp = float(el.get("espessura") or 3) * (VBW / 1000)
            cs = el.get("cor_seta") or ("#%02x%02x%02x" % tuple(cor))
            # ponta: tangente no fim da curva quadrática
            tx, ty = bx_ - qx, by_ - qy
            L = math.hypot(tx, ty) or 1
            tx, ty = tx / L, ty / L
            ph = max(6.0, esp * 3.2)
            p1 = (bx_ - ph * tx + ph * 0.6 * -ty, by_ - ph * ty + ph * 0.6 * tx)
            p2 = (bx_ - ph * tx - ph * 0.6 * -ty, by_ - ph * ty - ph * 0.6 * tx)
            caminho = "M%.1f %.1f Q%.1f %.1f %.1f %.1f" % (ax, ay, qx, qy, bx_, by_)
            dur = max(1.5, 10 - float(el.get("velocidade") or 5))
            svg.append('<g class="seta-curva" style="--c:%s"><path class="seta-corpo" d="%s" stroke-width="%.1f"/>'
                       '<path class="seta-luz" d="%s" stroke-width="%.1f" style="animation-duration:%.1fs"/>'
                       '<polygon class="seta-ponta" points="%.1f,%.1f %.1f,%.1f %.1f,%.1f"/></g>' % (
                           cs, caminho, esp, caminho, esp * 0.6, dur, bx_, by_, p1[0], p1[1], p2[0], p2[1]))
            continue

        elif tipo == "seta":
            pad = max(4.0, 0.25 * max(b[2], b[3]))
            x0, y0, x1, y1 = _recorte(img, b, pad)
            rec = img[y0:y1, x0:x1]
            hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV)
            forma = (((hsv[:, :, 2] > 165) & (hsv[:, :, 1] > 60)) | (hsv[:, :, 2] > 215)).astype(np.uint8)
            d = el.get("dados") or {"dx": 1, "dy": 0}
            if modo in ("misto", "recriado"):
                dts, gs, _ = VZ.tracar_camadas(rec, cv2.dilate(forma, np.ones((3, 3), np.uint8)), k=6, eps=0.5, area_min=2, brilho_glow=0.5, prefixo="s")
                inner = '<svg viewBox="0 0 %d %d" style="width:100%%;height:100%%;overflow:visible" aria-hidden="true"><defs>%s</defs>%s</svg>' % (rec.shape[1], rec.shape[0], dts, gs)
            else:
                sp = _sprite(rec, forma, pad, vb, escuro)
                arq = "assets/%s.png" % el["id"]
                escrever_imagem(os.path.join(pasta, arq), sp)
                inner = '<img src="%s" alt="seta" draggable="false">' % arq
            nodos.append((Z[tipo], '<div class="el seta" %s style="%s;--ent:%ss;--dx:%.1f%%;--dy:%.1f%%"><div class="mov">%s</div></div>' % (
                atr, estilo_pos([x0, y0, x1 - x0, y1 - y0]), ent, d["dx"] * 14, d["dy"] * 14, inner)))

        elif tipo == "area":
            # área marcada pelo usuário: um grupo (o que está dentro continua sendo o que é); acende de leve no hover
            nodos.append((Z[tipo], '<div class="el area" %s aria-label="%s" style="%s;--ent:%ss;--c:%s"></div>' % (
                atr, esc(nome), estilo_pos(b), ent, rgb(cor))))

        elif tipo in ("trajetoria", "orbita"):
            d = el.get("dados") or {}
            VBW, VBH = 1000.0, 1000.0 * H / W
            if tipo == "orbita" and "cx" in d:
                t = math.radians(d.get("ang", 0))
                pts = []
                for k in range(65):
                    a = 2 * math.pi * k / 64
                    u, v = d["rx"] * W * math.cos(a), d["ry"] * H * math.sin(a)
                    xx = d["cx"] * W + u * math.cos(t) - v * math.sin(t)
                    yy = d["cy"] * H + u * math.sin(t) + v * math.cos(t)
                    pts.append((xx / W * VBW, yy / H * VBH))
                caminho = "M" + " L".join("%.1f %.1f" % p for p in pts) + " Z"
            else:
                ps = d.get("pontos") or []
                if len(ps) < 2:
                    continue
                caminho = "M" + " L".join("%.1f %.1f" % (p[0] * VBW, p[1] * VBH) for p in ps)
            dur = 5 + (i % 5)
            svg.append('<path class="fluxo" d="%s" style="--c:%s"/><circle class="cometa" r="4" fill="%s"><animateMotion dur="%ds" repeatCount="indefinite" path="%s"/></circle>' % (
                caminho, rgb(cor), rgb(clarear(cor, 0.4)), dur, caminho))

        elif tipo == "info":
            continue      # área de informação: fica como está no fundo, não é clicável

        elif tipo == "nuvem":
            continue      # só marca onde há nuvem (para os relâmpagos)

        elif tipo == "particula":
            if el.get("absorvida"):
                continue      # virou mini esfera em órbita da esfera V3
            r = el["r"] * W
            cx, cy = el["cx"] * W, el["cy"] * H
            nodos.append((Z[tipo], '<div class="el particula" aria-hidden="true" style="%s;--c:%s;--fase:%.2fs"></div>' % (
                estilo_pos([cx - 2 * r, cy - 2 * r, 4 * r, 4 * r]), rgb(cor), (i * 0.53) % 4)))

        elif tipo == "cartao":
            raio = (el.get("raio_borda") or 0.01) * W
            if modo == "recriado":
                st = "background:%s;border:1.5px solid %s;" % (rgb(el.get("cor_fundo") or [20, 20, 40], 0.85), rgb(cor, 0.8)) + estilo_dom(el, img_original.shape[1])
            else:
                st = ""
            # (01/12, item 6 do doug: "era apenas uma animação na imagem dela e não do contêiner") cartão que é FOTO:
            # a foto (recorte da imagem, 2× Lanczos) cresce dentro da moldura ao passar o mouse
            foto_c, cls_c = "", ""
            if op.get("efeito_no_objeto", True) and (el.get("_fx_obj") or [None])[0] == "foto" and modo != "recriado":
                try:
                    fo_c = img_original.shape[1] / float(W)
                    cx0, cy0 = int(max(0, b[0] * fo_c)), int(max(0, b[1] * fo_c))
                    cx1 = int(min(img_original.shape[1], (b[0] + b[2]) * fo_c)); cy1 = int(min(img_original.shape[0], (b[1] + b[3]) * fo_c))
                    rc_ = img_original[cy0:cy1, cx0:cx1]
                    if rc_.size:
                        arq_c = "assets/%s_foto.png" % el["id"]
                        escrever_imagem(os.path.join(pasta, arq_c), cv2.resize(rc_, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4))
                        foto_c = '<span class="cartao-foto"><img src="%s" alt="" draggable="false"></span>' % arq_c
                        cls_c = " fx-foto"
                except Exception:
                    import traceback; traceback.print_exc()
            nodos.append((Z[tipo], '<div class="el cartao%s" %s role="button" tabindex="0" data-clicavel aria-label="%s" style="%s;--ent:%ss;--c:%s;border-radius:%.3fcqw;%s">%s</div>' % (
                cls_c, atr, esc(el.get("texto") or "cartão"), estilo_pos(b), ent, rgb(cor), raio / W * 100, st, foto_c)))

        elif tipo == "painel":
            if modo != "recriado":
                continue
            raio = (el.get("raio_borda") or 0.01) * W
            nodos.append((Z[tipo], '<div class="el painel" %s style="%s;--ent:%ss;--c:%s;--bg:%s;border-radius:%.3fcqw;%s"></div>' % (
                atr, estilo_pos(b), ent, rgb(cor, 0.75),
                rgb(el.get("cor_fundo") or [15, 15, 30], 0.35 if el["caixa"][2] * el["caixa"][3] > 0.2 else 0.88), raio / W * 100, estilo_dom(el, img_original.shape[1]))))

        elif tipo == "texto":
            st = "%s;font-size:%.3fcqw" % (estilo_pos(b), fs)
            if texto_refazer:
                c = el.get("cor") or [255, 255, 255]
                nodos.append((Z[tipo], '<div class="el texto real" %s style="%s;--ent:%ss;color:%s;--c:%s">%s</div>' % (
                    atr, st.replace("font-size:", "--fs:"), ent, rgb(c), rgb(c, 0.6), esc(el.get("texto")))))
            elif op.get("texto_selecionavel", True) and not _tapa_clique(el, els):
                # (30/11, doug: "os corações não mudam quando clicados") a camada de texto invisível ficava por CIMA dos
                # botões (um "al" lido errado cobria o cartão inteiro e o coração): texto em cima de botão não entra nela
                textos_sel.append('<div class="texto-sel" style="%s">%s</div>' % (st, esc(el.get("texto"))))

    # motor da esfera 3D (vai junto com o site)
    try:
        shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "esfera3d.js"), os.path.join(pasta, "assets", "esfera3d.js"))
    except Exception:
        pass
    # ---------- fundo
    # intocado: nada é apagado ali (o fundo fica o da imagem)
    for c in _intocadas:
        x0_, y0_, x1_, y1_ = int(c[0] * W), int(c[1] * H), int((c[0] + c[2]) * W) + 1, int((c[1] + c[3]) * H) + 1
        mascara_uso[y0_:y1_, x0_:x1_] = 0
        mascara_total[y0_:y1_, x0_:x1_] = 0
    # manter por cima: cópia exata da imagem (resolução cheia, 2×) na camada mais alta, sem nada por cima
    Hf_, Wf_ = img_original.shape[:2]
    for e_ in els:
        if e_["tipo"] != "manter":
            continue
        try:
            x, y, w, h = [float(v) for v in e_["caixa"]]
            x0_, y0_, x1_, y1_ = max(0, int(x * Wf_)), max(0, int(y * Hf_)), min(Wf_, int((x + w) * Wf_) + 1), min(Hf_, int((y + h) * Hf_) + 1)
            rec_ = img_original[y0_:y1_, x0_:x1_]
            if rec_.size == 0:
                continue
            import efeitos as FX_
            a_ = FX_.forma_da_selecao(e_, rec_.shape[1], rec_.shape[0])
            if a_ is None:
                a_ = np.ones(rec_.shape[:2], np.float32)
                b_ = max(1, int(min(rec_.shape[:2]) * 0.04))          # borda bem fina e suave (não vira "placa")
                a_[:b_, :] *= np.linspace(0, 1, b_)[:, None]; a_[-b_:, :] *= np.linspace(1, 0, b_)[:, None]
                a_[:, :b_] *= np.linspace(0, 1, b_)[None, :]; a_[:, -b_:] *= np.linspace(1, 0, b_)[None, :]
            big_ = _copia_2x(rec_, np.clip(a_, 0, 1) * 255)      # (17/11) pixels exatos, borda suave
            arq_ = "assets/manter_%s.png" % e_["id"]
            escrever_imagem(os.path.join(pasta, arq_), big_)
            # (10/11) o desenho mantido também pode ganhar efeitos (animar o desenho): passar, clicar, o tempo todo, mouse
            _fx = {k: v for k, v in (e_.get("fxo") or {}).items() if v not in (None, "", False)}
            _tem_fx = any(_fx.get(k) for k in ("passar", "clicar", "sempre", "mouse", "site"))
            _int = _tem_fx and any(_fx.get(k) for k in ("passar", "clicar", "mouse"))
            nodos.append((40, '<div class="el manter-cima" id="%s" data-tipo="manter"%s style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;z-index:40;pointer-events:%s"><div class="mov"><img src="%s" alt="" draggable="false" style="width:100%%;height:100%%;display:block"></div></div>' % (
                e_["id"], (" data-fxo='%s'" % html.escape(json.dumps(_fx, ensure_ascii=False), quote=True)) if _tem_fx else "",
                x0_ / Wf_ * 100, y0_ / Hf_ * 100, (x1_ - x0_) / Wf_ * 100, (y1_ - y0_) / Hf_ * 100, "auto" if _int else "none", arq_)))
        except Exception:
            import traceback; traceback.print_exc()
    fundo = extrair_fundo(img, mascara_uso) if op.get("extrair_fundo", True) else img
    # esfera da imagem que passou a andar: o lugar dela é reconstruído pelo APAGADOR (halo tirado, linha da órbita
    # continuada por dentro, textura copiada da vizinhança) — não fica mancha nem buraco borrado
    _apagadas_mov = []
    for e_ in els:
        _sai_ = (e_.get("tipo") == "esfera" and e_.get("cx") is not None and not e_.get("ignorar")
                 and ((e_.get("_copia") and not e_.get("_parada")) or not _fica_no_lugar(e_)))
        if _sai_:
            _apagadas_mov.append(e_)
            try:
                import apagador as APG
                if e_["r"] * W > 45:      # esfera grande: o apagador detalhado leva minutos; preenchimento rápido pelo entorno
                    fb_ = fundo if fundo is not img else img.copy(); mk_ = np.zeros(fb_.shape[:2], np.uint8)
                    cv2.circle(mk_, (int(e_["cx"] * W), int(e_["cy"] * H)), int(e_["r"] * W * 1.08) + 2, 255, -1)
                    fs_ = 0.35; pq_ = cv2.resize(fb_, None, fx=fs_, fy=fs_, interpolation=cv2.INTER_AREA)
                    mq_ = cv2.dilate(cv2.resize(mk_, (pq_.shape[1], pq_.shape[0]), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8))
                    ch_ = cv2.resize(cv2.inpaint(pq_, mq_, 6, cv2.INPAINT_TELEA), (fb_.shape[1], fb_.shape[0]), interpolation=cv2.INTER_CUBIC)
                    al_ = cv2.GaussianBlur(mk_.astype(np.float32) / 255.0, (0, 0), 3)[..., None]
                    fundo = (fb_.astype(np.float32) * (1 - al_) + ch_.astype(np.float32) * al_).astype(np.uint8); e_["apagado_com"] = {"tecnica": "telea_rapido"}
                else:
                    _hal = float((e_.get("recorte_info") or {}).get("halo") or 1.35)
                    _niv = int(e_.get("precisao_recorte") or 0)
                    # buraco = só a esfera e um pouco da luz (o resto do halo o apagador tira medindo por anel).
                    # buraco maior piorava (mancha escura): medido em 10/11 na esfera m25 do Douglas.
                    _fat = min(1.4, max(1.12, 1.0 + (_hal - 1.0) * 0.35 + (0.06 if _niv >= 2 else 0)))
                    fundo, inf_ = APG.apagar_circulo(fundo if fundo is not img else img.copy(), e_["cx"] * W, e_["cy"] * H, e_["r"] * W,
                                                     fator=_fat, devolver_info=True, forcar=_niv if _niv > 0 else None)
                    inf_["fator"] = round(_fat, 2)
                    e_["apagado_com"] = inf_
            except Exception:
                import traceback; traceback.print_exc()
    # (17/11, doug) PINCEL MÁGICO AUTOMÁTICO no lugar de cada esfera que saiu: limpa o que sobrou do apagador (borrão,
    # cópia fraca, linha grossa) com a mesma técnica do pincel; só fica onde o lugar ficar mais parecido com o entorno.
    if _apagadas_mov and op.get("pincel_automatico", True):
        try:
            import sumir as SM

            def _nota_lugar(fb, cx, cy, R):
                Hh, Ww = fb.shape[:2]
                y0, y1, x0, x1 = max(0, int(cy - 2.4 * R)), min(Hh, int(cy + 2.4 * R) + 1), max(0, int(cx - 2.4 * R)), min(Ww, int(cx + 2.4 * R) + 1)
                rc = cv2.cvtColor(fb[y0:y1, x0:x1], cv2.COLOR_BGR2LAB).astype(np.float32)
                yy, xx = np.mgrid[y0:y1, x0:x1]
                dd = np.hypot(xx - cx, yy - cy)
                dentro, anel = rc[dd <= R], rc[(dd > R * 1.25) & (dd <= R * 2.3)]
                if len(dentro) < 4 or len(anel) < 4:
                    return 0.0
                return float(np.linalg.norm(dentro.mean(0) - anel.mean(0)) + 0.5 * abs(float(dentro.std(0).mean()) - float(anel.std(0).mean())))
            fb = fundo if fundo is not img else img.copy()
            Hh, Ww = fb.shape[:2]
            _limpas = 0
            for e_ in _apagadas_mov:
                cx, cy, R = e_["cx"] * Ww, e_["cy"] * Hh, max(3.0, e_["r"] * Ww * 1.45 + 2)
                mk = np.zeros((Hh, Ww), np.uint8)
                cv2.circle(mk, (int(round(cx)), int(round(cy))), int(round(R)), 1, -1)
                antes = _nota_lugar(fb, cx, cy, R)
                novo = SM.preencher(fb, mk > 0, semente=31)
                novo, _k = SM.continuar_linhas(fb, novo, mk > 0)
                depois = _nota_lugar(novo, cx, cy, R)
                (e_.setdefault("apagado_com", {}) if isinstance(e_.get("apagado_com"), dict) else e_.__setitem__("apagado_com", {}) or e_["apagado_com"])["pincel_auto"] = dict(antes=round(antes, 1), depois=round(depois, 1), ficou=depois < antes - 0.5)
                if depois < antes - 0.5:
                    fb = novo
                    _limpas += 1
            fundo = fb
            _pincel_auto = dict(lugares=len(_apagadas_mov), melhorados=_limpas)
        except Exception:
            import traceback; traceback.print_exc()
    # (10/11) objeto com efeito que o tira do lugar (seguir/fugir/ímã/paralaxe o mouse, ir até o clique): o que fica
    # atrás dele no fundo é preenchido pelo entorno (Telea rápido em escala menor), para não aparecer a "sombra" dele
    _sai = ("seguir", "seguir_leve", "paralaxe", "fugir", "ima")
    _movem = [e_ for e_ in els if (e_.get("fxo") or {}).get("mouse") in _sai or (e_.get("fxo") or {}).get("site") == "clique_vai"]
    if _movem:
        try:
            fb = fundo if fundo is not img else img.copy()
            Hf_, Wf_ = fb.shape[:2]
            mk = np.zeros((Hf_, Wf_), np.uint8)
            for e_ in _movem:
                if e_.get("tipo") == "esfera" and e_.get("cx") is not None:
                    cv2.circle(mk, (int(e_["cx"] * Wf_), int(e_["cy"] * Hf_)), int(e_["r"] * Wf_ * 1.04) + 2, 255, -1)
                else:
                    x_, y_, w_, h_ = e_["caixa"]
                    cv2.rectangle(mk, (int(x_ * Wf_), int(y_ * Hf_)), (int((x_ + w_) * Wf_), int((y_ + h_) * Hf_)), 255, -1)
            fs = 0.35
            pq = cv2.resize(fb, None, fx=fs, fy=fs, interpolation=cv2.INTER_AREA)
            mq = cv2.dilate(cv2.resize(mk, (pq.shape[1], pq.shape[0]), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8))
            cheio = cv2.resize(cv2.inpaint(pq, mq, 6, cv2.INPAINT_TELEA), (Wf_, Hf_), interpolation=cv2.INTER_CUBIC)
            a_ = cv2.GaussianBlur(mk.astype(np.float32) / 255.0, (0, 0), 3)[..., None]
            fundo = (fb.astype(np.float32) * (1 - a_) + cheio.astype(np.float32) * a_).astype(np.uint8)
        except Exception:
            import traceback; traceback.print_exc()
    # buraco de conta que passou a orbitar: o pedaço da linha de órbita é redesenhado por cima do preenchimento
    for e_ in els:
        for rp in e_.get("_reparos") or []:
            try:
                VZ.redesenhar_linha(fundo, dict(rp, _img=img))
            except Exception:
                import traceback; traceback.print_exc()
    # (10/11 21:28) auto-realce / auto-ajuste / autocorreção do fundo (realce.py); o que foi tirado de propósito não volta
    if (op.get("realce") or {}).get("modo", "auto") != "desligado":
        try:
            import realce as RL
            fundo, analise["realce_info"] = RL.aplicar(fundo if fundo is not img else img.copy(), img, (mascara_uso | mascara_total), op.get("realce") or {})
        except Exception:
            import traceback; traceback.print_exc()
    # (11/11) réplica de vento: perto do vento o fundo vira o da imagem com vento (sem ele) e a camada anima por cima
    if _ventos_rep:
        try:
            import vento_replica as VR
            if fundo is img:
                fundo = img.copy()
            nodos.extend(VR.aplicar(_ventos_rep, img, fundo, els, pasta, W, H))
        except Exception:
            import traceback; traceback.print_exc()
    # (12/11, Douglas) pincel mágico de novo, DEPOIS de tirar as esferas: segunda limpeza com o fundo já sem halo/esfera
    # (a textura copiada fica limpa) e as linhas que atravessam a área apagada continuam do outro lado
    if _sumir_els:
        try:
            import sumir as SM
            fundo, _lig = SM.segunda_passada(_sumir_els + els, fundo if fundo is not img else img.copy())
            _pincel2 = dict(linhas_continuadas=int(_lig))
        except Exception:
            import traceback; traceback.print_exc()
    escrever_imagem(os.path.join(pasta, "assets", "fundo.jpg"), fundo, 90)
    fundo_total = extrair_fundo(img, mascara_total)
    escrever_imagem(os.path.join(pasta, "assets", "fundo_extraido.jpg"), fundo_total, 90)
    escrever_imagem(os.path.join(pasta, "assets", "original.jpg"), img, 90)
    if _nuv_ger:
        try:
            import nuvens as NV
            nodos.extend(NV.aplicar(_nuv_ger, pasta, W, H))
        except Exception:
            import traceback; traceback.print_exc()
    if _estrelas:
        try:
            import estrelas as ES
            _ne, _ = ES.aplicar(_estrelas, img, pasta, W, H)
            nodos.extend(_ne)
        except Exception:
            import traceback; traceback.print_exc()
    if _nitidos:
        try:
            import nitido as NT
            nodos.extend(NT.aplicar(_nitidos, img_original, pasta, W, H))
        except Exception:
            import traceback; traceback.print_exc()
    if _ventos_pin:
        try:
            import vento_pincel as VP
            nodos.extend(VP.aplicar(_ventos_pin, img, pasta, W, H, _caminhos))
        except Exception:
            import traceback; traceback.print_exc()
    if _ventos:
        try:
            import vento as VT
            nodos.extend(VT.aplicar(_ventos, W, H, _caminhos))
        except Exception:
            import traceback; traceback.print_exc()
    _css_astros = ""
    _astros = _galaxias + [e for e in els if e.get("tipo") == "esfera" and (e.get("pl_fx") or {}).get("efeito") not in (None, "", "nenhum")]
    if _astros:
        try:
            import astros as AST
            _na, _css_astros = AST.aplicar(_astros, img, pasta, W, H)
            nodos.extend(_na)
        except Exception:
            import traceback; traceback.print_exc()
    # (17/11, doug) BARRA DE NÍVEL DO JOGO: igual à imagem no começo (mesma parte cheia, mesmas cores), sem pulsar;
    # o jogo muda com CIS_JOGO.barra('bn1').definir({nivel: 13, xp: 100, xp_max: 1500}) — o texto novo cobre o da imagem
    for e_ in _barras_jogo:
        try:
            b_ = e_.get("barra") or {}
            x_, y_, w_, h_ = e_["caixa"]
            c0_, c1_ = (b_.get("cor_cheia") or [[200, 80, 255], [80, 220, 255]])[:2]
            cv_ = b_.get("cor_vazia") or [10, 20, 60]
            dados_ = json.dumps(dict(nivel=b_.get("nivel"), xp=b_.get("xp"), xp_max=b_.get("xp_max"), fracao=b_.get("fracao"),
                                     caixa_nivel=b_.get("caixa_nivel"), caixa_xp=b_.get("caixa_xp"), caixa=e_["caixa"], cor_vazia=cv_), ensure_ascii=False)
            nodos.append((95, '<div class="el barra-jogo" id="%s" data-tipo="barra_jogo" data-barra=\'%s\' style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;'
                              '--b0:rgb(%d %d %d);--b1:rgb(%d %d %d);--bv:rgb(%d %d %d);--bf:%.4f"><i class="bj-vazia"></i><i class="bj-cheia"></i></div>' % (
                e_["id"], html.escape(dados_, quote=True), x_ * 100, y_ * 100, w_ * 100, h_ * 100, *c0_, *c1_, *cv_, float(b_.get("fracao") or 0))))
        except Exception:
            import traceback; traceback.print_exc()
    if _controles:
        try:
            import controles_site as CTL
            textos_ = [q for q in els if q.get("tipo") == "texto" and q.get("caixa") and "%" in str(q.get("texto") or "")]
            for e_ in _controles:
                d_ = CTL.medir_e_recortar(e_, img_original, pasta)
                if not d_:
                    continue
                rot_, fundo_ = None, None
                if e_["tipo"] == "deslizante":
                    x_, y_, w_, h_ = e_["caixa"]
                    cand_ = [q for q in textos_ if abs((q["caixa"][1] + q["caixa"][3] / 2) - (y_ + h_ / 2)) < max(h_, 0.02) and 0 <= q["caixa"][0] - (x_ + w_) < 0.08]
                    Ho_, Wo_ = img_original.shape[:2]
                    if not cand_:
                        # "80%" que a leitura geral não pegou: lê só o pedaço à direita do controle
                        try:
                            import analisador as A_
                            xa_, xb_ = int((x_ + w_) * Wo_), int(min(1.0, x_ + w_ + 0.07) * Wo_)
                            ya_, yb_ = int(max(0, y_ - h_ * 0.3) * Ho_), int(min(1.0, y_ + h_ * 1.3) * Ho_)
                            cr_ = 255 - cv2.cvtColor(img_original[ya_:yb_, xa_:xb_], cv2.COLOR_BGR2GRAY)
                            fz_ = 4
                            for q_ in A_._tesseract(cv2.resize(cr_, None, fx=fz_, fy=fz_, interpolation=cv2.INTER_CUBIC), 7):
                                if "%" in q_["t"] or q_["t"].rstrip("%").isdigit():
                                    cand_.append(dict(caixa=[(xa_ + q_["x"] / fz_) / Wo_, (ya_ + q_["y"] / fz_) / Ho_, q_["w"] / fz_ / Wo_, q_["h"] / fz_ / Ho_]))
                        except Exception:
                            pass
                    if cand_:
                        rot_ = min(cand_, key=lambda q: q["caixa"][0])["caixa"]
                        px_ = img_original[int(min(Ho_ - 1, (rot_[1] + rot_[3] / 2) * Ho_)), int(max(0, (rot_[0] - 0.004) * Wo_))]
                        fundo_ = "rgb(%d %d %d)" % (int(px_[2]), int(px_[1]), int(px_[0]))
                nodos.append((90, CTL.html(e_, d_, rot_, fundo_)))
            nodos.append((91, CTL.JS))
        except Exception:
            import traceback; traceback.print_exc()
    if _barras_jogo:
        nodos.append((96, '''<style>
.palco .el.barra-jogo{pointer-events:none;z-index:95}
.palco .el.barra-jogo .bj-vazia{position:absolute;inset:0;border-radius:999px;background:var(--bv);opacity:0;transition:opacity .2s}
.palco .el.barra-jogo .bj-cheia{position:absolute;left:0;top:0;bottom:0;width:calc(var(--bf) * 100%);border-radius:999px;background:linear-gradient(90deg,var(--b0),var(--b1));opacity:0;transition:width .8s cubic-bezier(.2,.8,.2,1),opacity .2s}
.palco .el.barra-jogo.mudou .bj-vazia,.palco .el.barra-jogo.mudou .bj-cheia{opacity:1}
.bj-texto{position:absolute;z-index:96;display:flex;align-items:center;justify-content:center;font:700 1.15cqw/1 system-ui,sans-serif;color:#eef2ff;border-radius:6px;white-space:nowrap}
</style>
<script>
/* (17/11) barra de nível do jogo. Exemplo: CIS_JOGO.barra('bn1').definir({nivel: 13, xp: 100, xp_max: 1500}) */
window.CIS_JOGO = window.CIS_JOGO || {};
CIS_JOGO.barra = function(id){ const el = document.getElementById(id); if (!el) return null; const d = JSON.parse(el.dataset.barra || '{}');
  const palco = el.parentElement; const fmt = n => Number(n).toLocaleString('pt-BR');
  const cobre = (cx, txt) => { if (!cx) return; let t = el['_t' + cx.join()]; if (!t) { t = document.createElement('div'); t.className = 'bj-texto';
      t.style.cssText += `left:${(cx[0] - .006) * 100}%;top:${(cx[1] - .006) * 100}%;width:${(cx[2] + .012) * 100}%;height:${(cx[3] + .012) * 100}%;background:rgb(${d.cor_vazia.join(' ')})`;
      palco.appendChild(t); el['_t' + cx.join()] = t; } t.textContent = txt; };
  return { dados: d, definir(v){ Object.assign(d, v || {}); const f = d.xp_max ? Math.max(0, Math.min(1, d.xp / d.xp_max)) : (d.fracao || 0);
      el.classList.add('mudou'); el.style.setProperty('--bf', f.toFixed(4));
      if (v && v.nivel !== undefined) cobre(d.caixa_nivel, String(d.nivel));
      if (v && (v.xp !== undefined || v.xp_max !== undefined)) cobre(d.caixa_xp, `${fmt(d.xp)} / ${fmt(d.xp_max)} XP`);
      el.dispatchEvent(new CustomEvent('barra', {detail: d})); return this; } }; };
</script>'''))
    nodos.sort(key=lambda t: t[0])
    corpo = "\n    ".join(n_[1] for n_ in nodos)
    # estrutura (DCGen + ScreenCoder): regiões da página e versão para celular (no computador nada muda)
    css_cel, regioes = "", []
    if op.get("celular", True):
        try:
            obst = [dict(tipo=e["tipo"], caixa=e["caixa"]) for e in els if e["tipo"] == "texto" and e.get("caixa")]
            corpo, fatias, css_cel, regioes = LAYOUT.plano_celular(corpo, W, H, obstaculos=obst)
            corpo = fatias + "\n    " + corpo
        except Exception:
            css_cel, regioes = "", []
    # ---------- relâmpagos: máscara das nuvens (achadas + marcadas à mão)
    op["_tem_nuvens"] = False
    # (17/11, doug) nuvem herdada de uma tela que tinha raio: os raios vêm junto, com o mesmo jeito daquela tela
    _rh = next((e_.get("raios_da_tela") for e_ in els if e_.get("tipo") == "nuvem" and e_.get("raios_da_tela") and not e_.get("ignorar")), None)
    if _rh and not op.get("relampagos") and not op.get("fixar_opcoes"):
        op["relampagos"] = True
        op["raios"] = {k: v for k, v in _rh.items() if k != "de"}
    if op.get("relampagos"):
        # (10/11 21:25, Douglas: "colocou raio em área onde não pedi"; "se ele colocar raio, marcar pra eu tirar")
        # as nuvens que ele ACHA sozinho viram marcações "nuvem automática" (uma vez só); daí em diante só as
        # nuvens da lista têm raio — apagou a marcação, acabou o raio ali.
        _auto = op.get("nuvens_auto", False)     # (17/11) nuvem achada sozinha não vira raio: só as que você marca
        if _auto and not analise.get("nuvens_auto_marcadas"):
            try:
                ma = mascara_nuvens(img, els, auto=True) if not any(e_.get("tipo") == "nuvem" for e_ in els) else \
                    mascara_nuvens(img, [e_ for e_ in els if e_.get("tipo") != "nuvem"], auto=True)
                ma = (ma > 140).astype(np.uint8)
                for e_ in els:        # o que ele já marcou não vira sugestão de novo
                    if e_.get("tipo") == "nuvem":
                        x_, y_, w_, h_ = e_["caixa"]
                        cv2.rectangle(ma, (int(x_ * W), int(y_ * H)), (int((x_ + w_) * W), int((y_ + h_) * H)), 0, -1)
                n_, lab_, st_, _ = cv2.connectedComponentsWithStats(ma, 8)
                k_ = 0
                for i_ in range(1, n_):
                    if st_[i_, 4] < 0.004 * W * H:
                        continue
                    cs_, _ = cv2.findContours((lab_ == i_).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    c_ = max(cs_, key=cv2.contourArea)
                    c_ = cv2.approxPolyDP(c_, 0.004 * max(W, H), True).reshape(-1, 2)
                    if len(c_) > 40:
                        c_ = c_[np.linspace(0, len(c_) - 1, 40).astype(int)]
                    k_ += 1
                    x_, y_, w_, h_ = st_[i_, 0], st_[i_, 1], st_[i_, 2], st_[i_, 3]
                    novo_ = dict(id="na%d" % k_, tipo="nuvem", caixa=[x_ / W, y_ / H, w_ / W, h_ / H], auto_nuvem=True, sugestao=True,
                                 texto="nuvem automática (apague se não quiser raio aqui)",
                                 contorno=[[round(a / W, 4), round(b / H, 4)] for a, b in c_.tolist()])
                    while any(e_["id"] == novo_["id"] for e_ in analise["elementos"]):
                        k_ += 1; novo_["id"] = "na%d" % k_
                    analise["elementos"].append(novo_); els.append(novo_)
                analise["nuvens_auto_marcadas"] = True
            except Exception:
                import traceback; traceback.print_exc()
        mn = mascara_nuvens(img, els, auto=_auto and not analise.get("nuvens_auto_marcadas"))
        if mn.max() > 0:
            rgba = np.dstack([np.full_like(mn, 255)] * 3 + [mn])
            escrever_imagem(os.path.join(pasta, "assets", "nuvens.png"), rgba)
            op["_tem_nuvens"] = True
    pagina = montar_html(analise, op, W, H, corpo, svg, textos_sel, cont)
    if (op.get("fundo") or {}).get("modo", "auto") != "auto" or (op.get("fundo") or {}).get("img"):
        try:
            import fundo_site as FS
            pagina = FS.aplicar(pagina, op, pasta, fundo, fundo_total)
        except Exception:
            import traceback; traceback.print_exc()
    if _comps:
        try:
            import componentes as CP
            pagina = CP.aplicar(pagina, _comps, pasta, img=img_original)     # (07/12) a imagem vai junto: efeitos 3D e peças de jogo usam o pedaço marcado
        except Exception:
            import traceback; traceback.print_exc()
    if _site_perc:
        pagina = pagina.replace("<script>", "<script>window.PERCURSOS = %s;</script>\n<script>" % json.dumps(_site_perc), 1)
    if op.get("_tem_nuvens"):
        _rz = dict(geral=dict(op.get("raios") or {}), so_marcadas=bool((op.get("raios") or {}).get("so_marcadas") or analise.get("nuvens_auto_marcadas")),
                   nuvens=[dict((e_.get("raio") or {}), id=e_["id"], caixa=e_["caixa"]) for e_ in els if e_.get("tipo") == "nuvem" and not e_.get("ignorar")])
        pagina = pagina.replace("<script>", "<script>window.RAIOS = %s;</script>\n<script>" % json.dumps(_rz, ensure_ascii=False), 1)
    if _fx_tela:
        try:
            _fl = []
            for e_ in _fx_tela:
                q_ = {k: e_.get(k) for k in ("id", "tipo", "caixa", "de", "ate", "raio", "aneis", "plasma") if e_.get(k) is not None}
                if e_["tipo"] == "aneis":
                    # o tom do anel vem da própria imagem: os pontos mais claros em volta da elipse marcada
                    x_, y_, w_, h_ = e_["caixa"]
                    t_ = np.linspace(0, 2 * np.pi, 180, endpoint=False)
                    px_ = np.clip(((x_ + w_ / 2) + w_ / 2 * np.cos(t_)) * W, 0, W - 1).astype(int)
                    py_ = np.clip(((y_ + h_ / 2) + h_ / 2 * np.sin(t_)) * H, 0, H - 1).astype(int)
                    amo_ = img[py_, px_, :3].astype(float)
                    lum_ = amo_.mean(1)
                    bgr_ = amo_[lum_ >= np.percentile(lum_, 70)].mean(0)
                    q_["cor_auto"] = "#%02x%02x%02x" % (int(bgr_[2]), int(bgr_[1]), int(bgr_[0]))
                    e_["cor_auto"] = q_["cor_auto"]
                _fl.append(q_)
            shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "fx_tela.js"), os.path.join(pasta, "assets", "fx_tela.js"))
            pagina = pagina.replace("</body>", '<script>window.FX_TELA = %s;</script>\n<script src="assets/fx_tela.js"></script>\n</body>' % json.dumps(_fl, ensure_ascii=False), 1)
        except Exception:
            import traceback; traceback.print_exc()
    if _vagas:
        try:
            pagina = _fila_de_arrastar(pagina, _vagas, els, img, pasta)
        except Exception:
            import traceback; traceback.print_exc()
    # (10/11) efeitos de objeto (passar, clicar, o tempo todo, mouse, acontecimentos do site) + efeito do cursor
    _cur = op.get("cursor_fx") if op.get("cursor_fx") in ("rastro", "faiscas", "neon", "estrelas") else ""
    if "data-fxo=" in pagina or _cur:
        try:
            shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "fx_objeto.js"), os.path.join(pasta, "assets", "fx_objeto.js"))
            if _cur:
                pagina = pagina.replace("<body ", '<body data-cursor-fx="%s" ' % _cur, 1)
            pagina = pagina.replace("</body>", '<script src="assets/fx_objeto.js"></script>\n<script>window.FXO && FXO.iniciar();</script>\n</body>', 1)
        except Exception as ex:
            print("efeitos de objeto:", ex)
    # (10/11, Douglas) contorno livre: botão/área de qualquer formato → recorta o conteúdo nesse formato e só reage dentro dele
    _cont = {e_["id"]: [[float(a_), float(b_)] for a_, b_ in e_["contorno"]] for e_ in els if len(e_.get("contorno") or []) >= 3}
    if _cont:
        pagina = pagina.replace("</body>", "<script>window.CONTORNOS = %s;\n" % json.dumps(_cont) + r"""(function(){
  const pc = v => parseFloat(v) / 100;
  Object.entries(window.CONTORNOS || {}).forEach(([id, pts]) => { const el = document.getElementById(id); if (!el) return;
    const L = pc(el.style.left), T = pc(el.style.top), W = pc(el.style.width), H = pc(el.style.height); if (!(W > 0 && H > 0)) return;
    const poli = 'polygon(' + pts.map(p => ((p[0] - L) / W * 100).toFixed(2) + '% ' + ((p[1] - T) / H * 100).toFixed(2) + '%').join(',') + ')';
    const alvo = el.querySelector('.mov') || el; alvo.style.clipPath = poli; alvo.style.webkitClipPath = poli;
    if (alvo !== el) { el.style.pointerEvents = 'none'; alvo.style.pointerEvents = 'auto'; }
    el.dataset.contorno = '1'; });
})();</script>
</body>""", 1)
    if _nuv_ger and "nuvem-gerada" in pagina:
        import nuvens as NV
        pagina = pagina.replace("</style>", NV.CSS + "</style>", 1)
    if _estrelas and "estrela-pulso" in pagina:
        import estrelas as ES
        pagina = pagina.replace("</style>", ES.CSS + "</style>", 1)
        pagina = pagina.replace("</body>", "<script>" + ES.JS + "</script>\n</body>", 1)
    if _ventos_rep and "vento-rep" in pagina:
        import vento_replica as VR
        pagina = pagina.replace("</style>", VR.CSS + "</style>", 1)
        pagina = pagina.replace("</body>", "<script>" + VR.JS + "</script>\n</body>", 1)
    if _ventos_pin and "vento-pincel" in pagina:
        import vento_pincel as VP
        pagina = pagina.replace("</style>", VP.CSS + "</style>", 1)
        pagina = pagina.replace("</body>", "<script>" + VP.JS + "</script>\n</body>", 1)
    if _ventos and "vento-fx" in pagina:
        import vento as VT
        pagina = pagina.replace("</style>", VT.CSS + "</style>", 1)
        pagina = pagina.replace("</body>", "<script>" + VT.JS + "</script>\n</body>", 1)
    if _css_astros:
        pagina = pagina.replace("</style>", _css_astros + "</style>", 1)
    if fx_css:
        pagina = pagina.replace("</style>", fx_css + "</style>", 1)
    if fx_js:
        pagina = pagina.replace('<script src="assets/esfera3d.js"></script>', '<script src="assets/esfera3d.js"></script>\n<script>' + fx_js + "</script>", 1)
    try:
        css_tok, tok = LAYOUT.tokens_de_design(analise, regioes)
        pagina = pagina.replace("</style>", css_tok + "</style>", 1)
        with open(os.path.join(pasta, "tokens.json"), "w", encoding="utf-8") as fh:
            json.dump(tok, fh, ensure_ascii=False, indent=1)
    except Exception:
        pass
    if css_cel:
        pagina = pagina.replace("</style>", css_cel + "</style>", 1)
        pagina = pagina.replace("<script>", "<script>if (/[?&]celular=1/.test(location.search)) document.documentElement.classList.add('celular');</script>\n<script>", 1)
        with open(os.path.join(pasta, "layout.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(regioes=regioes, tecnica="divisão recursiva DCGen sobre a camada de elementos + rótulos espaciais do ScreenCoder"), fh, ensure_ascii=False, indent=1)
    # (12/11, Douglas) regra de celular/tablet em pé: "gire seu celular" (aviso) ou "forçar deitado" (gira a página).
    # Só vale em aparelho de toque (ou na prévia de celular/tablet do CIS, que manda ?movel=1); computador não muda.
    _gir = str(op.get("girar") or "")
    if _gir in ("aviso", "forcar"):
        pagina = pagina.replace("</style>", GIRAR_CSS + "</style>", 1)
        pagina = pagina.replace("</body>", GIRAR_JS % json.dumps(_gir) + "</body>", 1)
    # (10/11 22:12) botões ligados a outras páginas do projeto (link_pagina = id do trabalho da outra página)
    _lk = {e_["id"]: "../%s/index.html" % e_["link_pagina"] for e_ in analise["elementos"] if e_.get("link_pagina") and not e_.get("ignorar")}
    if _lk:
        pagina = pagina.replace("<script>", "<script>window.CIS_LINKS = %s;</script>\n<script>" % json.dumps(_lk), 1)
    # Menus importados só quando há associação declarada. Não inventa destinos.
    from menus_dom import configuracao as menus_config
    menus = menus_config(analise["elementos"])
    desativados = [str(e["id"]) for e in analise["elementos"] if e.get("id") and e.get("do_site")
                   and e.get("desativado_site") and not e.get("ignorar")]
    if menus or desativados:
        from menus_runtime import html_runtime
        pagina = pagina.replace("</body>", html_runtime(menus, desativados) + "</body>", 1)
    # (12/11, Douglas) o que roda num navegador e não em outro: conserta o que dá, avisa o resto, aponta o que é dinâmico
    try:
        import compat_site as CS
        pagina = CS.aplicar(pagina, pasta)
    except Exception:
        import traceback; traceback.print_exc()
    # (17/11, aval do doug) AÇÕES de clique achadas na análise (identificar_ui + revisar_analise): foto da grade AMPLIA,
    # cartão de post ABRE o post, logo VOLTA AO TOPO. A foto ampliada é o recorte da imagem em resolução cheia.
    try:
        _ac = {}
        for e_ in els:
            a_ = e_.get("acao")
            # (30/11, doug: "os botões de coração não mudam quando clicados") coração/favoritar vira botão que liga e desliga
            if not a_ and e_.get("tipo") in ("botao", "botao_icone") and __import__("re").search(
                    r"favorit|cora[cç][aã]o|heart", " ".join(str(e_.get(k_) or "") for k_ in ("texto", "nome", "revisao")), __import__("re").I):
                a_ = "favoritar"
            if a_ not in ("ampliar", "link", "topo", "opcao", "carrossel", "favoritar") or not e_.get("caixa") or e_.get("ignorar"):
                continue
            item = dict(acao=a_, nome=str(e_.get("texto") or "")[:80])
            if a_ == "ampliar":
                Ho_, Wo_ = img_original.shape[:2]
                x_, y_, w_, h_ = e_["caixa"]
                x0, y0 = int(max(0, x_ * Wo_)), int(max(0, y_ * Ho_))
                x1, y1 = int(min(Wo_, (x_ + w_) * Wo_)), int(min(Ho_, (y_ + h_) * Ho_))
                if x1 - x0 > 4 and y1 - y0 > 4:
                    arq_f = "assets/foto_%s.jpg" % e_["id"]
                    cv2.imwrite(os.path.join(pasta, arq_f), img_original[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 95])
                    item["foto"] = arq_f
            if e_.get("link"):
                item["link"] = e_["link"]
            if a_ == "opcao":
                item.update(grupo=e_.get("grupo"), escolhido=bool(e_.get("escolhido")))
            # (23/11, aval do doug) carrossel: a seta troca as fotos do mesmo grupo (as fotos ampliam ao clicar)
            if a_ == "carrossel":
                item.update(grupo=e_.get("grupo"), seta=int(e_.get("seta") or 1))
            if a_ == "ampliar" and e_.get("grupo"):
                item["grupo"] = e_.get("grupo")
            _ac[e_["id"]] = item
        if _ac:
            js_ac = """<style>#cis-lightbox{position:fixed;inset:0;background:rgb(10 10 20 / .82);display:none;align-items:center;justify-content:center;z-index:99999;cursor:zoom-out}
#cis-lightbox.ver{display:flex}
.el.cis-favorito::after{content:'\\2665';position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#ff3b5c;font-size:var(--fh,18px);line-height:1;text-shadow:0 0 6px #fff8;pointer-events:none;animation:cis-fav-pop .35s ease-out}
@keyframes cis-fav-pop{0%%{transform:scale(.3);opacity:0}70%%{transform:scale(1.25);opacity:1}100%%{transform:scale(1)}}
.el.cis-escolhido{box-shadow:0 0 0 2px #ffffffcc,0 0 18px 4px #ffd27a88;border-radius:14px}
.el.cis-nao-escolhido{filter:brightness(.72) saturate(.8)}#cis-lightbox img{height:min(84vh,92vw);width:auto;max-width:92vw;object-fit:contain;border-radius:8px;box-shadow:0 10px 40px #000a}</style>
<div id="cis-lightbox" role="dialog" aria-label="foto ampliada"><img alt=""></div>
<script>window.CIS_ACAO = %s;
window.cisAcao = function(el, a, ev){
  if (a.acao === 'ampliar' && a.foto) { const L = document.getElementById('cis-lightbox'); L.querySelector('img').src = a.foto_atual || a.foto; L.classList.add('ver');
    L.onclick = () => L.classList.remove('ver'); return true; }
  if (a.acao === 'topo') { scrollTo({top: 0, behavior: 'smooth'}); return true; }
  if (a.acao === 'favoritar') { el.style.setProperty('--fh', Math.max(10, Math.min(el.offsetWidth, el.offsetHeight) * 0.78) + 'px');
    a.ligado = !a.ligado; el.classList.toggle('cis-favorito', a.ligado); el.setAttribute('aria-pressed', a.ligado); return true; }
  if (a.acao === 'carrossel') { const F = Object.entries(window.CIS_ACAO).filter(([id, b]) => b.grupo === a.grupo && b.acao === 'ampliar' && b.foto)
        .map(([id, b]) => ({el: document.getElementById(id), b})).filter(q => q.el).sort((p, q) => p.el.getBoundingClientRect().left - q.el.getBoundingClientRect().left);
    if (F.length < 2) return true; window.CIS_CARRO = window.CIS_CARRO || {}; const k = window.CIS_CARRO[a.grupo] = ((window.CIS_CARRO[a.grupo] || 0) + (a.seta || 1) + F.length) %% F.length;
    F.forEach((q, i) => { const o = F[(i + k) %% F.length].b; q.el.style.transition = 'opacity .25s'; q.el.style.opacity = '.35';
      setTimeout(() => { q.el.style.backgroundImage = `url(${o.foto})`; q.el.style.backgroundSize = 'cover'; q.el.style.backgroundPosition = 'center'; q.b.foto_atual = o.foto; q.el.style.opacity = '1'; }, 160); });
    return true; }
  if (a.acao === 'opcao') { Object.entries(window.CIS_ACAO).forEach(([id, b]) => { if (b.grupo !== a.grupo) return; const e = document.getElementById(id); if (!e) return;
      b.escolhido = (id === el.id); e.classList.toggle('cis-escolhido', b.escolhido); e.classList.toggle('cis-nao-escolhido', !b.escolhido); e.setAttribute('aria-checked', b.escolhido); });
    el.dispatchEvent(new CustomEvent('mudou', {detail: a.nome, bubbles: true})); return true; }
  if (a.acao === 'link') { if (a.link) { location.href = a.link; } else if (window.avisoSite) { avisoSite('Abre: ' + (a.nome || 'o post')); } return true; }
  return false; };
addEventListener('keydown', e => { if (e.key === 'Escape') { const L = document.getElementById('cis-lightbox'); if (L) L.classList.remove('ver'); } });
</script>
""" % json.dumps(_ac, ensure_ascii=False).replace("<", "\\u003c")
            pagina = pagina.replace("</body>", js_ac + "</body>", 1) if "</body>" in pagina else pagina + js_ac
    except Exception:
        import traceback; traceback.print_exc()
    with open(os.path.join(pasta, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(pagina)
    for e in analise["elementos"]:          # campos de trabalho (_camadas, _orbitas...) não vão para o JSON
        if e.get("_tipo_planeta"):
            e["tipo"] = "planeta"          # volta a ser "planeta" (é o que o usuário marcou e o que ensina o detector)
        if e.get("_precisao_aprendida"):
            e.pop("precisao_recorte", None)    # veio do aprendizado: não fica gravado no elemento
        for k in [k for k in e if k.startswith("_") and k not in ("_aro_ok", "_rb_aro")]:
            del e[k]
    # Metadados de diagnóstico; não alteram o HTML nem os efeitos manuais.
    import hierarquia_ui as HUI
    analise["hierarquia_ui"] = HUI.estrutura(analise["elementos"])
    # Pistas de relevo são consultivas, sem converter sombra em distância física.
    import profundidade_ui as PUI
    analise["hierarquia_ui"]["relevo"] = PUI.pistas(img_original, analise["elementos"])
    analise["hierarquia_ui"]["camadas"] = PUI.camadas(analise["elementos"])
    with open(os.path.join(pasta, "analise.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(analise=analise, opcoes=op), fh, ensure_ascii=False, indent=1)
    return dict(pasta=pasta, index=os.path.join(pasta, "index.html"), contagem=cont, pincel_segunda_passada=_pincel2,
                segundos=round(time.time() - t0, 1), tamanho_kb=round(sum(
                    _tam(os.path.join(r, f)) for r, _, fs_ in os.walk(pasta) for f in fs_) / 1024))


# ------------------------------------------------------------------ HTML
def montar_html(an, op, W, H, corpo, svg, textos_sel, cont):
    base, anim = op["base"], op["animacao"]
    escuro = an.get("fundo_escuro", True)
    vivas = an.get("cores_vivas") or an.get("paleta") or [[120, 160, 255]]
    cab = []
    if base == "tailwind":
        cab.append(CDN["tailwind"])
    if base == "bootstrap":
        cab.append(CDN["bootstrap_css"])
    if anim == "gsap":
        cab.append(CDN["gsap"])
    if op.get("fundo3d"):
        cab.append(CDN["three"])
    fonte = "'Exo 2', 'Segoe UI', system-ui, sans-serif"
    cab.append('<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Exo+2:wght@400;600;700&display=swap" rel="stylesheet">')
    classe_body = ["anim-" + anim]
    classe_body.append("tela-" + (op.get("tela") if op.get("tela") in ("bordas", "preencher", "lisa") else "bordas"))
    if op.get("entrada3d") and anim != "nenhuma":
        classe_body.append("entrada3d")
    resumo = ", ".join("%d %s" % (v, k.replace("_", " ")) for k, v in sorted(cont.items()))
    svg_txt = ""
    if svg:
        svg_txt = '<svg class="camada-svg" viewBox="0 0 1000 %.1f" preserveAspectRatio="none" aria-hidden="true">%s</svg>' % (1000.0 * H / W, "".join(svg))
    textos = ('<div class="camada-texto">%s</div>' % "".join(textos_sel)) if textos_sel else ""
    canvas3d = '<canvas id="fundo3d" aria-hidden="true"></canvas>' if op.get("fundo3d") else ""
    if op.get("_tem_nuvens"):
        canvas3d += '<canvas id="raios" aria-hidden="true"></canvas><canvas id="raios2" aria-hidden="true"></canvas>'
    cores_js = json.dumps(["#%02x%02x%02x" % tuple(c) for c in vivas[:6]])
    ajuda = (
        '<button id="btn-ajuda" type="button" aria-label="Como usar este site">?</button>'
        '<aside id="ajuda" hidden><h2>Como usar</h2>'
        '<p>Este site foi gerado automaticamente a partir de uma imagem (modo <b>%s</b>, base <b>%s</b>, animação <b>%s</b>).</p>'
        '<p>Achados: %s.</p>'
        '<ul><li>Botões, esferas e cartões são clicáveis (mouse, toque ou Tab + Enter).</li>'
        '<li>Esferas selecionadas ficam com um anel de luz; clique de novo para soltar.</li>'
        '<li>Para mudar o que cada botão faz, edite o objeto <code>ACOES</code> no fim do <code>index.html</code>.</li>'
        '<li>Imagens em <code>assets/</code>: <code>fundo.jpg</code> (fundo usado), <code>fundo_extraido.jpg</code> (fundo sem objetos), <code>e*.png</code> (recortes).</li></ul>'
        '<button type="button" id="fechar-ajuda">Fechar</button></aside>') % (esc(op["modo"]), esc(base), esc(anim), esc(resumo))
    return ("""<!doctype html>
<!--
  Site gerado pelo programa "CIS - Clone Imagem Site", tudo local.
  Estrutura:
    .palco        = área com a mesma proporção da imagem (%dx%d); tudo dentro usa %% e cqw, então escala junto.
    .el           = cada objeto detectado (posição absoluta); .mov = camada da animação contínua.
    assets/       = fundo.jpg, fundo_extraido.jpg, original.jpg e recortes e*.png
  Para trocar o que cada clique faz: procure "const ACOES" no fim do arquivo.
-->
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
%s
<style>
:root{--borda:%s;--fonte:%s}
*{box-sizing:border-box}
html,body{margin:0;min-height:100%%;background:var(--borda);color:#fff;font-family:var(--fonte)}
body{display:grid;place-items:center;min-height:100vh;overflow-x:hidden}
.palco{position:relative;width:min(100vw, calc(100vh * %d / %d));aspect-ratio:%d / %d;container-type:inline-size;--ar:calc(%d / %d);
  background:url(assets/fundo.jpg) center/100%% 100%% no-repeat;overflow:hidden;perspective:1400px;isolation:isolate}
/* (10/11) TELAS: bordas = imagem inteira e as sobras viram o próprio fundo desfocado; preencher = ocupa a tela toda
   cortando um pouco das bordas (se cortaria demais, volta sozinho para bordas); lisa = imagem inteira com bordas lisas */
.tela-bordas,.tela-preencher:not(.corta-pouco){background:transparent}
.tela-bordas::before,.tela-preencher:not(.corta-pouco)::before{content:"";position:fixed;inset:-8%%;z-index:-1;pointer-events:none;
  background:url(assets/fundo.jpg) center/cover no-repeat;filter:blur(34px) brightness(.62) saturate(1.15)}
.tela-preencher.corta-pouco{height:100vh;min-height:0;overflow:hidden}
.tela-preencher.corta-pouco .palco{width:max(100vw, calc(100vh * var(--ar)));flex:none}
/* Auditoria opt-in: largura da referência, origem (0,0), sem encaixar na altura. */
body.cis-auditoria{display:block;min-height:100vh;height:auto;overflow-x:hidden}
body.cis-auditoria .palco{width:100vw;max-width:none;margin:0;flex:none}
body.cis-auditoria #btn-ajuda,body.cis-auditoria #ajuda,body.cis-auditoria #aviso{display:none!important}
#fundo3d{position:absolute;inset:0;width:100%%;height:100%%;z-index:1;pointer-events:none;mix-blend-mode:screen}
.frente-ocl{position:absolute;pointer-events:none}.frente-ocl img{width:100%%;height:100%%;display:block}
.camada-svg{position:absolute;inset:0;width:100%%;height:100%%;z-index:2;pointer-events:none;overflow:visible}
.camada-svg .fluxo{fill:none;stroke:var(--c);stroke-width:2.2;stroke-linecap:round;stroke-dasharray:6 20;opacity:.85;
  filter:drop-shadow(0 0 4px var(--c));vector-effect:non-scaling-stroke}
.camada-svg .cometa{filter:drop-shadow(0 0 6px #fff)}
.camada-texto{position:absolute;inset:0;z-index:20;pointer-events:none}
.texto-sel{position:absolute;color:transparent;white-space:nowrap;line-height:1;pointer-events:auto;user-select:text;overflow:hidden}
.texto-sel::selection{background:rgb(120 170 255 / .45);color:transparent}
.el{position:absolute;transform-style:preserve-3d}
.el .mov{position:relative;width:100%%;height:100%%}
.el img{display:block;width:100%%;height:100%%;pointer-events:none;user-select:none}
[data-clicavel]{cursor:pointer;outline:none}
[data-clicavel]:focus-visible,.palco button:focus-visible,.palco input:focus-visible{outline:2px solid #fff!important;outline-offset:3px;box-shadow:0 0 0 5px #17243b!important}
.palco .el.esfera.sem-reacao{pointer-events:none;outline:none}
/* esferas */
.esfera .mov{transition:transform .35s cubic-bezier(.2,.8,.2,1), filter .35s}
.esfera:hover .mov,.esfera:focus-visible .mov{filter:brightness(1.18) drop-shadow(0 0 1.2cqw var(--c));transform:scale(1.07)}
.esfera.selecionada .mov::after{content:"";position:absolute;inset:12%%;border-radius:50%%;box-shadow:0 0 0 .35cqw #fff, 0 0 2cqw .4cqw var(--c);pointer-events:none}
#raios,#raios2{position:absolute;inset:0;width:100%%;height:100%%;z-index:1;pointer-events:none;mix-blend-mode:screen;
  -webkit-mask-image:url(assets/nuvens.png);mask-image:url(assets/nuvens.png);-webkit-mask-size:100%% 100%%;mask-size:100%% 100%%}
#raios2{mix-blend-mode:normal}
/* movimento escolhido por objeto (vence o automático) */
body:not(.anim-nenhuma) .el[data-mov="nenhum"] .mov,body:not(.anim-nenhuma) .el[data-mov="fixo"] .mov{animation:none!important}
body:not(.anim-nenhuma) .el[data-mov="flutuar"] .mov{animation:flutuar 3.6s ease-in-out var(--fase,0s) infinite alternate!important}
body:not(.anim-nenhuma) .el[data-mov="pulsar"] .mov{animation:pulsar-el 2.4s ease-in-out infinite!important}
body:not(.anim-nenhuma) .el[data-mov="respirar"] .mov{animation:respirar-el 10s ease-in-out infinite alternate!important;transform-origin:50%% 50%%}
@keyframes respirar-el{from{transform:scale(1)}to{transform:scale(1.03)}}
@media (prefers-reduced-motion:reduce){.el[data-mov="respirar"] .mov{animation:none!important}}
body:not(.anim-nenhuma) .el[data-mov="pulsar-luz"] .mov{animation:none!important}
.el .pl-luz{position:absolute;inset:0;width:100%%;height:100%%;pointer-events:none;mix-blend-mode:screen;opacity:0}
body:not(.anim-nenhuma) .el .pl-luz{animation:pl-luz 4.2s ease-in-out infinite}
@keyframes pl-luz{0%%,100%%{opacity:0}50%%{opacity:1}}
.el .pl-civ{position:absolute;width:.16cqw;height:.16cqw;min-width:1.5px;min-height:1.5px;border-radius:50%%;background:#ffe2a8;box-shadow:0 0 .25cqw #ffcf80;opacity:0;pointer-events:none;transform:translate(-50%%,-50%%)}
body:not(.anim-nenhuma) .el .pl-civ{animation:pl-civ var(--d) steps(1,end) var(--a) infinite}
@keyframes pl-civ{0%%,100%%{opacity:0}46%%{opacity:0}48%%{opacity:.95}53%%{opacity:.35}56%%{opacity:.9}60%%{opacity:0}}
@media (prefers-reduced-motion:reduce){.el .pl-luz{opacity:.5}.el .pl-civ{opacity:.6}}
@keyframes pulsar-luz-pl{0%%,100%%{filter:brightness(1) saturate(1)}50%%{filter:brightness(1.5) saturate(1.25) drop-shadow(0 0 .9cqw var(--c))}}
body:not(.anim-nenhuma) .el[data-mov="girar3d"] .mov{animation:girar3d 10s ease-in-out infinite!important}
body:not(.anim-nenhuma) .el[data-mov="girar"] .mov{animation:girar-plano 40s linear infinite!important}
body:not(.anim-nenhuma) .el[data-mov="percurso"] .mov{animation:none!important}
@keyframes pulsar-el{0%%,100%%{scale:1;filter:none}50%%{scale:1.05;filter:brightness(1.25)}}
@keyframes girar3d{0%%,100%%{transform:perspective(700px) rotateY(-30deg) rotateX(7deg)}50%%{transform:perspective(700px) rotateY(30deg) rotateX(-7deg)}}
@keyframes girar-plano{to{rotate:360deg}}
.esfera.vetor .mov{border-radius:50%%}
.esfera.v3 .mov{border-radius:0;overflow:visible}
.esfera.v3:hover .mov,.esfera.v3:focus-visible .mov{filter:brightness(1.12);transform:scale(1.04)}
.esfera.v3.selecionada .mov::after{inset:30%%}
.camada-svg .seta-curva .seta-corpo{fill:none;stroke:var(--c);stroke-linecap:round;opacity:.9;filter:drop-shadow(0 0 4px var(--c)) drop-shadow(0 0 9px var(--c));vector-effect:non-scaling-stroke}
.camada-svg .seta-curva .seta-luz{fill:none;stroke:#fff;stroke-linecap:round;stroke-dasharray:18 70;opacity:.95;animation:seta-corre 3s linear infinite;vector-effect:non-scaling-stroke;filter:drop-shadow(0 0 4px #fff)}
.camada-svg .seta-curva .seta-ponta{fill:var(--c);stroke:#fff;stroke-width:1.2;filter:drop-shadow(0 0 5px var(--c));animation:seta-pulsa 1.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes seta-corre{to{stroke-dashoffset:-88}}
@keyframes seta-pulsa{0%%,100%%{transform:scale(1)}50%%{transform:scale(1.18)}}
.anim-nenhuma .seta-luz,.anim-nenhuma .seta-ponta{animation:none}
__CSS_V3__
.esfera-svg{display:block;width:100%%;height:100%%;overflow:visible}
.anim-css .esfera.vetor .camadas path[filter]{animation:pulsar-luz 3.2s ease-in-out var(--fase) infinite alternate}
@keyframes pulsar-luz{from{opacity:.82}to{opacity:1}}
.particula{pointer-events:none;border-radius:50%%;background:radial-gradient(circle, rgb(255 255 255 / .9) 0 8%%, var(--c) 18%%, transparent 60%%);
  mix-blend-mode:screen;opacity:0}
.anim-css .palco .el.particula{animation:cintilar 3.4s ease-in-out var(--fase) infinite}
@keyframes cintilar{0%%,100%%{opacity:0;transform:scale(.7)}50%%{opacity:.85;transform:scale(1.1)}}
.icone-btn{flex:none;overflow:visible}
.palco .botao-css.so-icone{padding:0;justify-content:center}
.area{border-radius:1cqw;transition:box-shadow .3s}
.area:hover{box-shadow:0 0 0 max(1px,.1cqw) var(--c), 0 0 1.5cqw var(--c)}
/* esfera 3D: giro lento com a luz acompanhando (a esfera inteira, não só a imagem) */
body:not(.anim-nenhuma) .el[data-mov="girar3d"] .mov{animation:girar3d 10s ease-in-out infinite!important;transform-style:preserve-3d}
body:not(.anim-nenhuma) .el[data-mov="girar3d"] .camadas{animation:luz-gira 10s ease-in-out infinite}
@keyframes luz-gira{0%%,100%%{transform:translateX(-2%%)}50%%{transform:translateX(2%%)}}
.esfera-css{width:100%%;height:100%%;border-radius:50%%;display:grid;place-items:center;font-weight:700;color:#fff;
  background:radial-gradient(circle at 34%% 28%%, #fff 0 4%%, var(--c1) 12%%, var(--c) 48%%, var(--c2) 100%%);
  box-shadow:0 0 2.2cqw .2cqw var(--c), inset -0.6cqw -0.8cqw 1.6cqw rgb(0 0 0 / .35), inset .4cqw .5cqw 1.2cqw rgb(255 255 255 / .35);
  text-shadow:0 0 .8cqw #fff}
/* botões */
.botao-img{all:unset;display:block;width:100%%;height:100%%;cursor:pointer;transition:transform .25s, filter .25s}
.botao:hover .botao-img,.botao-img:focus-visible{filter:brightness(1.2) drop-shadow(0 0 .9cqw var(--c));transform:translateY(-3%%)}
.botao-img:active{transform:scale(.97)}
.botao.fx-foto .botao-img{overflow:hidden}
.botao.fx-foto .botao-img img{transition:transform .45s ease}
.botao.fx-foto:hover .botao-img,.botao.fx-foto .botao-img:focus-visible{transform:none;filter:none}
.botao.fx-foto:hover .botao-img img{transform:scale(1.07)}
.botao.fx-icone:hover .botao-img,.botao.fx-icone .botao-img:focus-visible{transform:none;filter:brightness(1.08)}
.botao .btn-icone{position:absolute;pointer-events:none;background-size:100%% 100%%;transition:transform .3s ease,filter .3s ease}
.botao.fx-icone:hover .btn-icone{transform:scale(1.18) rotate(-5deg);filter:drop-shadow(0 0 .8cqw var(--c)) brightness(1.15)}
.el.cartao.fx-foto{overflow:hidden}
.el.cartao .cartao-foto{position:absolute;inset:0;display:block;overflow:hidden;border-radius:inherit;pointer-events:none}
.el.cartao .cartao-foto img{display:block;width:100%%;height:100%%;transition:transform .45s ease}
.el.cartao.fx-foto:hover,.el.cartao.fx-foto:focus-visible{box-shadow:none;background:none}
.el.cartao.fx-foto:hover .cartao-foto img{transform:scale(1.07)}
@media (prefers-reduced-motion:reduce){.botao.fx-foto .botao-img img,.botao .btn-icone,.el.cartao .cartao-foto img{transition:none}}
.palco .el.so-clique{cursor:pointer;background:none;border:0}
.palco .el.so-clique .copia-exata{position:absolute;inset:0;width:100%%;height:100%%;display:block;pointer-events:none;object-fit:fill}
.palco .el.manter-cima,.entrada3d.anim-css .el.manter-cima{animation:none!important;transform-style:flat}
.palco .el.so-clique:hover{box-shadow:0 0 1.2cqw rgb(255 255 255 / .35), inset 0 0 .8cqw rgb(255 255 255 / .18);border-radius:999px}
.palco .el.so-clique:focus-visible{outline:2px solid #fff8;border-radius:50%%}
.palco .botao-css{all:unset;box-sizing:border-box;display:flex;align-items:center;justify-content:center;gap:.6em;width:100%%;height:100%%;
  padding:0 .8em;cursor:pointer;color:var(--t);font-size:var(--fs);font-family:var(--fonte);font-weight:600;letter-spacing:.01em;white-space:nowrap;
  background:linear-gradient(180deg,var(--bg2),var(--bg));border:max(1.5px,.14cqw) solid var(--c);
  box-shadow:0 0 1.1cqw var(--c), inset 0 0 1.1cqw rgb(255 255 255 / .08);transition:transform .25s, box-shadow .25s, filter .25s}
.palco .botao-css:hover,.palco .botao-css:focus-visible{box-shadow:0 0 2.2cqw var(--c), inset 0 0 1.4cqw var(--c);filter:brightness(1.12);transform:translateY(-4%%)}
.palco .botao-css:active{transform:scale(.97)}
.palco .botao-css .rotulo{flex:var(--cis-flex-rotulo,none);white-space:var(--cis-quebra,nowrap);min-width:0}
.palco .botao-css .icone-btn{display:block;flex:none;pointer-events:none}
.seta-fim{display:inline-block;transition:transform .3s;font-size:1.25em;font-weight:400}
.palco .botao-css.tem-seta{justify-content:space-between;padding:0 1.1em}
.palco .botao-css .rotulo{font-weight:var(--cis-peso,700);margin-left:var(--cis-margem-rotulo,.2em)}
.botao-css:hover .seta-fim{transform:translateX(.5em)}
.palco .campo-css{all:unset;box-sizing:border-box;width:100%%;height:100%%;padding:0 1em;color:var(--t);font-family:var(--fonte);
  background:var(--bg);border:max(1px,.1cqw) solid var(--c);box-shadow:0 0 .8cqw var(--c)}
.palco .campo-css::placeholder{color:var(--t);opacity:.65}
.campo.fiel .campo-sobre{all:unset;position:absolute;inset:0;padding-left:calc(var(--pad) + 9%%);color:#fff;font-family:var(--fonte);background:transparent}
.campo.fiel .campo-sobre:focus,.campo.fiel .campo-sobre.cheio{background:var(--bg);border-radius:1cqw;box-shadow:0 0 0 2px rgb(255 255 255 / .5) inset}
/* cartões e painéis */
.cartao{transition:box-shadow .3s, background .3s}
.cartao:hover,.cartao:focus-visible{box-shadow:0 0 0 max(1px,.12cqw) var(--c), 0 0 2cqw var(--c);background:rgb(255 255 255 / .04)}
.painel{background:var(--bg);border:max(1px,.1cqw) solid var(--c);box-shadow:0 0 1.6cqw var(--c);backdrop-filter:blur(6px)}
.texto.real{font-size:var(--fs);white-space:nowrap;line-height:1;font-weight:600;text-shadow:0 0 .7cqw var(--c)}
/* clique */
.onda{position:absolute;border-radius:50%%;transform:translate(-50%%,-50%%) scale(0);background:rgb(255 255 255 / .55);
  pointer-events:none;animation:onda .6s ease-out forwards;mix-blend-mode:screen;z-index:5}
@keyframes onda{to{transform:translate(-50%%,-50%%) scale(1);opacity:0}}
/* animações CSS (motor "css") */
.anim-css .esfera .mov{animation:flutuar 3.6s ease-in-out var(--fase) infinite alternate}
.anim-css .esfera.principal .mov{animation-duration:5s}
.anim-css .seta .mov{animation:empurrar 1.6s ease-in-out infinite}
.anim-css .camada-svg .fluxo{animation:fluir 1.4s linear infinite}
.anim-css .botao.icone .mov{animation:pulsar 2.8s ease-in-out infinite}
@keyframes flutuar{from{translate:0 -3%%}to{translate:0 3%%}}
@keyframes empurrar{0%%,100%%{translate:0 0;opacity:.85}50%%{translate:var(--dx) var(--dy);opacity:1}}
@keyframes fluir{to{stroke-dashoffset:-26}}
@keyframes pulsar{0%%,100%%{filter:none}50%%{filter:brightness(1.25) drop-shadow(0 0 .6cqw var(--c))}}
.anim-nenhuma .cometa{display:none}
.entrada3d.anim-css .el{animation:entrar3d 1.1s cubic-bezier(.16,.9,.25,1) var(--ent) both}
@keyframes entrar3d{from{opacity:0;transform:translateZ(-520px) rotateX(52deg) scale(.6)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
/* ajuda */
#btn-ajuda{position:fixed;right:14px;bottom:14px;z-index:50;width:38px;height:38px;border-radius:50%%;border:1px solid rgb(255 255 255 / .5);
  background:rgb(10 10 25 / .7);color:#fff;font:700 18px var(--fonte);cursor:pointer;backdrop-filter:blur(6px)}
#ajuda{position:fixed;right:14px;bottom:62px;z-index:50;max-width:min(380px,calc(100vw - 28px));padding:14px 16px;border-radius:14px;
  background:rgb(12 12 28 / .92);border:1px solid rgb(255 255 255 / .25);font-size:14px;line-height:1.45;box-shadow:0 10px 40px rgb(0 0 0 / .5)}
#ajuda h2{margin:0 0 6px;font-size:16px}#ajuda ul{padding-left:18px;margin:8px 0}#ajuda code{background:rgb(255 255 255 / .1);padding:0 4px;border-radius:4px}
#ajuda button{margin-top:4px;padding:6px 12px;border-radius:8px;border:1px solid rgb(255 255 255 / .4);background:transparent;color:#fff;cursor:pointer}
#aviso{position:fixed;left:50%%;bottom:18px;transform:translateX(-50%%) translateY(120%%);z-index:60;padding:10px 16px;border-radius:12px;
  background:rgb(12 12 28 / .92);border:1px solid rgb(255 255 255 / .3);font-size:14px;transition:transform .3s;pointer-events:none}
#aviso.ver{transform:translateX(-50%%) translateY(0)}
</style>
</head>
<body class="%s">
<main class="palco" aria-label="%s">
    %s
    %s
    %s
    %s
</main>
%s
<div id="aviso" role="status" aria-live="polite"></div>
%s
<script>
/* ===== O QUE CADA CLIQUE FAZ (edite aqui) =====
   A chave é o texto do botão (como aparece no site) ou o id do elemento (e1, e2...).
   Exemplo:  'Iniciar Jornada': () => location.href = 'jogo.html',            */
const ACOES = {
};

(function(){
  // ?parado=1 congela as animações (usado para comparar com a imagem original)
  const auditoria = new URLSearchParams(location.search).get('cis_auditoria') === '1';
  if (/[?&]parado=1/.test(location.search) || auditoria) { document.body.className = 'anim-nenhuma'; }
  if (auditoria) document.body.classList.add('cis-auditoria');
  const CORES = %s;
  const reduzirMovimento = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const MOTOR = /[?&]parado=1/.test(location.search) || auditoria || reduzirMovimento ? 'nenhuma' : %s;
  const ENTRADA3D = /[?&]parado=1/.test(location.search) || auditoria || reduzirMovimento ? false : %s;
  const palco = document.querySelector('.palco');
  // camadas viram z-index (2 × nível); o pedaço de nuvem que fica NA FRENTE do planeta sobe junto (2 × nível + 1)
  const zCamadas = () => { if (palco.dataset.zcam) return; palco.dataset.zcam = '1';
    document.querySelectorAll('.palco .el[data-z]').forEach(e => { if (!e.style.zIndex || e.dataset.camada) e.style.zIndex = String(2 * (+e.dataset.z || 5)); });
    document.querySelectorAll('.palco > .frente-ocl').forEach(e => { e.style.zIndex = String(2 * (parseInt(e.style.zIndex) || 6) + 1); }); };
  if (document.querySelector('.palco .el[data-camada]')) zCamadas();
  if (document.body.classList.contains('tela-preencher')) {      // corta no máximo ~22%% da imagem; mais que isso, mostra inteira
    const corte = () => { const ar = palco.offsetWidth / Math.max(1, palco.offsetHeight), v = innerWidth / Math.max(1, innerHeight);
      document.body.classList.toggle('corta-pouco', 1 - Math.min(ar, v) / Math.max(ar, v) <= 0.22); };
    corte(); addEventListener('resize', corte);
  }
  const aviso = (msg) => { const a = document.getElementById('aviso'); a.textContent = msg; a.classList.add('ver');
    clearTimeout(aviso.t); aviso.t = setTimeout(() => a.classList.remove('ver'), 1800); };
  window.avisoSite = aviso;
  function onda(el, ev){
    if (reduzirMovimento) return;
    const mov = el.querySelector('.mov') || el; const r = mov.getBoundingClientRect();
    const s = document.createElement('span'); s.className = 'onda';
    const d = Math.max(r.width, r.height) * 1.6; s.style.width = s.style.height = d + 'px';
    s.style.left = ((ev.clientX || r.left + r.width/2) - r.left) + 'px'; s.style.top = ((ev.clientY || r.top + r.height/2) - r.top) + 'px';
    mov.appendChild(s); setTimeout(() => s.remove(), 650);
  }
  // (30/11, aval do doug) botão pequeno dentro de um botão grande (coração no cartão, seta no carrossel) ficava POR BAIXO
  // e o clique não chegava nele: entre os clicáveis, o menor fica por cima
  (() => { const L = [...document.querySelectorAll('.palco [data-clicavel]')].map(e => { const r = e.getBoundingClientRect(); return [r.width * r.height, e]; })
      .sort((p, q) => q[0] - p[0]); L.forEach(([ar, e], i) => { if (!e.style.zIndex) e.style.zIndex = String(20 + i); }); })();
  document.querySelectorAll('[data-clicavel]').forEach(el => {
    const agir = (ev) => {
      if (el.dataset.cisDisabled === '1') return;
      if (window.cisMenuAbrir && window.cisMenuAbrir(el)) return;
      onda(el, ev);
      if (window.CIS_ACAO && CIS_ACAO[el.id] && window.cisAcao && window.cisAcao(el, CIS_ACAO[el.id], ev)) return;   // (17/11) ampliar foto, abrir post, voltar ao topo
      if (window.CIS_LINKS && CIS_LINKS[el.id]) { setTimeout(() => { location.href = CIS_LINKS[el.id]; }, 180); return; }   // botão ligado a outra página do projeto
      const nome = el.dataset.nome;
      if (el.dataset.tipo === 'esfera') el.classList.toggle('selecionada');
      const f = ACOES[nome] || ACOES[el.id];
      if (f) f(el, ev); else aviso((el.dataset.tipo === 'esfera' ? 'Esfera: ' : 'Clicou: ') + nome);
    };
    el.addEventListener('click', ev => {
      if (ev.target.closest('[data-clicavel]') !== el) return;
      agir(ev);
    });
    // Botões/links nativos já disparam click pelo teclado. Só sintetizar
    // nos controles personalizados, sem capturar digitação de campos.
    el.addEventListener('keydown', ev => {
      if (ev.target !== el || el.matches('button,a[href],input,select,textarea')) return;
      if ((ev.key === 'Enter' || ev.key === ' ') && !ev.repeat) { ev.preventDefault(); el.click(); }
    });
  });
  // texto do botão sempre cabe dentro do botão
  const caberTexto = () => document.querySelectorAll('.texto.real').forEach(t => { t.style.fontSize = '';
    let f = parseFloat(getComputedStyle(t).fontSize), n = 0; while (t.scrollWidth > t.clientWidth * 1.04 + 1 && n++ < 30) { f *= .94; t.style.fontSize = f + 'px'; } });
  addEventListener('load', caberTexto); addEventListener('resize', caberTexto);
  const caber = () => document.querySelectorAll('.botao-css').forEach(b => { b.style.removeProperty('--enc'); if (b.style.getPropertyValue('--cis-tipografia-medida') === '1') return; const r = b.querySelector('.rotulo');
    let f = parseFloat(getComputedStyle(b).fontSize), n = 0; while (r && b.scrollWidth > b.clientWidth + 1 && n++ < 30) { f *= .94; b.style.fontSize = f + 'px'; } });
  addEventListener('load', caber); addEventListener('resize', () => { document.querySelectorAll('.botao-css').forEach(b => { if (b.style.getPropertyValue('--cis-tipografia-medida') !== '1') b.style.fontSize = ''; }); caber(); });
  // se o navegador não rodar a animação de entrada, mostra tudo mesmo assim
  setTimeout(() => document.querySelectorAll('.el').forEach(e => e.getAnimations && e.getAnimations().forEach(a => { if (a.animationName === 'entrar3d') a.finish(); })), 4000);
  document.querySelectorAll('.campo-sobre').forEach(i => i.addEventListener('input', () => i.classList.toggle('cheio', !!i.value)));
  // esfera principal acompanha o mouse (inclinação 3D)
  const principais = document.querySelectorAll('.esfera.principal .mov');
  if (principais.length && !reduzirMovimento && !auditoria) palco.addEventListener('pointermove', ev => {
    const r = palco.getBoundingClientRect(); const x = (ev.clientX - r.left) / r.width - .5, y = (ev.clientY - r.top) / r.height - .5;
    principais.forEach(m => m.style.transform = `perspective(700px) rotateY(${x*22}deg) rotateX(${-y*22}deg)`);
  });
  // ajuda
  const aj = document.getElementById('ajuda');
  document.getElementById('btn-ajuda').onclick = () => aj.hidden = !aj.hidden;
  document.getElementById('fechar-ajuda').onclick = () => aj.hidden = true;
  // Bootstrap: dicas
  if (window.bootstrap) document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(t => new bootstrap.Tooltip(t));
  // GSAP (se não carregar, cai para as animações CSS)
  if (MOTOR === 'gsap') {
    if (!window.gsap) { document.body.classList.replace('anim-gsap', 'anim-css'); if (ENTRADA3D) document.body.classList.add('entrada3d'); }
    else {
      if (ENTRADA3D) { const n = document.querySelectorAll('.el').length || 1;
        const ent = gsap.from('.el:not(.fx-grupo):not(.manter-cima)', {opacity:0, z:-520, rotationX:52, scale:.6, duration:1.1, ease:'expo.out', stagger:{each:Math.min(.035, 1.4/n), from:'center'}});
        setTimeout(() => ent.progress(1), 4500); }
      document.querySelectorAll('.esfera:not([data-mov="fixo"]):not([data-mov="nenhum"]) .mov').forEach((m,i) => gsap.to(m, {yPercent:-5, duration:1.8 + (i%%5)*.35, ease:'sine.inOut', yoyo:true, repeat:-1, delay:(i%%7)*.2}));
      document.querySelectorAll('.seta').forEach(s => { const cs = getComputedStyle(s);
        gsap.to(s.querySelector('.mov'), {xPercent:parseFloat(cs.getPropertyValue('--dx')), yPercent:parseFloat(cs.getPropertyValue('--dy')), duration:.8, ease:'sine.inOut', yoyo:true, repeat:-1}); });
      document.querySelectorAll('.camada-svg .fluxo').forEach(p => gsap.to(p, {strokeDashoffset:-260, duration:12, ease:'none', repeat:-1}));
      document.querySelectorAll('.botao.icone .mov').forEach((m,i) => gsap.to(m, {filter:'brightness(1.25)', duration:1.4, yoyo:true, repeat:-1, delay:i*.1}));
    }
  }
  // (10/11, Douglas) PERCURSOS: o caminho é um item separado (imaginário). Várias esferas ligadas ao mesmo caminho
  // andam no MESMO relógio, cada uma com a sua fase ("auto" = começa onde está desenhada na imagem).
  // Velocidade constante pelo comprimento do caminho. Trechos ocultos: a esfera some suavemente (passa por trás)
  // e reaparece adiante SEM o tempo parar; o trecho escondido pode ter um tempo próprio (caminho fora da tela).
  if (MOTOR !== 'nenhuma' && window.PERCURSOS && document.querySelector('[data-perc]')) {
    const ASP = palco.clientHeight / Math.max(1, palco.clientWidth) || (9 / 16);
    const mod = (a, n) => ((a - Math.floor(a / n) * n));
    const cr = (p0, p1, p2, p3, t) => { const t2 = t * t, t3 = t2 * t;
      return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3); };
    const montar = (P) => {
      const pts = P.pts, n = pts.length, fech = !!P.fechado && n >= 3, xs = [], ys = [], s = [0], K = 24;
      const g = k => fech ? pts[mod(k, n)] : pts[Math.max(0, Math.min(n - 1, k))];
      const segs = fech ? n : n - 1, AL = P.alcas || [], ix = k => fech ? mod(k, n) : Math.max(0, Math.min(n - 1, k));
      // alças (CorelDRAW): Bézier por trecho; nó sem alça = tangente automática (igual ao Catmull-Rom)
      const alca = k => { const a = AL[ix(k)], p = g(k + 1), q = g(k - 1), d = [(p[0] - q[0]) / 6, (p[1] - q[1]) / 6];
        return a ? a : {o: d, i: [-d[0], -d[1]]}; };
      const bz = (a, b, c_, d, t) => { const u = 1 - t; return u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c_ + t * t * t * d; };
      for (let i = 0; i < segs; i++) { const P0 = g(i), P3 = g(i + 1), o = alca(i).o, e = alca(i + 1).i;
        for (let j = 0; j < K; j++) { const t = j / K;
          xs.push(bz(P0[0], P0[0] + o[0], P3[0] + e[0], P3[0], t)); ys.push(bz(P0[1], P0[1] + o[1], P3[1] + e[1], P3[1], t)); } }
      const ult = fech ? pts[0] : pts[n - 1]; xs.push(ult[0]); ys.push(ult[1]);
      for (let i = 1; i < xs.length; i++) s.push(s[i - 1] + Math.hypot(xs[i] - xs[i - 1], (ys[i] - ys[i - 1]) * ASP));
      const L = s[s.length - 1] || 1; for (let i = 0; i < s.length; i++) s[i] /= L;
      // linha do tempo: pedaços visíveis (velocidade constante) e escondidos (podem ter tempo próprio)
      const T = Math.max(0.3, P.T || 8), cortes = [];
      (P.ocultos || []).forEach(o => { let [a, b, tt, md, nv] = o; a = Math.max(0, Math.min(1, a)); b = Math.max(0, Math.min(1, b));
        if (b > a) cortes.push([a, b, tt, md, nv]); else if (a > b) { const ln = (1 - a) + b;
          cortes.push([a, 1, tt == null ? null : tt * (1 - a) / ln, md, nv]); cortes.push([0, b, tt == null ? null : tt * b / ln, md, nv]); } });
      cortes.sort((p, q) => p[0] - q[0]);
      const ped = []; let u = 0;
      cortes.forEach(([a, b, tt, md, nv]) => { if (a > u) ped.push([u, a, (a - u) * T, false]); a = Math.max(a, u);
        if (b > a) { const q = [a, b, tt == null ? (b - a) * T : Math.max(0.05, tt), true]; q.md = md || 'sumir'; q.nv = nv || 9; ped.push(q); } u = Math.max(u, b); });
      if (u < 1) ped.push([u, 1, (1 - u) * T, false]);
      let acc = 0; ped.forEach(p => { p.push(acc); acc += p[2]; });
      return {xs, ys, s, ped, total: acc || T, suave: Math.max(0, P.suave == null ? 0.5 : P.suave)};
    };
    const C = {}; Object.keys(window.PERCURSOS).forEach(k => { try { const P = window.PERCURSOS[k]; P.id_ = k; C[k] = montar(P); C[k].P = P; } catch (e) {} });
    const posU = (c, u) => { const s = c.s; let lo = 0, hi = s.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (s[m] <= u) lo = m; else hi = m; }
      const t = (u - s[lo]) / Math.max(1e-9, s[hi] - s[lo]); return [c.xs[lo] + (c.xs[hi] - c.xs[lo]) * t, c.ys[lo] + (c.ys[hi] - c.ys[lo]) * t]; };
    const tempoDeU = (c, u) => { for (const p of c.ped) if (u <= p[1] + 1e-9) return p[4] + (u - p[0]) / Math.max(1e-9, p[1] - p[0]) * p[2]; return c.total; };
    const uDeTempo = (c, tau) => { for (const p of c.ped) if (tau <= p[4] + p[2] + 1e-9) return [p[0] + (tau - p[4]) / Math.max(1e-9, p[2]) * (p[1] - p[0]), p]; const l = c.ped[c.ped.length - 1]; return [1, l]; };
    const maisPerto = (c, x, y) => { let m = 1e9, u = 0; for (let i = 0; i < c.xs.length; i++) { const d = Math.hypot(c.xs[i] - x, (c.ys[i] - y) * ASP); if (d < m) { m = d; u = c.s[i]; } } return u; };
    const opac = (c, tau) => {      // fade centrado na borda do trecho escondido (suavidade = duração do fade)
      let op = 1; const sv = c.suave;
      c.ped.forEach(p => { if (!p[3] || p.md === 'baixo') return; const a = p[4], b = p[4] + p[2], tot = c.total;
        const dentro = tau >= a && tau <= b, sd = dentro ? -Math.min(tau - a, b - tau) : Math.min(mod(a - tau, tot), mod(tau - b, tot));
        op = Math.min(op, sv <= 0 ? (dentro ? 0 : 1) : Math.max(0, Math.min(1, 0.5 + sd / sv))); });
      return op; };
    // passar POR BAIXO até uma camada: as camadas viram z-index (2 × nível); a esfera desce para baixo do nível pedido
    const temBaixo = Object.values(window.PERCURSOS).some(P => (P.ocultos || []).some(o => o[3] === 'baixo'));
    const temOrb = Object.values(C).some(c => c.P.orb);
    const zPorCamada = temBaixo || temOrb || !!document.querySelector('.palco .el[data-camada]');
    if (zPorCamada) zCamadas();
    const hx = h => { const n = parseInt(String(h || '#ffffff').replace('#', ''), 16) || 0; return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
    const hsl = ([r, g, b]) => { r /= 255; g /= 255; b /= 255; const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
      if (d < 1e-6) return [0, 0, l]; const s = d / (1 - Math.abs(2 * l - 1));
      const h = mx === r ? ((g - b) / d + (g < b ? 6 : 0)) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; return [h * 60, s, l]; };
    const rgbDe = (h, s, l) => { const k = n => mod(n + h / 30, 12), a = s * Math.min(l, 1 - l), f = n => l - a * Math.max(-1, Math.min(k(n) - 3, 9 - k(n), 1));
      return [f(0) * 255, f(8) * 255, f(4) * 255].map(Math.round); };
    const esfDe = el => { try { return JSON.parse(el.dataset.esf); } catch (e) { return null; } };
    const itens = [...document.querySelectorAll('[data-perc]')].map(el => { const c = C[el.dataset.perc]; if (!c) return null;
      const c0 = JSON.parse(el.dataset.centro || '[0.5,0.5]'), f = el.dataset.percFase;
      const u0 = (f === 'auto' || f === undefined) ? maisPerto(c, c0[0], c0[1]) : Math.max(0, Math.min(1, parseFloat(f) || 0));
      const pa = posU(c, u0);   // se a esfera não está bem em cima da linha, ela desliza até a linha no 1º segundo (sem pulo)
      const cor0 = hsl(hx(el.dataset.cor)), q = esfDe(el);
      return {el, c, c0, off: tempoDeU(c, u0), base: 0, tsl: 0, cont: 0, prev: null, dx: c0[0] - pa[0], dy: c0[1] - pa[1], z0: el.style.zIndex,
              mov: el.querySelector('.mov') || el, cor0, h: cor0[0], sa: cor0[1], alvo: null, r: q ? q[2] : 0.01, hist: []}; }).filter(Boolean);
    // (11/11, Douglas) por padrão a esfera que anda no percurso passa POR TRÁS dos botões, textos, cartões, setas e das
    // outras esferas (até as marcadas depois); fica na frente só do fundo, painéis e áreas. data-perc-tras="0" = na frente.
    itens.forEach(it => { if (it.el.dataset.percTras === '0' || it.el.dataset.camada) return;
      if (zPorCamada) { it.el.style.zIndex = '7'; it.z0 = '7'; return; }
      const obst = [...palco.children].find(o => o !== it.el && o.classList.contains('el') && !o.dataset.perc && (+o.dataset.z || 5) >= 4);
      if (obst && it.el.parentElement === palco && (obst.compareDocumentPosition(it.el) & 4)) palco.insertBefore(it.el, obst); });
    // ÓRBITA: o lado de trás do círculo passa por trás da esfera do centro, o lado da frente passa na frente dela
    const zDe = id => { const e = document.getElementById(id); return e ? (parseInt(e.style.zIndex) || 2 * (+e.dataset.z || 6)) : 12; };
    const frente = (c, x, y) => { const o = c.P.orb; if (!o) return false; const a = o.ang * Math.PI / 180, dx = x - o.cx, dy = (y - o.cy) * ASP;
      const yr = -dx * Math.sin(a) + dy * Math.cos(a); return o.atras === 'baixo' ? yr < 0 : yr > 0; };
    // TROCA DE ÓRBITA: depois de N voltas, no ponto em que os dois caminhos mais se aproximam, ela passa para o outro
    const JN = {};
    const junc = (a, b) => { const k = a.P.id_ + '>' + b.P.id_; if (JN[k]) return JN[k]; let m = 1e9, ia = 0, ib = 0;
      const sa = Math.max(1, Math.floor(a.xs.length / 500)), sb = Math.max(1, Math.floor(b.xs.length / 500));
      for (let i = 0; i < a.xs.length; i += sa) for (let j = 0; j < b.xs.length; j += sb) { const d = Math.hypot(a.xs[i] - b.xs[j], (a.ys[i] - b.ys[j]) * ASP); if (d < m) { m = d; ia = i; ib = j; } }
      return (JN[k] = {uB: b.s[ib], tau: tempoDeU(a, a.s[ia])}); };
    // TROCA DE COR: perto de (ou passando na frente de) outra esfera, ela pega a cor dela, rápido e suave
    const alvosCor = [...palco.querySelectorAll('.el[data-esf][data-cor]')].filter(e => !e.dataset.perc).map(e => { const q = esfDe(e);
      return q ? {x: q[0], y: q[1], r: q[2], c: hsl(hx(e.dataset.cor))} : null; }).filter(Boolean);
    // LINHA DE LUZ no percurso (cores, brilhos, espessura, rastro que some com o tempo)
    const comLuz = Object.values(C).some(c => c.P.luz || c.P.linha);
    let cvT = null, cvF = null, gT = null, gF = null, part = [], cvL = null, gL = null, cvO = null, gO = null;
    // linha que já existia na imagem ("usar a de baixo"): camada só com a linha, mostrada por onde a bolinha passa
    const LIMG = {}; Object.values(C).forEach(c => { if (c.P.linha) { const im = new Image(); im.src = c.P.linha.src; LIMG[c.P.id_] = im; } });
    if (comLuz) {
      const mk = () => { const cv = document.createElement('canvas'); cv.className = 'luz-perc'; cv.setAttribute('aria-hidden', 'true');
        Object.assign(cv.style, {position: 'absolute', left: '0', top: '0', pointerEvents: 'none', mixBlendMode: 'screen'}); return cv; };
      cvT = mk(); const pri = itens.find(it => it.el.parentElement === palco);
      if (zPorCamada) cvT.style.zIndex = '7';
      palco.insertBefore(cvT, pri ? pri.el : null);
      if (Object.keys(LIMG).length) { cvL = mk(); cvL.style.mixBlendMode = 'normal'; if (zPorCamada) cvL.style.zIndex = '7'; palco.insertBefore(cvL, cvT);
        cvO = document.createElement('canvas'); }
      if (temOrb) { cvF = mk(); cvF.style.zIndex = String(Math.max(...Object.values(C).filter(c => c.P.orb).map(c => zDe(c.P.orb.id))) + 1); palco.appendChild(cvF); }
      const aj = () => { const dp = Math.min(2, devicePixelRatio || 1); [cvT, cvF, cvL, cvO].forEach(cv => { if (!cv) return; cv.width = palco.clientWidth * dp; cv.height = palco.clientHeight * dp;
        cv.style.width = palco.clientWidth + 'px'; cv.style.height = palco.clientHeight + 'px'; }); };
      addEventListener('resize', aj); aj(); gT = cvT.getContext('2d'); gF = cvF ? cvF.getContext('2d') : null;
      gL = cvL ? cvL.getContext('2d') : null; gO = cvO ? cvO.getContext('2d') : null;
    }
    const PAL = ['#ff5ad1', '#9a6bff', '#3fd0ff', '#5dffb0', '#ffd36b'];
    const corLuz = (L, it, u, idade) => { const est = L.estilo || 'fina';
      if (est === 'multicor') { const pl = (L.cores && L.cores.length ? L.cores : PAL).map(hx), x = mod(u + (idade || 0) * 0.35, 1) * pl.length, i = Math.floor(x), t = x - i, a = pl[i], b = pl[(i + 1) %% pl.length];
        return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t].map(Math.round); }
      if (L.cor && L.cor !== 'esfera') return hx(L.cor);
      if (it) return rgbDe(it.h, Math.max(0.55, it.sa), Math.max(0.55, Math.min(0.7, it.cor0[2] + 0.15)));
      return [190, 225, 255]; };
    const rgba = (c, a) => 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + Math.max(0, Math.min(1, a)).toFixed(3) + ')';
    function desenharLuz(seg, bw, bh){
      const dp = cvT.width / Math.max(1, bw), es = bw / 1672;
      [gT, gF].forEach(g => { if (g) { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, g.canvas.width, g.canvas.height); g.setTransform(dp, 0, 0, dp, 0, 0);
        g.globalCompositeOperation = 'lighter'; g.lineCap = 'round'; g.lineJoin = 'round'; } });
      // a linha da frente NÃO cruza o rosto da esfera do centro (fica atrás dela ali); só a esfera passa na frente
      const noDisco = (c, x, y) => { const o = c.P.orb; return o && !o.cruza && Math.hypot(x - o.cx, (y - o.cy) * ASP) < o.r * 1.04; };
      const ctxDe = (c, x, y) => (gF && frente(c, x, y) && !noDisco(c, x, y)) ? gF : gT;
      if (gL) { gL.setTransform(1, 0, 0, 1, 0, 0); gL.clearRect(0, 0, cvL.width, cvL.height);
        Object.values(C).forEach(c => { const Li = c.P.linha, im = LIMG[c.P.id_]; if (!Li || !im || !im.complete || !im.naturalWidth) return;
          const its = itens.filter(q => q.c === c); if (!its.length) return;
          gO.globalCompositeOperation = 'source-over'; gO.setTransform(1, 0, 0, 1, 0, 0); gO.clearRect(0, 0, cvO.width, cvO.height); gO.setTransform(dp, 0, 0, dp, 0, 0);
          gO.lineCap = 'round'; gO.lineJoin = 'round'; const lw = Math.max(4, Li.larg * es * 4), dur = Math.max(0.2, Li.tempo || 1.6);
          its.forEach(it => { const h = it.hist; for (let i = 1; i < h.length; i++) { const a = h[i - 1], b = h[i], idade = (seg - b[2]) / dur; if (idade >= 1) continue;
              gO.strokeStyle = 'rgba(255,255,255,' + (Math.pow(1 - idade, 1.2) * Math.min(a[3], b[3])).toFixed(3) + ')'; gO.lineWidth = lw;
              gO.beginPath(); gO.moveTo(a[0] * bw, a[1] * bh); gO.lineTo(b[0] * bw, b[1] * bh); gO.stroke(); } });
          gO.globalCompositeOperation = 'source-in'; gO.setTransform(1, 0, 0, 1, 0, 0); gO.drawImage(im, 0, 0, cvO.width, cvO.height);
          gL.drawImage(cvO, 0, 0); }); }
      // 1) o caminho inteiro, fino e brilhando de leve (com um brilho que corre pela linha)
      Object.values(C).forEach(c => { const L = c.P.luz; if (!L) return; const vis = (L.caminho == null ? 5 : +L.caminho) / 10; if (vis <= 0) return;
        const it = itens.find(q => q.c === c), w = Math.max(0.6, (+L.espessura || 3) * 0.35) * es * 1.6, n = c.xs.length, P_ = 6;
        for (let i = 0; i < n - 1; i += P_) { const j = Math.min(n - 1, i + P_), u = c.s[i], x = c.xs[i], y = c.ys[i];
          const g = ctxDe(c, (x + c.xs[j]) / 2, (y + c.ys[j]) / 2), cor = corLuz(L, it, u, 0);
          const brilho = vis * (0.55 + 0.45 * Math.sin(6.283 * (u * 2 - seg * 0.12)));
          g.beginPath(); g.moveTo(x * bw, y * bh); for (let k = i + 1; k <= j; k++) g.lineTo(c.xs[k] * bw, c.ys[k] * bh);
          g.strokeStyle = rgba(cor, 0.22 * brilho); g.lineWidth = w * 4.5; g.stroke();
          g.strokeStyle = rgba(cor, 0.95 * brilho); g.lineWidth = w; g.stroke();
          g.strokeStyle = rgba([255, 255, 255], 0.35 * brilho); g.lineWidth = w * 0.4; g.stroke(); } });
      // 2) o rastro de cada esfera: some com o tempo (mais grosso perto dela)
      itens.forEach(it => { const L = it.c.P.luz; if (!L) return; const h = it.hist; if (h.length < 2) return;
        const est = L.estilo || 'fina', dur = Math.max(0.15, +L.rastro || 1.4), w0 = Math.max(0.5, +L.espessura || 3) * es * (est === 'grossa' ? 2.6 : 1.1);
        for (let i = 1; i < h.length; i++) { const a = h[i - 1], b = h[i], idade = (seg - b[2]) / dur; if (idade >= 1) continue;
          const f = Math.pow(1 - idade, 1.6) * Math.min(a[3], b[3]), cor = corLuz(L, it, b[4], idade), g = (gF && b[5]) ? gF : gT;
          g.beginPath(); g.moveTo(a[0] * bw, a[1] * bh); g.lineTo(b[0] * bw, b[1] * bh);
          if (est === 'grossa' || est === 'multicor') { g.strokeStyle = rgba(cor, 0.12 * f); g.lineWidth = w0 * 3.2 * (1 - idade * 0.6); g.stroke(); }
          g.strokeStyle = rgba(cor, 0.75 * f); g.lineWidth = w0 * (1 - idade * 0.75); g.stroke();
          if (est !== 'brilhos') { g.strokeStyle = rgba([255, 255, 255], 0.35 * f * f); g.lineWidth = w0 * 0.35 * (1 - idade); g.stroke(); } } });
      // 3) partículas de luz que piscam e somem
      part = part.filter(p => seg - p.t < p.v);
      part.forEach(p => { const a = (seg - p.t) / p.v, x = (p.x + p.vx * (seg - p.t)) * bw, y = (p.y + p.vy * (seg - p.t)) * bh;
        const pis = (1 - a) * (0.45 + 0.55 * Math.abs(Math.sin((seg - p.t) * p.f + p.ph))), g = p.fr && gF ? gF : gT, r = p.s * es * 1.6;
        const gr = g.createRadialGradient(x, y, 0, x, y, r * 3); gr.addColorStop(0, rgba([255, 255, 255], pis)); gr.addColorStop(0.25, rgba(p.c, pis * 0.8)); gr.addColorStop(1, rgba(p.c, 0));
        g.fillStyle = gr; g.beginPath(); g.arc(x, y, r * 3, 0, 6.283); g.fill(); });
    }
    // espera a entrada 3D da página terminar: a esfera fica parada onde está na imagem e só então começa a andar
    const temEntrada = !!document.querySelector('.entrada3d.anim-css');
    const atraso = temEntrada ? Math.max(0, ...itens.map(it => parseFloat(getComputedStyle(it.el).getPropertyValue('--ent')) || 0)) + 1.1 : 0;
    const t0 = performance.now(); let segAnt = 0;
    (function passo(t){
      const bw = palco.clientWidth, bh = palco.clientHeight, seg = Math.max(0, (t - t0) / 1000 - atraso), dt = Math.max(0, Math.min(0.1, seg - segAnt)); segAnt = seg;
      itens.forEach(it => { let tau = mod(seg - it.base + it.off, it.c.total);
        const D = it.c.P.depois, nc = D && C[D.id];
        if (nc && seg > 0) { const J = junc(it.c, nc);
          if (it.prev != null && (it.prev <= tau ? (J.tau > it.prev && J.tau <= tau) : (J.tau > it.prev || J.tau <= tau))) {
            if (++it.cont >= (D.voltas || 1)) { const pA = posU(it.c, uDeTempo(it.c, tau)[0]), pB = posU(nc, J.uB);
              it.c = nc; it.off = tempoDeU(nc, J.uB); it.base = seg; it.tsl = seg; it.cont = 0; it.dx = pA[0] - pB[0]; it.dy = pA[1] - pB[1];
              tau = mod(it.off, nc.total); } } }
        it.prev = tau;
        const [u, pd] = uDeTempo(it.c, tau), p = posU(it.c, u);
        const k = Math.max(0, 1 - (seg - it.tsl) / 0.9), e = k * k * (3 - 2 * k), X = p[0] + it.dx * e, Y = p[1] + it.dy * e;
        it.mov.style.translate = ((X - it.c0[0]) * bw) + 'px ' + ((Y - it.c0[1]) * bh) + 'px';
        const op = opac(it.c, tau); it.mov.style.opacity = op < 0.999 ? String(op) : '';
        if (temBaixo || temOrb) { let z = pd && pd[3] && pd.md === 'baixo' ? String(2 * pd.nv - 1) : (it.z0 || '');
          const o = it.c.P.orb; if (o && frente(it.c, X, Y)) z = String(zDe(o.id) + 1);
          if (it.el.style.zIndex !== z) it.el.style.zIndex = z; }
        const modo = it.c.P.cor_troca;
        if (modo || it.alvo) { let t_ = null, m = 1e9;
          if (modo) alvosCor.forEach(q => { const d = Math.hypot(X - q.x, (Y - q.y) * ASP); if (d < q.r * 1.3 + it.r && d < m) { m = d; t_ = q.c; } });
          if (t_ && modo === 'pega') it.alvo = t_;
          const alvo = t_ || (modo === 'pega' ? it.alvo : null) || it.cor0, kk = 1 - Math.exp(-dt / 0.22);
          it.h += (mod(alvo[0] - it.h + 540, 360) - 180) * kk; it.sa += (alvo[1] - it.sa) * kk;
          // no meio da troca ela fica mais clara (passa pelo branco) em vez de atravessar o verde/roxo do círculo de cores
          const falta = Math.abs(mod(alvo[0] - it.h + 540, 360) - 180), desb = 1 - 0.75 * Math.min(1, falta / 100);
          const rot = mod(it.h - it.cor0[0] + 540, 360) - 180, s0 = it.cor0[1];
          const fl = (Math.abs(rot) < 0.8 && Math.abs(it.sa - s0) < 0.02) ? '' : (s0 < 0.18 ? 'sepia(1) saturate(' + (2 + 3 * it.sa).toFixed(2) + ') hue-rotate(' + (it.h - 38).toFixed(1) + 'deg)'
            : 'hue-rotate(' + rot.toFixed(1) + 'deg) saturate(' + (Math.max(0.5, Math.min(3, it.sa / Math.max(0.05, s0))) * desb).toFixed(2) + ')' + (desb < 0.98 ? ' brightness(' + (1 + 0.35 * (1 - desb)).toFixed(2) + ')' : ''));
          if (it.mov.style.filter !== fl) it.mov.style.filter = fl; }
        const L = it.c.P.luz, LN = it.c.P.linha;
        if ((L || LN) && cvT) { const fr = !!(gF && frente(it.c, X, Y)), h = it.hist, dur = Math.max(0.15, L ? +L.rastro || 1.4 : 0, LN ? LN.tempo || 1.6 : 0);
          h.push([X, Y, seg, seg > 0 ? op : 0, u, fr]); while (h.length > 2 && seg - h[0][2] > dur) h.shift();
          const nb = L ? (+L.brilhos || (L.estilo === 'brilhos' ? 6 : 0)) * 7 * dt * (seg > 0 ? op : 0) : 0;
          for (let n = Math.floor(nb + Math.random()); n > 0 && part.length < 900; n--) { const an = Math.random() * 6.283, rr = Math.random() * it.r * 0.9;
            part.push({x: X + Math.cos(an) * rr, y: Y + Math.sin(an) * rr / ASP, vx: (Math.random() - 0.5) * 0.004, vy: (Math.random() - 0.5) * 0.004 / ASP, t: seg,
                       v: 0.5 + Math.random() * 1.1, s: 0.6 + Math.random() * 1.6, f: 8 + Math.random() * 14, ph: Math.random() * 6.283, c: corLuz(L, it, u, Math.random()), fr}); } } });
      if (cvT) desenharLuz(seg, bw, bh);
      requestAnimationFrame(passo);
    })(t0);
  }
  // relâmpagos dentro das nuvens: clarões curtos + às vezes um raio fino, só onde a máscara de nuvem deixa
  const rc = document.getElementById('raios');
  if (rc && MOTOR !== 'nenhuma') {
    const cx = rc.getContext('2d'), rc2 = document.getElementById('raios2'), cx2 = rc2 ? rc2.getContext('2d') : cx;
    const ajustar = () => { const b = palco.getBoundingClientRect(); rc.width = b.width * Math.min(2, devicePixelRatio); rc.height = b.height * Math.min(2, devicePixelRatio);
      if (rc2) { rc2.width = rc.width; rc2.height = rc.height; } };
    addEventListener('resize', ajustar); ajustar();
    const mascara = new Image(); mascara.src = 'assets/nuvens.png';
    let alvos = [];
    // (10/11, Douglas) RAIOS DETALHADOS: o automático é a base; cada nuvem marcada pode ter o seu jeito
    // (só brilho / só raio / os dois / automático / desligado), comprimento, espessura, galhos, piscadas, duração,
    // intervalo, cores, direção, ordem. Ritmo geral: cada nuvem no seu tempo | em sequência (ordem) | todas juntas | aleatório.
    const RC = window.RAIOS || {}, GL = Object.assign({modo: 'auto', ritmo: 'aleatorio', intervalo_min: 1.8, intervalo_max: 6, comprimento: 5, espessura: 5,
      piscadas: 2, duracao: 150, cor_brilho: '#a08cff', cor_raio: '#ffffff', direcao: 'baixo', tamanho_brilho: 5, paleta: 'personalizada'}, RC.geral || {});
    // (10/11, Douglas) COR DOS RAIOS: branco | violeta | preto (núcleo escuro com brilho violeta) | personalizada (as duas cores)
    // | mistura (cada raio sorteia uma cor da lista) | auto (nuvem clara = branco, nuvem escura = violeta)
    const PALETAS = {branco: ['#ffffff', '#c9d4ff', 0], violeta: ['#f1dcff', '#9a46ff', 0], preto: ['#07000e', '#8a3dff', 1],
      rosa: ['#fff0fa', '#ff5fc8', 0], azul: ['#eef6ff', '#4f9dff', 0], dourado: ['#fff8e0', '#ffb43c', 0], vermelho: ['#fff0ee', '#ff3b3b', 0], verde: ['#effff2', '#3dff8a', 0]};
    const lumImg = new Image(); lumImg.src = 'assets/fundo.jpg'; let LUM = null;
    lumImg.onload = () => { const c = document.createElement('canvas'); c.width = 96; c.height = Math.max(1, Math.round(96 * lumImg.height / lumImg.width));
      const g = c.getContext('2d'); g.drawImage(lumImg, 0, 0, c.width, c.height); LUM = {w: c.width, h: c.height, d: g.getImageData(0, 0, c.width, c.height).data}; };
    const lumEm = (x, y) => { if (!LUM) return .5; let s = 0, n = 0; for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
        const X = Math.min(LUM.w - 1, Math.max(0, Math.round(x * LUM.w) + dx)), Y = Math.min(LUM.h - 1, Math.max(0, Math.round(y * LUM.h) + dy)), i = (Y * LUM.w + X) * 4;
        s += (.3 * LUM.d[i] + .59 * LUM.d[i + 1] + .11 * LUM.d[i + 2]) / 255; n++; } return s / n; };
    function corDoRaio(c, p){ let pal = c.paleta || 'personalizada';
      if (pal === 'mistura') { const l = String(c.cores_mistura || 'branco,violeta').split(/[,; ]+/).filter(Boolean); pal = l[Math.floor(Math.random() * l.length)] || 'branco'; }
      if (pal === 'auto') pal = lumEm(p[0], p[1]) < num(c.limite_escura, .42) ? (c.cor_escura || 'violeta') : (c.cor_clara || 'branco');
      if (PALETAS[pal]) return {cr: hexRgb(PALETAS[pal][0]), cb: hexRgb(PALETAS[pal][1]), escuro: !!PALETAS[pal][2]};
      if (/^#?[0-9a-f]{6}$/i.test(pal)) { const r = hexRgb(pal); return {cr: r.map(v => Math.round(v + (255 - v) * .75)), cb: r, escuro: false}; }
      return {cr: hexRgb(c.cor_raio), cb: hexRgb(c.cor_brilho), escuro: !!c.raio_escuro}; }
    const hexRgb = h => { const m = /^#?([0-9a-f]{6})$/i.exec(h || ''); if (!m) return [170, 150, 255]; const n = parseInt(m[1], 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
    const num = (v, d) => { const x = parseFloat(v); return isFinite(x) ? x : d; };
    let FONTES = [];
    mascara.onload = () => { const c = document.createElement('canvas'); c.width = 120; c.height = Math.round(120 * mascara.height / mascara.width);
      const g = c.getContext('2d'); g.drawImage(mascara, 0, 0, c.width, c.height); const d = g.getImageData(0, 0, c.width, c.height).data;
      for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) if (d[(y*c.width + x)*4 + 3] > 140) alvos.push([x / c.width, y / c.height]);
      const dentro = (p, b) => p[0] >= b[0] && p[0] <= b[0] + b[2] && p[1] >= b[1] && p[1] <= b[1] + b[3];
      const nv = (RC.nuvens || []).filter(n => n && n.caixa);
      nv.forEach((n, k) => { const cfg = Object.assign({}, GL, n); if (!n.modo || n.modo === 'geral') cfg.modo = GL.modo;
        let pts = alvos.filter(p => dentro(p, n.caixa)); if (!pts.length) pts = [[n.caixa[0] + n.caixa[2] / 2, n.caixa[1] + n.caixa[3] / 2]];
        FONTES.push({id: n.id, cfg, pts, ordem: num(n.ordem, k + 1)}); });
      const resto = alvos.filter(p => !nv.some(n => dentro(p, n.caixa)));
      if (resto.length && !RC.so_marcadas) FONTES.push({id: 'resto', cfg: Object.assign({}, GL), pts: resto, ordem: 999});
      FONTES = FONTES.filter(f => f.cfg.modo !== 'desligado').sort((a, b) => a.ordem - b.ordem);
      window.RAIOS_FONTES = FONTES.map(f => f.id + ':' + f.cfg.modo);
      iniciarRitmo(); };
    // (10/11, Douglas: "nuvem branca que dá uma piscada é simplista; quero o esbranquiçado mais sutil e um RAIO na nuvem")
    // 1) a nuvem acende POR DENTRO com a própria textura (o fundo somado, fraco), não com uma mancha branca lisa;
    // 2) raio de verdade: tronco em zigue-zague (deslocamento do ponto médio) + galhos que afinam, núcleo branco fino
    //    e brilho na cor da nuvem; pisca 2–3 vezes (estrobo) e some; sai da nuvem e vai descendo.
    const fundoImg = new Image(); fundoImg.src = 'assets/fundo.jpg';
    const tmp = document.createElement('canvas'), tg = tmp.getContext('2d');
    const clarões = [];
    function zigue(x0, y0, x1, y1, desv, nivel, saida){
      if (nivel === 0) { saida.push([x1, y1]); return; }
      const mx = (x0 + x1) / 2 + (Math.random() - .5) * desv, my = (y0 + y1) / 2 + (Math.random() - .5) * desv;
      zigue(x0, y0, mx, my, desv / 2, nivel - 1, saida); zigue(mx, my, x1, y1, desv / 2, nivel - 1, saida); }
    function raio(x, y, comp, c){
      c = c || {}; const dir = c.direcao || 'baixo';
      const a = (dir === 'cima' ? -Math.PI / 2 : dir === 'lados' ? (Math.random() < .5 ? 0 : Math.PI) : dir === 'qualquer' ? Math.random() * 2 * Math.PI : Math.PI / 2) + (Math.random() - .5) * 1.6;
      const x1 = x + Math.cos(a) * comp, y1 = y + Math.sin(a) * comp * 1.6;
      const tronco = [[x, y]]; zigue(x, y, x1, y1, comp * .35, 6, tronco);
      const galhos = [];
      const gq = (c.galhos === undefined || c.galhos === '' || c.galhos === null) ? null : Math.max(0, Math.round(num(c.galhos, 3)));
      const ng = gq === null ? 2 + Math.floor(Math.random() * 4) : gq;
      for (let i = 0; i < ng; i++) { const k = 8 + Math.floor(Math.random() * (tronco.length - 16)); const p = tronco[Math.max(1, k)];
        const ag = a + (Math.random() < .5 ? -1 : 1) * (.4 + Math.random() * .7), cg = comp * (.18 + Math.random() * .3);
        const g = [[p[0], p[1]]]; zigue(p[0], p[1], p[0] + Math.cos(ag) * cg, p[1] + Math.sin(ag) * cg * 1.6, cg * .4, 4, g); galhos.push(g); }
      return {tronco, galhos}; }
    function disparar(F){ const c = F.cfg, p = F.pts[Math.floor(Math.random() * F.pts.length)];
      const modo = c.modo === 'auto' ? (Math.random() < .7 ? 'os_dois' : 'brilho') : c.modo;
      const comp = (.05 + Math.random() * .07) * num(c.comprimento, 5) / 5;
      const rr = modo === 'brilho' ? null : raio(p[0], p[1], comp, c);
      const n = Math.max(1, Math.round(num(c.piscadas, 2)) + (Math.random() < .5 ? 1 : 0)), dur = num(c.duracao, 150), CR = corDoRaio(c, p);
      window.RAIOS_CORES = (window.RAIOS_CORES || []).concat([F.id + ':' + CR.cr.join('.') + (CR.escuro ? ':escuro' : '')]).slice(-40);
      for (let i = 0; i < n; i++) clarões.push({x: p[0], y: p[1], ini: performance.now() + i * (dur * .45 + Math.random() * 70), dur: dur * (.65 + Math.random() * .6),
        tam: (.07 + Math.random() * .08) * num(c.tamanho_brilho, 5) / 5, raio: rr, forca: i === 0 ? 1 : .55 + Math.random() * .3,
        brilho: modo !== 'raio', esp: num(c.espessura, 5) / 5, cb: CR.cb, cr: CR.cr, escuro: CR.escuro});
      window.RAIOS_CONTA = (window.RAIOS_CONTA || 0) + 1; }
    const espera = c => 1000 * (num(c.intervalo_min, 1.8) + Math.random() * Math.max(0, num(c.intervalo_max, 6) - num(c.intervalo_min, 1.8)));
    function iniciarRitmo(){ if (!FONTES.length) return; const r = GL.ritmo || 'aleatorio';
      if (r === 'independente') FONTES.forEach(F => { const vez = () => { disparar(F); setTimeout(vez, espera(F.cfg)); }; setTimeout(vez, 1000 * num(F.cfg.atraso, 0) + espera(F.cfg) * Math.random()); });
      else if (r === 'sequencia') { let k = 0; const vez = () => { const F = FONTES[k++ %% FONTES.length]; disparar(F); setTimeout(vez, espera(GL)); }; setTimeout(vez, 800); }
      else if (r === 'juntas') { const vez = () => { FONTES.forEach(F => setTimeout(() => disparar(F), 1000 * num(F.cfg.atraso, 0))); setTimeout(vez, espera(GL)); }; setTimeout(vez, 800); }
      else { const vez = () => { const tot = FONTES.reduce((a, F) => a + Math.max(.01, num(F.cfg.peso, 1)), 0); let x = Math.random() * tot, F = FONTES[0];
          for (const f of FONTES) { x -= Math.max(.01, num(f.cfg.peso, 1)); if (x <= 0) { F = f; break; } } disparar(F); setTimeout(vez, espera(GL)); }; setTimeout(vez, 1200); } }
    function linha(pts, larg, cor, brilho, corBrilho, g){ const G = g || cx; G.save(); G.lineJoin = 'round'; G.lineCap = 'round'; G.strokeStyle = cor; G.lineWidth = larg;
      G.shadowColor = corBrilho; G.shadowBlur = brilho; G.beginPath();
      pts.forEach((q, k) => k ? G.lineTo(q[0]*rc.width, q[1]*rc.height) : G.moveTo(q[0]*rc.width, q[1]*rc.height)); G.stroke(); G.restore(); }
    (function loop(t){
      cx.clearRect(0, 0, rc.width, rc.height); if (cx2 !== cx) cx2.clearRect(0, 0, rc.width, rc.height);
      for (let i = clarões.length - 1; i >= 0; i--) { const f = clarões[i], e = (t - f.ini) / f.dur;
        if (e < 0) continue; if (e > 1) { clarões.splice(i, 1); continue; }
        const a = Math.pow(Math.sin(e * Math.PI), .6) * f.forca, X = f.x * rc.width, Y = f.y * rc.height, R = f.tam * rc.width;
        // nuvem acesa por dentro: a própria nuvem (fundo) somada, recortada por um degradê suave — sutil
        if (f.brilho !== false && fundoImg.complete && fundoImg.naturalWidth) {
          tmp.width = Math.ceil(2*R); tmp.height = Math.ceil(2*R); tg.clearRect(0, 0, tmp.width, tmp.height);
          const sx = fundoImg.naturalWidth / rc.width, sy = fundoImg.naturalHeight / rc.height;
          tg.globalCompositeOperation = 'source-over'; tg.drawImage(fundoImg, (X - R) * sx, (Y - R) * sy, 2*R*sx, 2*R*sy, 0, 0, tmp.width, tmp.height);
          tg.globalCompositeOperation = 'destination-in'; const gm = tg.createRadialGradient(R, R, 0, R, R, R);
          gm.addColorStop(0, 'rgba(0,0,0,1)'); gm.addColorStop(.5, 'rgba(0,0,0,.5)'); gm.addColorStop(1, 'rgba(0,0,0,0)'); tg.fillStyle = gm; tg.fillRect(0, 0, tmp.width, tmp.height);
          cx.save(); cx.globalCompositeOperation = 'lighter'; cx.globalAlpha = .55 * a; cx.drawImage(tmp, X - R, Y - R); cx.globalAlpha = .22 * a; cx.drawImage(tmp, X - R, Y - R); cx.restore();
        }
        const cb = f.cb || [170, 150, 255], cr = f.cr || [255, 255, 255], B = (k) => `rgba(${cb[0]},${cb[1]},${cb[2]},${k})`, Rr = (k) => `rgba(${cr[0]},${cr[1]},${cr[2]},${k})`;
        if (f.brilho !== false) { const gl = cx.createRadialGradient(X, Y, 0, X, Y, R * .8); gl.addColorStop(0, `rgba(210,215,255,${.16*a})`); gl.addColorStop(1, B(0));
          cx.fillStyle = gl; cx.fillRect(X - R, Y - R, 2*R, 2*R); }
        if (f.raio && f.escuro) { const w0 = Math.max(.8, rc.width * .0011) * (f.esp || 1);
          // raio preto: brilho colorido somado (canvas de luz) + núcleo escuro por cima (canvas normal)
          f.raio.galhos.forEach(g => linha(g, w0 * 2.6, B(.4*a), 12, B(.9)));
          linha(f.raio.tronco, w0 * 3.8, B(.55*a), 18, B(1));
          f.raio.galhos.forEach(g => linha(g, w0 * .9, Rr(.85*a), 3, B(.6*a), cx2));
          linha(f.raio.tronco, w0 * 1.5, Rr(a), 5, B(.8*a), cx2); }
        else if (f.raio) { const w0 = Math.max(.8, rc.width * .0011) * (f.esp || 1);
          f.raio.galhos.forEach(g => { linha(g, w0 * 2.2, B(.35*a), 10, B(.9)); linha(g, w0 * .6, Rr(.8*a), 4, B(1)); });
          linha(f.raio.tronco, w0 * 3.2, B(.45*a), 16, B(1));
          linha(f.raio.tronco, w0, Rr(a), 6, B(1)); } }
      requestAnimationFrame(loop);
    })(0);
  }
  // Three.js: campo de partículas 3D com as cores da imagem
  const cv = document.getElementById('fundo3d');
  if (cv && window.THREE) {
    const r = new THREE.WebGLRenderer({canvas:cv, alpha:true, antialias:true});
    const cena = new THREE.Scene(); const cam = new THREE.PerspectiveCamera(60, 1, .1, 100); cam.position.z = 12;
    const N = 1400, pos = new Float32Array(N*3), col = new Float32Array(N*3);
    for (let i=0;i<N;i++){ pos[i*3]=(Math.random()-.5)*30; pos[i*3+1]=(Math.random()-.5)*18; pos[i*3+2]=(Math.random()-.5)*20;
      const c = new THREE.Color(CORES[i %% CORES.length] || '#88aaff'); col[i*3]=c.r; col[i*3+1]=c.g; col[i*3+2]=c.b; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos,3)); g.setAttribute('color', new THREE.BufferAttribute(col,3));
    const tc = document.createElement('canvas'); tc.width = tc.height = 64; const cx = tc.getContext('2d');
    const gr = cx.createRadialGradient(32,32,0,32,32,32); gr.addColorStop(0,'rgba(255,255,255,1)'); gr.addColorStop(.3,'rgba(255,255,255,.55)'); gr.addColorStop(1,'rgba(255,255,255,0)');
    cx.fillStyle = gr; cx.fillRect(0,0,64,64);
    const pts = new THREE.Points(g, new THREE.PointsMaterial({size:.16, map:new THREE.CanvasTexture(tc), vertexColors:true, transparent:true, opacity:.9, blending:THREE.AdditiveBlending, depthWrite:false}));
    cena.add(pts); let mx=0,my=0;
    palco.addEventListener('pointermove', ev => { const b = palco.getBoundingClientRect(); mx=(ev.clientX-b.left)/b.width-.5; my=(ev.clientY-b.top)/b.height-.5; });
    const ajustar = () => { const b = palco.getBoundingClientRect(); r.setSize(b.width, b.height, false); r.setPixelRatio(Math.min(2, devicePixelRatio)); cam.aspect = b.width/b.height; cam.updateProjectionMatrix(); };
    addEventListener('resize', ajustar); ajustar();
    (function loop(t){ pts.rotation.y = t*.00004 + mx*.4; pts.rotation.x = my*.25; r.render(cena, cam); requestAnimationFrame(loop); })(0);
  }
})();
</script>
</body>
</html>
""" % (W, H, esc(op.get("titulo") or "Site gerado"), "\n".join(cab), rgb(an.get("cor_borda") or [10, 10, 20]), fonte,
       W, H, W, H, W, H,
       " ".join(classe_body), esc(op.get("titulo") or "site"),
       canvas3d, svg_txt, corpo, textos, ajuda,
       CDN["bootstrap_js"] if base == "bootstrap" else "",
       cores_js, json.dumps(anim), "true" if op.get("entrada3d") else "false")).replace("__CSS_V3__", (E3.CSS + E3.CSS_V4).replace("%%", "%")).replace(
           "</body>", '<script src="assets/esfera3d.js"></script>\n</body>')


def _vagas_irmas(img, vagas):
    """(17/11) a vaga marcada vira modelo: acha as outras do mesmo desenho na mesma fileira (vaga vazia com "+")."""
    H, W = img.shape[:2]
    out = [list(v["caixa"]) for v in vagas]
    cinza = cv2.cvtColor(img[..., :3], cv2.COLOR_BGR2GRAY)
    for v in vagas:
        x, y, w, h = v["caixa"]
        x0, y0, x1, y1 = int(x * W), int(y * H), int((x + w) * W), int((y + h) * H)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        mod = cinza[y0:y1, x0:x1]
        fy0, fy1 = max(0, y0 - (y1 - y0) // 3), min(H, y1 + (y1 - y0) // 3)
        faixa = cinza[fy0:fy1, :]
        r = cv2.matchTemplate(faixa, mod, cv2.TM_CCOEFF_NORMED)
        while True:
            _, mx, _, (px, py) = cv2.minMaxLoc(r)
            if mx < 0.62:
                break
            c = [px / W, (fy0 + py) / H, (x1 - x0) / W, (y1 - y0) / H]
            if not any(abs(c[0] - q[0]) < 0.5 * q[2] and abs(c[1] - q[1]) < 0.5 * q[3] for q in out):
                out.append(c)
            r[max(0, py - (y1 - y0) // 2):py + (y1 - y0) // 2 + 1, max(0, px - (x1 - x0) // 2):px + (x1 - x0) // 2 + 1] = -1
    out.sort(key=lambda c: (round(c[1] * 20), c[0]))
    return out


def _fila_de_arrastar(pagina, vagas, els, img, pasta):
    """(17/11, doug: itens do catálogo se arrastam para a fila) cartões viram itens arrastáveis; o desenho que anda é a
    esfera do cartão (sem o nome); soltos nas vagas, formam a fila (CIS_JOGO.fila())."""
    import re as _re
    cx_vagas = _vagas_irmas(img, vagas)
    cartoes = [e for e in els if e.get("tipo") == "cartao" and e.get("caixa") and not e.get("ignorar")]
    esferas = [e for e in els if e.get("tipo") == "esfera" and e.get("caixa") and not e.get("ignorar")]
    itens = []
    for c in cartoes:
        x, y, w, h = c["caixa"]
        dentro = [q for q in esferas if x <= q["caixa"][0] + q["caixa"][2] / 2 <= x + w and y <= q["caixa"][1] + q["caixa"][3] / 2 <= y + h]
        if dentro:
            d = max(dentro, key=lambda q: q["caixa"][2] * q["caixa"][3])["caixa"]
        else:
            lado = min(w, h * 0.65 * img.shape[0] / img.shape[1])
            d = [x + (w - lado) / 2, y + 0.04 * h, lado, lado * img.shape[1] / img.shape[0]]
        txt = str(c.get("texto") or "")
        # número do cartão ("01"; o leitor às vezes lê "o2"/"O3"): o/O junto de algarismo é zero
        txt = _re.sub(r"\b[oO](\d)\b", r"0\1", txt)
        num = _re.search(r"\b(\d{1,3})\b", txt)
        nome = _re.sub(r"\b\d{1,3}\b", "", txt).strip()
        # nome = as palavras em MAIÚSCULAS (o título do cartão); a categoria vem depois
        maius = _re.findall(r"[A-ZÁÂÃÀÉÊÍÓÔÕÚÇ]{2,}(?:\s+(?:DE|DO|DA|E)?\s*[A-ZÁÂÃÀÉÊÍÓÔÕÚÇ]{2,})*", nome)
        if maius:
            nome = max(maius, key=len)
        itens.append(dict(id=c["id"], caixa=c["caixa"], desenho=[round(t, 5) for t in d], nome=nome[:60], valor=num.group(1) if num else ""))
    if not itens:
        return pagina
    dados = dict(itens=itens, vagas=[dict(id="v%d" % (i + 1), caixa=[round(t, 5) for t in c]) for i, c in enumerate(cx_vagas)])
    shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "fila_site.js"), os.path.join(pasta, "assets", "fila_site.js"))
    return pagina.replace("</body>", '<script>window.CIS_FILA = %s;</script>\n<script src="assets/fila_site.js"></script>\n</body>' % json.dumps(dados, ensure_ascii=False), 1)
