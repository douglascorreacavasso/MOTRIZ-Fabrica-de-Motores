# -*- coding: utf-8 -*-
"""
Analisador de imagem -> estrutura de site.
Tudo local e gratuito: OpenCV (formas, círculos, bordas, recorte de fundo)
+ Tesseract (texto, por+eng). Modelo de visão local (Ollama qwen2.5vl) é opcional.

Saída: dicionário com tamanho da imagem, paleta, tipo de fundo e lista de
elementos com caixa normalizada (0..1) e tipo:
  botao, botao_icone, campo, cartao, painel, texto, esfera, seta, trajetoria, orbita
"""
import os, re, json, math, subprocess, tempfile, base64, urllib.request, difflib, time, unicodedata
import numpy as np
import os

import cv2
import interface_modern as UI_MOD

TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
REJEITADOS = None   # lista preenchida durante a análise (esferas candidatas descartadas)
MAX_ANALISE = 1600
SEM_JANELA = 0x08000000  # CREATE_NO_WINDOW


# ---------------------------------------------------------------- leitura
def ler_imagem(caminho=None, dados=None):
    buf = np.fromfile(caminho, dtype=np.uint8) if dados is None else np.frombuffer(dados, np.uint8)
    im = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
    if im is None:
        # (16/11) AVIF/HEIC/GIF/ICO, arquivo com a extensão trocada (AVIF chamado .jpg) ou estragado: o leitor robusto
        # da marca d'água (imagem_robusta) já sabe ler; antes a análise parava com "formato não suportado"
        try:
            import imagem_robusta as IR
            im, _rel = IR.ler(buf.tobytes(), os.path.basename(caminho) if caminho else "imagem")
        except Exception:
            im = None
    if im is None:
        raise ValueError("Não consegui ler a imagem (formato não suportado).")
    if im.dtype != np.uint8:
        im = cv2.convertScaleAbs(im, alpha=255.0 / max(1, im.max()))
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    elif im.shape[2] == 4:
        a = im[:, :, 3:4].astype(np.float32) / 255.0
        im = (im[:, :, :3].astype(np.float32) * a).astype(np.uint8)
    return im


def escrever_imagem(caminho, img, qualidade=90):
    ext = os.path.splitext(caminho)[1].lower()
    params = [cv2.IMWRITE_JPEG_QUALITY, qualidade] if ext in (".jpg", ".jpeg") else [cv2.IMWRITE_PNG_COMPRESSION, 6]
    ok, buf = cv2.imencode(ext, img, params)
    if not ok:
        raise IOError("falha ao codificar " + caminho)
    buf.tofile(caminho)


# ---------------------------------------------------------------- utilidades de caixa
def area(b):
    return max(0, b[2]) * max(0, b[3])


def inter(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return max(0, x1 - x0) * max(0, y1 - y0)


def iou(a, b):
    i = inter(a, b)
    u = area(a) + area(b) - i
    return i / u if u else 0


def contido(dentro, fora, tol=0.8):
    a = area(dentro)
    return a > 0 and inter(dentro, fora) / a >= tol


def uniao(bs):
    x0 = min(b[0] for b in bs); y0 = min(b[1] for b in bs)
    x1 = max(b[0] + b[2] for b in bs); y1 = max(b[1] + b[3] for b in bs)
    return [x0, y0, x1 - x0, y1 - y0]


# ---------------------------------------------------------------- OCR (Tesseract)
def _tesseract(img_gray, psm=11):
    fd, p = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        cv2.imwrite(p, img_gray)
        r = subprocess.run([TESSERACT, p, "stdout", "-l", "por+eng", "--psm", str(psm), "tsv"],
                           capture_output=True, timeout=180, creationflags=SEM_JANELA)
        txt = r.stdout.decode("utf-8", "replace")
    except Exception:
        txt = ""
    finally:
        try: os.remove(p)
        except OSError: pass
    palavras = []
    for ln in txt.splitlines()[1:]:
        c = ln.split("\t")
        if len(c) < 12 or c[0] != "5":
            continue
        t = c[11].strip()
        if not t:
            continue
        try:
            conf = float(c[10])
        except ValueError:
            continue
        palavras.append(dict(x=int(c[6]), y=int(c[7]), w=int(c[8]), h=int(c[9]), conf=conf, t=t))
    return palavras


_ALNUM = re.compile(r"[0-9A-Za-zÀ-ÿ]")


def _palavra_boa(p, H):
    t = p["t"]
    n = len(_ALNUM.findall(t))
    if n == 0:
        return t in ("→", "->", ">", "+", "×", "—>")
    if n / max(1, len(t)) < 0.6:
        return False
    if p["h"] < 6 or p["h"] > 0.3 * H:
        return False
    if n == 1:
        return p["conf"] >= 75
    if n == 2:
        return p["conf"] >= 62
    return p["conf"] >= 45


def _ler_linha(img, bx):
    """Lê UMA linha de texto dentro da caixa (cinza e menor canal, psm 7). Devolve (texto, conf, caixa_do_texto) ou None."""
    H, W = img.shape[:2]
    x0, x1 = int(max(0, bx[0] + 0.03 * bx[2])), int(min(W, bx[0] + 0.97 * bx[2]))
    y0, y1 = int(max(0, bx[1])), int(min(H, bx[1] + bx[3]))
    rec = img[y0:y1, x0:x1]
    if rec.size == 0:
        return None
    melhor = None
    for var in (cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY), rec.min(axis=2)):
        g = var.copy()
        if np.median(g) < 128:
            g = 255 - g
        g = cv2.resize(g, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        g = cv2.copyMakeBorder(g, 20, 20, 20, 20, cv2.BORDER_REPLICATE)
        ps = [p for p in _tesseract(g, 7) if p["conf"] >= 60 and _ALNUM.search(p["t"])]
        if not ps:
            continue
        txt = " ".join(p["t"] for p in ps)
        n = len(_ALNUM.findall(txt)); conf = float(np.mean([p["conf"] for p in ps]))
        if melhor is None or n * conf > melhor[0]:
            cx0 = x0 + (min(p["x"] for p in ps) - 20) / 3.0
            cx1 = x0 + (max(p["x"] + p["w"] for p in ps) - 20) / 3.0
            cy0 = y0 + (min(p["y"] for p in ps) - 20) / 3.0
            cy1 = y0 + (max(p["y"] + p["h"] for p in ps) - 20) / 3.0
            melhor = (n * conf, txt, conf, [cx0, cy0, cx1 - cx0, cy1 - cy0], n)
    if not melhor:
        return None
    return melhor[1], melhor[2], melhor[3], melhor[4]


def promover_botoes(img, elementos, H, W):
    """Pílula/retângulo de botão com texto legível que foi classificado como outra coisa vira botão."""
    novos = []
    for el in elementos:
        if el["tipo"] not in ("botao_icone", "cartao", "painel", "info", "trajetoria", "orbita") or el.get("texto") and el["tipo"] == "info":
            continue
        x, y, w, h = el["caixa"]
        if not (0.025 * H <= h <= 0.14 * H and 1.8 <= w / max(1.0, h) <= 9):
            continue
        if el["tipo"] in ("trajetoria", "orbita"):
            el["raio_borda"] = h / 2.0       # o contorno da pílula foi lido como trajetória: o botão é a pílula
        raio = float(el.get("raio_borda") or 0)
        if el["tipo"] in ("info", "painel", "cartao") and raio < 0.4 * h:
            continue          # caixa de cantos pouco arredondados = área de informação/cartão, não botão (regra do Douglas)
        # (10/11, Douglas: "um dos três de baixo virou botão") caixa em cima de uma área de informação, ou na mesma
        # fileira de áreas de informação da mesma altura, é mais uma área de informação, não botão
        def _sobre(a, b):
            ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
            return ix * iy / max(1e-6, min(a[2] * a[3], b[2] * b[3]))
        if any(o is not el and o["tipo"] in ("info", "cartao", "painel") and (
                _sobre(el["caixa"], o["caixa"]) > 0.4 or
                (abs((o["caixa"][1] + o["caixa"][3] / 2) - (y + h / 2)) < 0.35 * h and 0.7 < o["caixa"][3] / max(1.0, h) < 1.4))
               for o in elementos):
            el["vizinha_de_info"] = True
            continue
        lido = _ler_linha(img, el["caixa"])
        if not lido:
            continue
        txt, conf, tcx, n = lido
        if n < 3 or conf < 70 or (el["tipo"] in ("trajetoria", "orbita") and (n < 4 or conf < 80)):
            continue
        el["tipo_antes"] = el["tipo"]
        el["tipo"] = "botao"
        el["texto"] = txt
        el["texto_conf"] = round(conf, 1)
        el["texto_caixa"] = tcx
        el["promovido"] = True
        novos.append(el)
    # trajetória que é só o contorno do botão promovido sai
    if novos:
        def iou_(a, b):
            ax0, ay0, ax1, ay1 = a[0], a[1], a[0] + a[2], a[1] + a[3]
            bx0, by0, bx1, by1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
            inter = max(0, min(ax1, bx1) - max(ax0, bx0)) * max(0, min(ay1, by1) - max(ay0, by0))
            return inter / max(1e-6, min(a[2] * a[3], b[2] * b[3]))
        def dentro(e, b):
            cx, cy = e["caixa"][0] + e["caixa"][2] / 2, e["caixa"][1] + e["caixa"][3] / 2
            return b["caixa"][0] <= cx <= b["caixa"][0] + b["caixa"][2] and b["caixa"][1] <= cy <= b["caixa"][1] + b["caixa"][3]
        elementos[:] = [e for e in elementos if not (
            (e["tipo"] in ("trajetoria", "orbita", "seta") and e not in novos and any(iou_(e["caixa"], b["caixa"]) > 0.5 for b in novos)) or
            (e["tipo"] == "texto" and any(dentro(e, b) for b in novos)))]


def ocr(img):
    """Devolve linhas de texto (coordenadas na escala de img)."""
    H, W = img.shape[:2]
    v = img.max(axis=2)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    escuro = float(np.median(v)) < 120
    f = min(2.0, max(1.0, 2200.0 / W))
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    variantes = []
    if escuro:
        variantes.append(255 - cv2.normalize(v, None, 0, 255, cv2.NORM_MINMAX))
        variantes.append(255 - clahe.apply(gray))
        variantes.append(255 - gray)
    else:
        variantes.append(gray)
        variantes.append(clahe.apply(gray))
        variantes.append(gray)
    todas = []
    passes = [(variantes[0], 11), (variantes[1], 11), (variantes[2], 3)]
    for var, psm in passes:
        big = cv2.resize(var, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC) if f > 1 else var
        for p in _tesseract(big, psm):
            p = dict(p, x=p["x"] / f, y=p["y"] / f, w=p["w"] / f, h=p["h"] / f)
            if _palavra_boa(p, H):
                todas.append(p)
    # junta duplicadas das variantes
    todas.sort(key=lambda p: -p["conf"])
    unicas = []
    for p in todas:
        b = [p["x"], p["y"], p["w"], p["h"]]
        if any(iou(b, [q["x"], q["y"], q["w"], q["h"]]) > 0.4 for q in unicas):
            continue
        unicas.append(p)
    # agrupa em linhas
    unicas.sort(key=lambda p: (p["y"] + p["h"] / 2, p["x"]))
    linhas = []
    for p in sorted(unicas, key=lambda p: p["x"]):
        cy = p["y"] + p["h"] / 2
        melhor = None
        for ln in linhas:
            lb = ln["caixa"]
            lcy = lb[1] + lb[3] / 2
            hm = max(lb[3], p["h"])
            ov = min(lb[1] + lb[3], p["y"] + p["h"]) - max(lb[1], p["y"])
            if ov < 0.45 * min(lb[3], p["h"]):
                continue
            if max(lb[3], p["h"]) / max(1, min(lb[3], p["h"])) > 1.8:
                continue
            gap = p["x"] - (lb[0] + lb[2])
            if -0.3 * hm < gap < 1.6 * hm and abs(cy - lcy) < 0.5 * hm:
                melhor = ln
                break
        if melhor is None:
            linhas.append(dict(palavras=[p], caixa=[p["x"], p["y"], p["w"], p["h"]]))
        else:
            melhor["palavras"].append(p)
            melhor["caixa"] = uniao([melhor["caixa"], [p["x"], p["y"], p["w"], p["h"]]])
    saida = []
    for ln in linhas:
        ps = sorted(ln["palavras"], key=lambda p: p["x"])
        if any(p["conf"] >= 80 for p in ps):
            # tira palavras-lixo (brilho lido como letra) de uma linha boa
            ps = [p for p in ps if p["conf"] >= 60 and (len(_ALNUM.findall(p["t"])) / max(1, len(p["t"])) >= 0.75
                                                         or p["t"] in ("→", "->", ">", "+", "—>"))] or ps
            ln["caixa"] = uniao([[p["x"], p["y"], p["w"], p["h"]] for p in ps])
        texto = " ".join(p["t"] for p in ps)
        conf = float(np.mean([p["conf"] for p in ps]))
        n = len(_ALNUM.findall(texto))
        if n == 0:
            continue
        if n <= 2 and len(ps) == 1 and conf < 75:
            continue
        if n >= 3 and conf < 52 and len(ps) == 1:
            continue
        hmed = float(np.median([p["h"] for p in ps]))
        saida.append(dict(texto=texto, caixa=[float(c) for c in ln["caixa"]], conf=round(conf, 1), h=hmed))
    return saida


# ---------------------------------------------------------------- bordas e caixas
def _borda(e, b):
    H, W = e.shape
    x, y, w, h = [int(round(c)) for c in b]
    if w < 6 or h < 6:
        return 0, 0
    t = max(2, int(round(min(w, h) * 0.06)))
    r = int(min(w, h) * 0.3)
    x0, x1, y0, y1 = x, x + w, y, y + h
    def fr(a, eixo):
        if not a.size:
            return 0.0
        hit = a.any(axis=eixo)
        # linha contínua (borda de verdade) e não pontinhos espalhados
        hp = np.concatenate([[0], hit.astype(np.int8), [0]])
        d = np.diff(hp)
        ini, fim = np.where(d == 1)[0], np.where(d == -1)[0]
        maior = (fim - ini).max() if len(ini) else 0
        return float(min(hit.mean(), 1.6 * maior / len(hit)))
    s = [fr(e[max(0, y0 - 1):y0 + t, x0 + r:x1 - r], 0),
         fr(e[y1 - t:min(H, y1 + 1), x0 + r:x1 - r], 0),
         fr(e[y0 + r:y1 - r, max(0, x0 - 1):x0 + t], 1),
         fr(e[y0 + r:y1 - r, x1 - t:min(W, x1 + 1)], 1)]
    return min(s), sum(s) / 4


def _raio_canto(e, b):
    """Raio aproximado do canto arredondado (distância diagonal até a borda)."""
    x, y, w, h = [int(round(c)) for c in b]
    H, W = e.shape
    lim = int(min(w, h) * 0.5)
    ds = []
    for (cx, cy, sx, sy) in ((x, y, 1, 1), (x + w - 1, y, -1, 1), (x, y + h - 1, 1, -1), (x + w - 1, y + h - 1, -1, -1)):
        for d in range(lim):
            px, py = cx + sx * d, cy + sy * d
            if 0 <= px < W and 0 <= py < H and e[max(0, py - 1):py + 2, max(0, px - 1):px + 2].any():
                ds.append(d)
                break
    if not ds:
        return min(w, h) * 0.2
    return float(min(min(w, h) / 2, np.median(ds) / 0.414))


def caixas_por_contorno(e, H, W):
    ed = cv2.dilate(e, np.ones((3, 3), np.uint8), 1)
    cnts, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    cand = []
    for c in cnts:
        x, y, w, h = cv2.boundingRect(c)
        if w < 0.025 * W or h < 0.022 * H or (w > 0.985 * W and h > 0.985 * H):
            continue
        if w * h < 0.0012 * W * H:
            continue
        mn, md = _borda(e, [x, y, w, h])
        if mn >= 0.5 and md >= 0.7:
            cand.append(dict(caixa=[x, y, w, h], score=md))
    cand.sort(key=lambda c: -area(c["caixa"]))
    fic = []
    for c in cand:
        if any(iou(c["caixa"], f["caixa"]) > 0.72 for f in fic):
            continue
        fic.append(c)
    for c in fic:
        c["raio"] = _raio_canto(e, c["caixa"])
    return fic


def caixa_em_volta_do_texto(e, ln):
    """Procura a moldura (pílula/retângulo) em volta de uma linha de texto."""
    H, W = e.shape
    x, y, w, h = [int(round(c)) for c in ln["caixa"]]
    hh = max(6, int(round(ln["h"])))
    xs0, xs1 = x + int(w * 0.12), x + w - int(w * 0.12)
    if xs1 - xs0 < 4:
        xs0, xs1 = x, x + w
    def frac(yy):
        band = e[max(0, yy - 1):yy + 2, xs0:xs1]
        return float(band.any(axis=0).mean()) if band.size else 0.0
    top = bot = None
    for d in range(int(0.25 * hh) + 1, int(2.2 * hh) + 1):
        if y - d < 1:
            break
        if frac(y - d) > 0.72:
            top = y - d
            break
    for d in range(int(0.25 * hh) + 1, int(2.2 * hh) + 1):
        if y + h + d > H - 2:
            break
        if frac(y + h + d) > 0.72:
            bot = y + h + d
            break
    if top is None or bot is None:
        return None
    bh = bot - top
    if bh < 1.3 * hh or bh > 4.8 * hh:
        return None
    m1, m2 = y - top, bot - (y + h)
    if max(m1, m2) > 3.2 * max(1, min(m1, m2)):
        return None
    lim = int(max(4, 0.35 * hh))
    def trace(yy, x_ini, passo):
        band = e[max(0, yy - 2):yy + 3].any(axis=0)
        gap, xx, ult = 0, x_ini, x_ini
        while 0 < xx < W - 1:
            if band[xx]:
                ult, gap = xx, 0
            else:
                gap += 1
                if gap > lim:
                    break
            xx += passo
        return ult
    lt = max(trace(top, xs0, -1), trace(bot, xs0, -1))
    rt = min(trace(top, xs1, 1), trace(bot, xs1, 1))
    mid = (top + bot) // 2
    q = max(2, int(bh * 0.22))
    def extremo(x_ini, passo):
        ult = x_ini
        for k in range(int(bh * 0.65) + 4):
            xx = x_ini + passo * k
            if not (1 <= xx < W - 1):
                break
            if e[mid - q:mid + q, xx - 1:xx + 2].any():
                ult = xx
        return ult
    left, right = extremo(lt, -1), extremo(rt, 1)
    bw = right - left
    if bw < w + 0.6 * hh or bw > w + 16 * hh or bw > 0.7 * W:
        return None
    ml, mr = x - left, right - (x + w)
    if min(ml, mr) < 0.25 * hh or max(ml, mr) > 6 * max(1, min(ml, mr)):
        return None
    # as laterais precisam existir de verdade (coluna com borda perto do meio)
    for xx in (left, right):
        col = e[mid - q:mid + q, max(0, xx - 2):xx + 3].any(axis=1)
        if col.size == 0 or col.mean() < 0.5:
            return None
    raio = float(min(bh / 2, max(2, lt - left + 1)))
    return dict(caixa=[left, top, bw, bh], score=0.8, raio=raio)


# ---------------------------------------------------------------- círculos (esferas)
def _suporte_circulo(e, cx, cy, r, n=96):
    H, W = e.shape
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    hit = np.zeros(n, bool)
    for dr in (-3, -2, -1, 0, 1, 2, 3):
        xs = np.clip((cx + (r + dr) * np.cos(ang)).astype(int), 0, W - 1)
        ys = np.clip((cy + (r + dr) * np.sin(ang)).astype(int), 0, H - 1)
        hit |= e[ys, xs] > 0
    return float(hit.mean())


def _anel(img1, cx, cy, r0, r1):
    H, W = img1.shape[:2]
    x0, x1 = int(max(0, cx - r1)), int(min(W, cx + r1 + 1))
    y0, y1 = int(max(0, cy - r1)), int(min(H, cy + r1 + 1))
    if x1 <= x0 or y1 <= y0:
        return np.zeros((0,), img1.dtype)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    m = (d >= r0) & (d < r1)
    return img1[y0:y1, x0:x1][m]


def _suporte_radial(gx, gy, cx, cy, r, n=72):
    """Fração do contorno onde existe gradiente forte apontando para o centro/fora (borda redonda de verdade)."""
    H, W = gx.shape
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    melhor = np.zeros(n)
    x0, x1 = int(max(0, cx - r)), int(min(W, cx + r + 1))
    y0, y1 = int(max(0, cy - r)), int(min(H, cy + r + 1))
    reg = np.hypot(gx[y0:y1, x0:x1], gy[y0:y1, x0:x1])
    lim = max(14.0, 0.3 * float(np.percentile(reg, 90))) if reg.size else 14.0
    for dr in np.linspace(-0.05, 0.05, 5) * r:
        xs = np.clip((cx + (r + dr) * ca).astype(int), 0, W - 1)
        ys = np.clip((cy + (r + dr) * sa).astype(int), 0, H - 1)
        g1, g2 = gx[ys, xs], gy[ys, xs]
        mag = np.hypot(g1, g2)
        cosr = np.abs(g1 * ca + g2 * sa) / (mag + 1e-6)
        ok = (mag > lim) & (cosr > 0.85)
        melhor = np.maximum(melhor, ok.astype(float))
    setores = melhor.reshape(12, -1).max(axis=1)
    return float(melhor.mean()), float(setores.mean())


def esferas_por_cor(img):
    """Discos coloridos/brilhantes e redondos (esferas sobre fundo escuro ou claro)."""
    H, W = img.shape[:2]
    mind = min(H, W)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    S, V = hsv[:, :, 1], hsv[:, :, 2]
    fundo_v = float(np.median(V))
    mascaras = [((S > 80) & (V > 120)), (V > max(190, fundo_v + 70))]
    achados = []
    for m in mascaras:
        m = m.astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for c in cnts:
            af = cv2.contourArea(c)
            if af < (0.008 * mind) ** 2 * 3.14 or af > (0.3 * mind) ** 2 * 3.14:
                continue
            per = cv2.arcLength(c, True)
            circ = 4 * np.pi * af / max(1, per * per)
            (cx, cy), r = cv2.minEnclosingCircle(c)
            enche = af / (np.pi * r * r + 1e-6)
            if circ < 0.72 or enche < 0.72:
                continue
            x, y, w, h = cv2.boundingRect(c)
            real = float((m[y:y + h, x:x + w] > 0).sum())
            if real / max(1, af) < 0.6:      # anel (letra O) e não disco
                continue
            achados.append(dict(cx=float(cx), cy=float(cy), r=float(r), sup=circ, con=enche, score=circ + enche))
    return achados


def esferas_brancas(img):
    """Esfera de vidro BRANCA grande cercada de raios e linhas (página 20: o contorno com raios não é redondo e o
    Hough não propõe). Disco quase branco; os raios e fios saem com uma abertura grande; o raio é o do maior círculo
    que cabe dentro do disco (transformada de distância), que não sofre com os raios."""
    H, W = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = ((hsv[:, :, 2] > 200) & (hsv[:, :, 1] < 110)).astype(np.uint8)
    k = int(0.04 * W) | 1
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, el), cv2.MORPH_CLOSE, el)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    saida = []
    for i in range(1, n):
        comp = (lab == i).astype(np.uint8)
        # 29/11 (Claude, ficha cis_laco_criticos desistiu 4x): borda de fundo antes da distância. Sem nenhum pixel 0
        # (tela toda clara) o OpenCV devolve 3,4e38 e o cv2.circle quebrava com "int too big to convert".
        # Só nesse caso (nenhum fundo) põe a borda: nas outras 53 telas o resultado fica igual ao de antes.
        if comp.min() == 0:
            dt = cv2.distanceTransform(comp, cv2.DIST_L2, 5)
        else:
            dt = cv2.distanceTransform(cv2.copyMakeBorder(comp, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0), cv2.DIST_L2, 5)[1:-1, 1:-1]
        r_in = float(dt.max())
        if not np.isfinite(r_in) or r_in > max(H, W):
            continue
        if r_in < 0.03 * W:
            continue
        y, x = np.unravel_index(int(np.argmax(dt)), dt.shape)
        # o disco tem que encher o círculo inscrito ampliado (não é faixa nem nuvem)
        mk = np.zeros_like(comp); cv2.circle(mk, (int(x), int(y)), int(r_in * 1.05), 1, -1)
        if (comp & mk).sum() / max(1, mk.sum()) < 0.85:
            continue
        # centro pelo círculo que envolve o disco; raio onde o brilho CAI (borda do vidro), medido em 72 raios
        cs_, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        (ex, ey), er = cv2.minEnclosingCircle(max(cs_, key=cv2.contourArea))
        V = hsv[:, :, 2].astype(np.float32)
        rs = np.linspace(0.6 * er, 0.98 * er, 40)
        t = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        perfil = []
        for rr in rs:
            xs = np.clip((ex + rr * np.cos(t)).astype(int), 0, W - 1); ys = np.clip((ey + rr * np.sin(t)).astype(int), 0, H - 1)
            perfil.append(float(np.median(V[ys, xs])))
        dv = np.diff(np.array(perfil))
        r_b = float(rs[int(np.argmin(dv)) + 1]) if len(dv) else er
        saida.append(dict(cx=float(ex), cy=float(ey), r=max(r_in, r_b), sup=0.8, con=1.5, score=2.0, branca=True))
    return saida


def manchas_luminosas(img):
    """Esferas muito claras (brancas/brilhantes) que o Hough perde por causa do brilho em volta."""
    H, W = img.shape[:2]
    mind = min(H, W)
    V = img.max(axis=2)
    saida = []
    for lim in (215, 185):
        m = (V > lim).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
        for i in range(1, n):
            x, y, w, h, a = st[i]
            if a < (0.05 * mind) ** 2 * 3.14 or max(w, h) > 0.6 * mind or min(w, h) < 0.6 * max(w, h):
                continue
            r = math.sqrt(a / math.pi)
            cnts, _ = cv2.findContours((lab[y:y + h, x:x + w] == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            c = max(cnts, key=cv2.contourArea)
            per = cv2.arcLength(c, True)
            (_, _), R = cv2.minEnclosingCircle(c)
            redondo = (min(1, 4 * math.pi * a / max(1, per * per)) + min(1, a / (math.pi * R * R + 1e-6))) / 2
            saida.append(dict(cx=float(cen[i][0]), cy=float(cen[i][1]), r=float(r), sup=float(redondo), con=1.0, score=1.0))
    # núcleo grosso dentro do brilho (esfera branca ligada às órbitas): pico da distância até a borda
    for lim in (205, 175):
        m = (V > lim).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        # 29/11: borda de fundo (tela toda clara = distância 3,4e38, mesmo defeito do esferas_brancas)
        dt = (cv2.distanceTransform(m, cv2.DIST_L2, 5) if m.min() == 0 else
              cv2.distanceTransform(cv2.copyMakeBorder(m, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0), cv2.DIST_L2, 5)[1:-1, 1:-1])
        pico = (dt == cv2.dilate(dt, np.ones((25, 25), np.uint8))) & (dt >= 0.05 * mind)
        ys, xs = np.nonzero(pico)
        for y, x in sorted(zip(ys, xs), key=lambda p: -dt[p[0], p[1]])[:6]:
            if any(math.hypot(x - s["cx"], y - s["cy"]) < 0.5 * s["r"] for s in saida if s.get("dt")):
                continue
            saida.append(dict(cx=float(x), cy=float(y), r=float(dt[y, x]), sup=0.9, con=1.0, score=1.2, dt=True))
    return saida


def circulos(v, e, linhas, img=None):
    H, W = v.shape
    f = min(1.0, 1100.0 / max(H, W))
    vs = cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else v
    ms = min(vs.shape)
    gb = cv2.medianBlur(vs, 5)
    cs = cv2.HoughCircles(gb, cv2.HOUGH_GRADIENT, dp=1.2, minDist=max(8, int(ms * 0.022)),
                          param1=100, param2=24, minRadius=max(6, int(ms * 0.009)), maxRadius=int(ms * 0.3))
    if cs is None:
        return []
    vb = cv2.GaussianBlur(v, (5, 5), 0).astype(np.float32)
    gx = cv2.Sobel(vb, cv2.CV_32F, 1, 0, ksize=3) / 4.0
    gy = cv2.Sobel(vb, cv2.CV_32F, 0, 1, ksize=3) / 4.0
    cand = []
    for cx, cy, r in cs[0][:600]:
        cx, cy, r = cx / f, cy / f, r / f
        sup, setores = _suporte_radial(gx, gy, cx, cy, r)
        dentro = _anel(v, cx, cy, 0.2 * r, 0.85 * r)
        fora = _anel(v, cx, cy, 1.12 * r, 1.4 * r)
        if dentro.size < 10 or fora.size < 10:
            continue
        con = (float(np.mean(dentro)) + 1) / (float(np.mean(fora)) + 1)
        sup_e = _suporte_circulo(e, cx, cy, r)
        grande = r > 0.07 * min(H, W)
        if grande and (sup < 0.72 or sup_e < 0.6 or setores < 1.0):
            continue
        if setores >= 0.9 and sup_e >= 0.45 and (sup >= 0.6 or (sup >= 0.48 and con >= 1.3)):
            cand.append(dict(cx=float(cx), cy=float(cy), r=float(r), sup=sup, con=con, score=sup + 0.1 * min(con, 3)))
    # passada grossa: esferas grandes com muito brilho em volta (imagem pequena e borrada)
    f2 = 420.0 / max(H, W)
    vs2 = cv2.GaussianBlur(cv2.resize(v, None, fx=f2, fy=f2, interpolation=cv2.INTER_AREA), (0, 0), 2)
    ms2 = min(vs2.shape)
    cs2 = cv2.HoughCircles(vs2, cv2.HOUGH_GRADIENT, dp=1, minDist=int(ms2 * 0.15), param1=60, param2=16,
                           minRadius=int(ms2 * 0.06), maxRadius=int(ms2 * 0.24))
    if cs2 is not None:
        for cx, cy, r in cs2[0][:20]:
            cx, cy, r = cx / f2, cy / f2, r / f2
            sup, setores = _suporte_radial(gx, gy, cx, cy, r)
            cand.append(dict(cx=float(cx), cy=float(cy), r=float(r), sup=max(sup, 0.5) if setores >= 0.75 else sup, con=1.0,
                             score=0.8 + sup, grossa=True))
    if img is not None:
        cand += esferas_por_cor(img)
        cand += manchas_luminosas(img)
        cand += esferas_brancas(img)
        # borda exata por raios + mede se é esfera luminosa (neon/vidro) e não planeta/galáxia
        import vetorizador as _VZ
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        boas = []
        Vb = cv2.GaussianBlur(img.max(axis=2).astype(np.float32), (0, 0), 1.5)
        for c in cand:
            if c.get("branca"):
                c["acerto"] = 0.8                 # medida pelo disco branco (o refino pela borda erra com os raios)
                boas.append(c)
                continue
            ncx, ncy, nr, ac = _VZ.refinar_circulo(img, c["cx"], c["cy"], c["r"], Vb=Vb)
            if c.get("dt") and abs(nr - c["r"]) > 0.15 * c["r"]:
                ac = max(ac, 0.45)        # brilho em volta engana o raio; vale o núcleo medido
            elif ac >= 0.45:
                c.update(cx=ncx, cy=ncy, r=nr)
            c["acerto"] = ac
            borda = _anel(hsv[:, :, 2], c["cx"], c["cy"], 0.88 * c["r"], 1.04 * c["r"])
            dentro = _anel(hsv[:, :, 2], c["cx"], c["cy"], 0.0, 0.8 * c["r"])
            sat = _anel(hsv[:, :, 1], c["cx"], c["cy"], 0.0, 1.0 * c["r"])
            if borda.size < 8 or dentro.size < 8:
                continue
            c["v_borda"] = float(np.percentile(borda, 80))
            c["v_dentro"] = float(np.median(dentro))
            c["s_med"] = float(np.median(sat))
            halo = _anel(hsv[:, :, 2], c["cx"], c["cy"], 1.05 * c["r"], 1.3 * c["r"])
            longe = _anel(hsv[:, :, 2], c["cx"], c["cy"], 1.6 * c["r"], 1.9 * c["r"])
            c["glow"] = float(np.median(halo) - np.median(longe)) if halo.size and longe.size else 0.0
            luminosa = c["v_borda"] >= 200 or (c["v_dentro"] >= 150 and c["v_borda"] >= 170)
            colorida = c["s_med"] >= 150 or (c["v_dentro"] >= 200 and ac >= 0.5)
            if c["v_dentro"] < 120 and c["glow"] < 15:
                colorida = False          # planeta escuro sem brilho em volta
            # planeta: redondo de verdade (a borda fecha um círculo) mesmo sem brilho neon
            if (not luminosa or not colorida) and c.get("sup", 0) >= 0.5 and \
                    ((ac >= 0.6 and c["r"] >= 0.025 * W) or (ac >= 0.75 and c["r"] >= 0.014 * W)):
                c["planeta"] = True
                c["score"] = c.get("score", 1) + ac
                boas.append(c)
                continue
            if not (luminosa and colorida) or ac + c.get("sup", 0) < 1.1:
                # descartada (galáxia, nuvem...) — o aprendizado ainda pode recuperar se o usuário já ensinou
                if REJEITADOS is not None and c["r"] >= 0.014 * W:
                    REJEITADOS.append(dict(cx=c["cx"], cy=c["cy"], r=c["r"]))
                continue
            c["score"] = c.get("score", 1) + ac
            boas.append(c)
        cand = boas
    cand.sort(key=lambda c: -c["score"])
    aceitos = []
    for c in cand:
        ruim = False
        for a in aceitos:
            d = math.hypot(c["cx"] - a["cx"], c["cy"] - a["cy"])
            if d < 0.6 * max(a["r"], c["r"]) or d < (a["r"] + c["r"]) * 0.8:
                ruim = True
                break
        if ruim:
            continue
        b = [c["cx"] - c["r"], c["cy"] - c["r"], 2 * c["r"], 2 * c["r"]]
        # letra "O"/"D" de um título não é esfera (a altura da linha é a da própria letra)
        if any(len(_ALNUM.findall(ln["texto"])) >= 3 and inter(b, ln["caixa"]) > 0.55 * area(b)
               and ln["h"] >= 0.5 * 2 * c["r"] for ln in linhas):
            continue
        aceitos.append(c)
    return aceitos[:80]


# ---------------------------------------------------------------- molduras brilhantes (botões neon)
def _mascara_brilho(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = ((hsv[:, :, 2] > 165) & (hsv[:, :, 1] > 60)) | (hsv[:, :, 2] > 215)
    return m.astype(np.uint8) * 255


def molduras_brilhantes(img, linhas, H, W):
    """Laços fechados e finos de luz (borda neon) em volta de texto = botão/campo."""
    m = _mascara_brilho(img)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    cnts, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    saida = []
    if hier is None:
        return saida
    for i, c in enumerate(cnts):
        if hier[0][i][3] != -1:      # só contornos externos
            continue
        x, y, w, h = cv2.boundingRect(c)
        if w < 0.04 * W or h < 0.025 * H or h > 0.2 * H or w > 0.7 * W or w < 2 * h:
            continue
        b = [x, y, w, h]
        a = cv2.contourArea(c)
        if a > 0.6 * w * h:          # mancha cheia, não moldura
            continue
        lin = [ln for ln in linhas if contido(ln["caixa"], b, 0.7)]
        if not lin:
            continue
        hmed = float(np.median([ln["h"] for ln in lin]))
        if h > 5 * hmed or h < 1.3 * hmed:
            continue
        topo = min(ln["caixa"][1] for ln in lin) - y
        base = y + h - max(ln["caixa"][1] + ln["caixa"][3] for ln in lin)
        if topo < 0.15 * hmed or base < 0.15 * hmed:
            continue
        rect = cv2.minAreaRect(c)
        saida.append(dict(caixa=b, score=0.85, raio=float(min(h / 2, max(2, h * 0.3)))))
    return saida


def pilulas_saturadas(img, H, W):
    """Botões neon em forma de pílula/retângulo de borda curva achados pela cor, sem depender do texto."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m0 = ((hsv[:, :, 1] > 110) & (hsv[:, :, 2] > 140)).astype(np.uint8) * 255
    m = cv2.morphologyEx(m0, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    # 2ª passada: abre com um bloco grosso para soltar o botão cheio das linhas finas de luz em volta
    k = max(5, int(0.012 * H)) | 1
    m2 = cv2.morphologyEx(m0, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    cnts = list(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0])
    c2 = list(cv2.findContours(m2, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0])
    saida = []
    for c in cnts + c2:
        x, y, w, h = cv2.boundingRect(c)
        if not (0.03 * H <= h <= 0.14 * H) or w > 0.6 * W or not (2.2 <= w / max(1, h) <= 10):
            continue
        hull = cv2.convexHull(c)
        if cv2.contourArea(hull) < 0.75 * w * h:
            continue
        # borda de cima e de baixo contínuas (texto colorido não tem isso)
        t = max(2, int(0.15 * h))
        sub = m0[y:y + h, x + int(0.15 * w):x + int(0.85 * w)] > 0
        if sub.size == 0 or sub[:t].any(axis=0).mean() < 0.7 or sub[-t:].any(axis=0).mean() < 0.7:
            continue
        if any(iou([x, y, w, h], s["caixa"]) > 0.6 for s in saida):
            continue
        saida.append(dict(caixa=[x, y, w, h], score=0.8, raio=float(h * 0.45)))
    return saida


# ---------------------------------------------------------------- setas e trajetórias
def _simetria(comp):
    """Quanto a forma é espelhada no próprio eixo principal (seta é simétrica)."""
    ys, xs = np.nonzero(comp)
    if len(xs) < 20:
        return 0.0
    pts = np.stack([xs, ys], 1).astype(np.float32)
    m = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - m, full_matrices=False)
    ax = vt[0]
    q = pts - m
    u = q @ ax
    v = q @ np.array([-ax[1], ax[0]])
    s = 1.0
    ui = np.round(u * s).astype(int); vi = np.round(v * s).astype(int)
    a = set(zip(ui.tolist(), vi.tolist()))
    b = set(zip(ui.tolist(), (-vi).tolist()))
    return len(a & b) / max(1, len(a | b))


def formas_de_movimento(img, v, e, mascara_ocupada, H, W):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mind = min(H, W)
    brilho = ((hsv[:, :, 2] > 165) & (hsv[:, :, 1] > 60)) | (hsv[:, :, 2] > 215)
    brilho = brilho.astype(np.uint8) * 255
    brilho[mascara_ocupada > 0] = 0
    brilho = cv2.morphologyEx(brilho, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(brilho, 8)
    setas, curvas = [], []
    diag = math.hypot(H, W)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < 0.00025 * H * W:
            continue
        dg = math.hypot(w, h)
        if dg < 0.03 * diag or w > 0.9 * W or h > 0.9 * H:
            continue
        comp = (lab[y:y + h, x:x + w] == i).astype(np.uint8)
        cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cnts:
            continue
        c = max(cnts, key=cv2.contourArea)
        per = cv2.arcLength(c, True)
        esp = 2.0 * a / max(1.0, per)        # espessura média do traço
        comprimento = per / 2.0
        cor = cor_dominante(img[y:y + h, x:x + w], comp)
        if esp < max(3.0, 0.006 * mind) and comprimento > 0.12 * mind:
            pts = c[:, 0, :].astype(np.float32) + np.array([x, y], np.float32)
            tipo, dados = "trajetoria", None
            if len(pts) >= 20:
                (ex, ey), (ma, mi), ang = cv2.fitEllipse(pts)
                if ma > 8 and mi > 8:
                    t = np.deg2rad(ang)
                    dx, dy = pts[:, 0] - ex, pts[:, 1] - ey
                    u = dx * np.cos(t) + dy * np.sin(t)
                    vv = -dx * np.sin(t) + dy * np.cos(t)
                    erro = np.abs(np.hypot(u / (ma / 2), vv / (mi / 2)) - 1).mean()
                    angs = np.arctan2(vv / (mi / 2), u / (ma / 2))
                    cobertura = len(np.unique((angs * 8 / np.pi).astype(int))) / 16.0
                    if erro < 0.06 and cobertura >= 0.6:
                        tipo = "orbita"
                        dados = dict(cx=float(ex), cy=float(ey), rx=float(ma / 2), ry=float(mi / 2), ang=float(ang))
            if tipo == "trajetoria":
                # metade do contorno entre os dois pontos mais distantes = o traço
                sub = pts[:: max(1, len(pts) // 200)]
                dm = np.linalg.norm(sub[:, None] - sub[None], axis=2)
                i0, i1 = np.unravel_index(np.argmax(dm), dm.shape)
                k = max(1, len(pts) // 200)
                a0, a1 = sorted((i0 * k, i1 * k))
                trecho = pts[a0:a1 + 1]
                if len(trecho) < 3:
                    continue
                aprox = cv2.approxPolyDP(trecho.reshape(-1, 1, 2), max(1.5, 0.004 * mind), False)[:, 0, :]
                dados = dict(pontos=[[float(p[0]), float(p[1])] for p in aprox])
            curvas.append(dict(tipo=tipo, caixa=[float(x), float(y), float(w), float(h)], cor=cor, dados=dados))
            continue
        # seta: polígono de 6-10 vértices com solidez média e 2 concavidades fortes
        hull = cv2.convexHull(c)
        ha = cv2.contourArea(hull)
        if ha <= 0:
            continue
        sol = cv2.contourArea(c) / ha
        ap = cv2.approxPolyDP(c, 0.03 * per, True)
        if not (6 <= len(ap) <= 9 and 0.4 <= sol <= 0.88):
            continue
        if x <= 1 or y <= 1 or x + w >= W - 1 or y + h >= H - 1:
            continue
        if not (0.18 <= a / float(w * h) <= 0.65):
            continue
        if _simetria(cv2.dilate(comp, np.ones((3, 3), np.uint8))) < 0.45:
            continue
        # bolinha (esfera pequena com anel) não é seta: forma quase quadrada e redonda
        (_, _), rr_ = cv2.minEnclosingCircle(c)
        if 0.7 <= w / max(1.0, h) <= 1.43 and a / (math.pi * rr_ * rr_ + 1e-6) > 0.42:
            continue
        try:
            hi = cv2.convexHull(c, returnPoints=False)
            df = cv2.convexityDefects(c, hi)
        except cv2.error:
            df = None
        if df is None:
            continue
        fundas = int((df.reshape(-1, 4)[:, 3] / 256.0 > 0.08 * dg).sum())
        if fundas < 2 or fundas > 4:
            continue
        pts = c[:, 0, :].astype(np.float32)
        m = pts.mean(axis=0)
        _, _, vt = np.linalg.svd(pts - m, full_matrices=False)
        eixo = vt[0]
        proj = (pts - m) @ eixo
        perp = (pts - m) @ np.array([-eixo[1], eixo[0]])
        lo, hi_ = proj.min(), proj.max()
        largura_pos = np.ptp(perp[proj > lo + 0.6 * (hi_ - lo)]) if (proj > lo + 0.6 * (hi_ - lo)).sum() > 2 else 0
        largura_neg = np.ptp(perp[proj < lo + 0.4 * (hi_ - lo)]) if (proj < lo + 0.4 * (hi_ - lo)).sum() > 2 else 0
        direcao = eixo if largura_pos >= largura_neg else -eixo
        if sol < 0.5:      # chevron ">": ponta fica do lado estreito
            direcao = -direcao
        setas.append(dict(tipo="seta", caixa=[float(x), float(y), float(w), float(h)], cor=cor,
                          dados=dict(dx=float(direcao[0]), dy=float(direcao[1]), solidez=round(float(sol), 2))))
    return setas[:30], curvas[:30]


# ---------------------------------------------------------------- cores
def cor_dominante(recorte, mascara=None):
    if recorte.size == 0:
        return [200, 200, 200]
    hsv = cv2.cvtColor(recorte, cv2.COLOR_BGR2HSV)
    m = (hsv[:, :, 1] > 70) & (hsv[:, :, 2] > 110)
    if mascara is not None:
        m &= mascara > 0
    px = recorte[m]
    if len(px) < 15:
        vv = hsv[:, :, 2]
        if mascara is not None:
            sel = mascara > 0
            if sel.sum() < 5:
                sel = np.ones_like(vv, bool)
        else:
            sel = np.ones_like(vv, bool)
        lim = np.percentile(vv[sel], 85)
        px = recorte[sel & (vv >= lim)]
    if len(px) == 0:
        return [200, 200, 200]
    b, g, r = np.median(px, axis=0)
    return [int(r), int(g), int(b)]


def cor_media(recorte):
    if recorte.size == 0:
        return [20, 20, 30]
    b, g, r = np.median(recorte.reshape(-1, 3), axis=0)
    return [int(r), int(g), int(b)]


def cor_texto(recorte):
    if recorte.size == 0:
        return [255, 255, 255]
    hsv = cv2.cvtColor(recorte, cv2.COLOR_BGR2HSV)
    vv = hsv[:, :, 2].astype(np.float32)
    fundo = np.median(vv)
    if fundo < 128:
        sel = vv >= np.percentile(vv, 88)
    else:
        sel = vv <= np.percentile(vv, 12)
    px = recorte[sel]
    b, g, r = np.median(px, axis=0) if len(px) else (255, 255, 255)
    return [int(r), int(g), int(b)]


def paleta(img, k=6):
    sm = cv2.resize(img, (96, 72), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, lab, cen = cv2.kmeans(sm, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    cont = np.bincount(lab.ravel(), minlength=k)
    ordem = np.argsort(-cont)
    return [[int(cen[i][2]), int(cen[i][1]), int(cen[i][0])] for i in ordem]


def cores_vivas(img, n=6):
    hsv = cv2.cvtColor(cv2.resize(img, (240, 180), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV)
    m = (hsv[:, :, 1] > 120) & (hsv[:, :, 2] > 150)
    if m.sum() < 20:
        return []
    hs = hsv[:, :, 0][m]
    hist = np.bincount((hs // 10).astype(int), minlength=18)
    saida = []
    for b in np.argsort(-hist)[:n]:
        if hist[b] < 8:
            break
        sel = m & ((hsv[:, :, 0] // 10) == b)
        h, s, v = np.median(hsv[sel], axis=0)
        rgb = cv2.cvtColor(np.uint8([[[h, s, v]]]), cv2.COLOR_HSV2RGB)[0, 0]
        saida.append([int(c) for c in rgb])
    return saida


# ---------------------------------------------------------------- modelo de visão local (opcional)
def ollama_disponivel(url="http://127.0.0.1:11434"):
    try:
        with urllib.request.urlopen(url + "/api/tags", timeout=2) as r:
            nomes = [m.get("name", "") for m in json.loads(r.read().decode()).get("models", [])]
        return nomes
    except Exception:
        return None


def descrever_com_visao(img, modelo="qwen2.5vl:7b", url="http://127.0.0.1:11434", timeout=240):
    sm = img
    f = 768.0 / max(img.shape[:2])
    if f < 1:
        sm = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", sm, [cv2.IMWRITE_JPEG_QUALITY, 85])
    prompt = ("Analise esta imagem de interface/tela. Responda SOMENTE em JSON, em português, no formato: "
              '{"titulo": "...", "descricao": "uma frase", "estilo": "palavras sobre o estilo visual", '
              '"botoes": ["texto exato de cada botão"], "textos": ["títulos e frases visíveis"], '
              '"movimento": ["objetos que sugerem movimento: setas, órbitas, trajetórias"]}')
    corpo = json.dumps(dict(model=modelo, prompt=prompt, images=[base64.b64encode(buf.tobytes()).decode()],
                            stream=False, format="json", options=dict(temperature=0.1))).encode()
    req = urllib.request.Request(url + "/api/generate", data=corpo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        resp = json.loads(r.read().decode())
    try:
        return json.loads(resp.get("response", "{}"))
    except Exception:
        return {"descricao": resp.get("response", "")[:400]}


def corrigir_textos(elementos, visao):
    """Usa os textos do modelo de visão para corrigir leituras do OCR (só quando parecidos)."""
    refs = [t for t in (visao.get("botoes") or []) + (visao.get("textos") or []) if isinstance(t, str)]
    for el in elementos:
        t = el.get("texto")
        if not t or not refs:
            continue
        m = difflib.get_close_matches(t, refs, n=1, cutoff=0.6)
        if m and m[0] != t:
            el["texto_ocr"] = t
            el["texto"] = m[0]


def _medida_borda(img, b):
    """Brilho/saturação da borda, brilho que vaza para fora e saturação do miolo de uma caixa."""
    H, W = img.shape[:2]
    x, y, w, h = [int(round(v)) for v in b]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return dict(v=0, s=0, glow=0, s_in=0, v_in=0)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    t = max(2, int(0.14 * (y1 - y0)))
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = True
    m[y0 + t:y1 - t, x0 + t:x1 - t] = False
    p = max(3, int(0.35 * (y1 - y0)))
    fora = np.zeros((H, W), bool)
    fora[max(0, y0 - p):min(H, y1 + p), max(0, x0 - p):min(W, x1 + p)] = True
    fora[y0:y1, x0:x1] = False
    longe = np.zeros((H, W), bool)
    q = 2 * p
    longe[max(0, y0 - q):min(H, y1 + q), max(0, x0 - q):min(W, x1 + q)] = True
    longe[max(0, y0 - p):min(H, y1 + p), max(0, x0 - p):min(W, x1 + p)] = False
    miolo = hsv[y0 + t:y1 - t, x0 + t:x1 - t]
    V, S = hsv[:, :, 2], hsv[:, :, 1]
    return dict(v=float(np.percentile(V[m], 85)), s=float(np.median(S[m][V[m] >= np.percentile(V[m], 60)])),
                glow=float(np.median(V[fora]) - (np.median(V[longe]) if longe.any() else 0)),
                s_in=float(np.median(miolo[:, :, 1])) if miolo.size else 0, v_in=float(np.median(miolo[:, :, 2])) if miolo.size else 0)


def classificar_botoes(img, elementos, H, W):
    botoes = [e for e in elementos if e["tipo"] == "botao"]
    # 1) junta peças vizinhas na mesma fileira (ícone da ponta, outra metade da pílula)
    for b in botoes:
        bx, by, bw, bh = b["caixa"]
        for o in list(elementos):
            if o is b or o["tipo"] not in ("botao", "botao_icone", "esfera", "particula", "seta"):
                continue
            if o["tipo"] == "botao" and o.get("texto") and b.get("texto"):
                continue   # dois botões com texto são dois botões
            if o["caixa"][2] > 1.6 * bh:
                continue   # só peças pequenas (ícone, ponta) entram
            if o not in elementos:
                continue
            ox, oy, ow, oh = o["caixa"]
            ocy = oy + oh / 2
            if not (by <= ocy <= by + bh) or oh > 1.25 * bh:
                continue
            gap = max(ox - (bx + bw), bx - (ox + ow))
            if gap > 0.35 * bh:
                continue
            nb = uniao([b["caixa"], o["caixa"]])
            if nb[3] > 1.3 * bh:
                continue
            if o["tipo"] == "botao" and o.get("texto") and not b.get("texto"):
                b["texto"] = o["texto"]
            b["caixa"] = nb
            bx, by, bw, bh = nb
            elementos.remove(o)
            if o in botoes:
                botoes.remove(o)
    # 2) o que fica DENTRO de um botão é parte dele
    for b in [e for e in elementos if e["tipo"] == "botao"]:
        for o in list(elementos):
            if o is not b and o["tipo"] in ("botao_icone", "esfera", "particula", "seta") and contido(o["caixa"], b["caixa"], 0.7):
                elementos.remove(o)
    # 3) botão neon (borda forte, brilho que vaza ou miolo colorido) x área de informação (borda apagada)
    for b in [e for e in elementos if e["tipo"] == "botao_icone"]:
        md = _medida_borda(img, b["caixa"])
        if md["v_in"] > 0.8 * md["v"] or md["v"] < 120:   # galáxia/mancha clara, não é botão
            elementos.remove(b)
    Vimg = img.max(axis=2)
    for b in [e for e in elementos if e["tipo"] in ("botao", "campo")]:
        plano = UI_MOD.botao_plano(img, b) if b["tipo"] == "botao" else None
        if plano:
            b["evidencia_ui_plana"] = plano
            b["revisao"] = "forma preenchida e chamada central: candidato a botão sem neon"
            # Não apertar a caixa como se fosse uma moldura luminosa.
            continue
        md = _medida_borda(img, b["caixa"])
        b["medida_borda"] = {k: round(v, 1) for k, v in md.items()}
        # aperta a caixa até a linha neon (o brilho de fora não faz parte do botão)
        x, y, w, h = [int(round(q)) for q in b["caixa"]]
        x, y = max(0, x), max(0, y)
        w, h = min(w, W - x), min(h, H - y)
        if w > 10 and h > 10:
            Vf = Vimg.astype(np.float32)
            q = max(2, int(0.28 * h))
            cols = slice(x + int(0.2 * w), x + int(0.8 * w))
            rows = slice(y + int(0.3 * h), y + int(0.7 * h))
            topo = y + int(np.argmax(Vf[y:y + q, cols].mean(axis=1)))
            base = y + h - q + int(np.argmax(Vf[y + h - q:y + h, cols].mean(axis=1)))
            qx = max(2, int(0.5 * h))
            esq = x + int(np.argmax(Vf[rows, x:x + qx].mean(axis=0)))
            dire = x + w - qx + int(np.argmax(Vf[rows, x + w - qx:x + w].mean(axis=0)))
            if base - topo > 0.5 * h and dire - esq > 0.6 * w:
                b["caixa"] = [float(esq), float(topo), float(dire - esq + 1), float(base - topo + 1)]
        # raio do canto: o raio cujo arco (no ponto de 45°) cai em cima da linha neon nos 4 cantos
        x, y, w, h = [int(round(q)) for q in b["caixa"]]
        Vs = cv2.GaussianBlur(Vimg, (5, 5), 0).astype(np.float32)
        melhor, raio = -1, h * 0.2
        for rr in np.linspace(0.08, 0.5, 22) * min(w, h):
            dd = rr * (1 - 0.7071)
            soma = 0
            for (px_, py_) in ((x + dd, y + dd), (x + w - 1 - dd, y + dd), (x + dd, y + h - 1 - dd), (x + w - 1 - dd, y + h - 1 - dd)):
                px_, py_ = int(min(W - 1, max(0, px_))), int(min(H - 1, max(0, py_)))
                soma += Vs[py_, px_]
            if soma > melhor + 1:
                melhor, raio = soma, rr
        b["raio_borda"] = float(raio)
        neon = (md["v"] >= 205 and md["s"] >= 70) or md["glow"] >= 28 or (md["s_in"] >= 110 and md["v_in"] >= 120)
        seta = b.get("seta_no_fim") or re.search(r"(->|→|>|›|»)\s*$", b.get("texto") or "")
        if b["tipo"] == "botao" and not neon and not seta:
            b["tipo"] = "info"


# ---------------------------------------------------------------- análise principal
def analisar(img_original, usar_visao=False, modelo_visao="qwen2.5vl:7b", progresso=None):
    t0 = time.time()
    avisos = []
    def passo(msg):
        if progresso:
            progresso(msg)
    Ho, Wo = img_original.shape[:2]
    f = min(1.0, MAX_ANALISE / max(Ho, Wo))
    img = cv2.resize(img_original, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img_original.copy()
    H, W = img.shape[:2]
    v = img.max(axis=2)
    passo("lendo textos (Tesseract)")
    linhas = ocr(img)
    passo("procurando bordas, caixas e botões")
    e = cv2.Canny(cv2.GaussianBlur(v, (3, 3), 0), 40, 120)
    caixas = caixas_por_contorno(e, H, W)
    # caixa que é só uma letra grande de título não conta
    caixas = [c for c in caixas if not any(contido(c["caixa"], ln["caixa"], 0.8) and area(c["caixa"]) < area(ln["caixa"]) for ln in linhas)]
    for ln in linhas:
        ja = any(contido(ln["caixa"], c["caixa"], 0.85) and c["caixa"][3] <= 4.8 * ln["h"] for c in caixas)
        if ja:
            continue
        cb = caixa_em_volta_do_texto(e, ln)
        if cb and not any(iou(cb["caixa"], c["caixa"]) > 0.6 for c in caixas):
            caixas.append(cb)
    for mb in molduras_brilhantes(img, linhas, H, W) + pilulas_saturadas(img, H, W):
        sobre = [c for c in caixas if iou(mb["caixa"], c["caixa"]) > 0.55]
        if not sobre:
            caixas.append(mb)
        else:
            # a pílula inteira (maior) vale mais que um pedaço dela
            for c in sobre:
                if area(mb["caixa"]) > area(c["caixa"]) and mb["caixa"][3] <= 1.3 * c["caixa"][3]:
                    c.update(caixa=mb["caixa"], raio=mb["raio"])
    passo("procurando esferas e círculos")
    global REJEITADOS
    REJEITADOS = []
    circs = circulos(v, e, linhas, img)
    elementos = []
    usadas = set()
    # --- classifica caixas
    caixas.sort(key=lambda c: area(c["caixa"]))
    botoes = []
    for c in caixas:
        b = c["caixa"]
        lin = [ln for ln in linhas if contido(ln["caixa"], b, 0.8)]
        cir = [k for k in circs if b[0] <= k["cx"] <= b[0] + b[2] and b[1] <= k["cy"] <= b[1] + b[3] and k["r"] < 0.6 * min(b[2], b[3])]
        rel = area(b) / (W * H)
        if any(contido(b, bb["caixa"], 0.9) for bb in botoes):
            continue  # ícone dentro de botão
        tipo, texto = None, None
        # caixa que é só o contorno de uma esfera: a esfera já representa
        if not lin and len(cir) == 1 and cir[0]["r"] >= 0.33 * min(b[2], b[3]):
            continue
        forma_botao = b[2] >= 2.2 * b[3] and b[3] < 0.16 * H
        if cir and lin and forma_botao and len(cir) == 1 and cir[0]["r"] <= 0.55 * b[3] and \
                min(cir[0]["cx"] - b[0], b[0] + b[2] - cir[0]["cx"]) < 0.25 * b[2]:
            cir = []       # ícone redondo na ponta de um botão
        if rel > 0.22:
            tipo = "painel"
        elif lin and not cir:
            hmed = float(np.median([ln["h"] for ln in lin]))
            fileiras = sorted({int((ln["caixa"][1] + ln["caixa"][3] / 2) // max(1, hmed * 0.9)) for ln in lin})
            larg_txt = max(ln["caixa"][0] + ln["caixa"][2] for ln in lin) - min(ln["caixa"][0] for ln in lin)
            lin_reais = [ln for ln in lin if len(_ALNUM.findall(ln["texto"])) >= 2] or lin
            hmed = float(np.median([ln["h"] for ln in lin_reais]))
            fileiras = sorted({int((ln["caixa"][1] + ln["caixa"][3] / 2) // max(1, hmed * 0.9)) for ln in lin_reais})
            if b[3] <= 4.8 * hmed and b[3] < 0.16 * H and len(fileiras) <= 2 and len(lin_reais) <= 3 \
                    and b[2] < 0.5 * W and larg_txt >= 0.3 * b[2]:
                hmax = max(ln["h"] for ln in lin_reais)
                bons = [ln for ln in lin_reais if ln["h"] >= 0.6 * hmax and ln["conf"] >= 60] or lin_reais
                texto = " ".join(ln["texto"] for ln in sorted(bons, key=lambda l: (l["caixa"][1], l["caixa"][0])))
                n_alnum = len(_ALNUM.findall(texto))
                if re.search(r"(buscar|pesquis|procurar|search|digite|e-?mail|senha|seu nome)", texto, re.I) and b[2] > 4.5 * b[3]:
                    tipo = "campo"
                elif n_alnum <= 2:
                    tipo, texto = "botao_icone", None
                else:
                    tipo = "botao"
            else:
                tipo = "painel"
        elif cir and rel < 0.07 and len(cir) <= 2:
            tipo = "cartao"
            if lin:
                texto = " ".join(ln["texto"] for ln in lin)
        elif not lin and not cir and b[2] < 0.12 * W and b[3] < 0.15 * H:
            tipo = "botao_icone"
        elif not lin and not cir and 2.5 <= b[2] / max(1, b[3]) <= 9 and b[3] < 0.1 * H:
            tipo = "botao"
        else:
            tipo = "painel"
        el = dict(tipo=tipo, caixa=b, raio_borda=float(c.get("raio", min(b[2], b[3]) * 0.2)), score=round(c["score"], 2))
        if texto:
            el["texto"] = texto
        if tipo in ("botao", "campo") and lin:
            for ln in lin:
                usadas.add(id(ln))
            reais = [ln for ln in lin if len(_ALNUM.findall(ln["texto"])) >= 2] or lin
            ln0 = max(reais, key=lambda l: l["h"])
            el["texto_h"] = ln0["h"]
            el["texto_caixa"] = uniao([ln["caixa"] for ln in reais])
            el["texto_conf"] = round(float(np.mean([ln["conf"] for ln in reais])), 1)
            x, y, w, h = [int(round(q)) for q in ln0["caixa"]]
            el["cor_texto"] = cor_texto(img[y:y + h, x:x + w])
            botoes.append(el)
        x, y, w, h = [int(round(q)) for q in b]
        t = max(2, int(min(w, h) * 0.08))
        anel = np.zeros((h, w), np.uint8)
        anel[:t, :] = anel[-t:, :] = 1
        anel[:, :t] = anel[:, -t:] = 1
        el["cor"] = cor_dominante(img[y:y + h, x:x + w], anel)
        el["cor_fundo"] = cor_media(img[y + t:y + h - t, x + t:x + w - t])
        elementos.append(el)
    # --- esferas
    for k in circs:
        b = [k["cx"] - k["r"], k["cy"] - k["r"], 2 * k["r"], 2 * k["r"]]
        if any(el["tipo"] in ("botao", "campo") and contido(b, el["caixa"], 0.7) for el in elementos):
            continue   # ícone dentro do botão: vai junto com o botão
        letra = None
        for ln in linhas:
            if contido(ln["caixa"], b, 0.85) and len(_ALNUM.findall(ln["texto"])) <= 3:
                usadas.add(id(ln))
                t = ln["texto"].strip()
                if ln["conf"] >= 80 and re.fullmatch(r"[A-ZÀ-Ý0-9][a-zà-ÿ0-9]?\??|\?", t):
                    letra = t
                break
        x, y, w, h = [int(round(q)) for q in b]
        x, y = max(0, x), max(0, y)
        rec = img[y:y + h, x:x + w]
        mk = np.zeros(rec.shape[:2], np.uint8)
        if mk.size:
            cv2.circle(mk, (int(k["cx"] - x), int(k["cy"] - y)), int(k["r"] * 0.9), 1, -1)
        pequena = k["r"] < 0.014 * W     # bolinha decorativa (contas das órbitas, estrelas)
        el = dict(tipo="particula" if pequena else "esfera", caixa=b, cx=k["cx"], cy=k["cy"], r=k["r"], score=round(k["score"], 2),
                  cor=cor_dominante(rec, mk) if rec.size else [200, 200, 255],
                  principal=bool(k["r"] > 0.1 * min(H, W)))
        el["medida"] = {q: round(k.get(q, 0), 2) for q in ("acerto", "v_borda", "v_dentro", "s_med", "sup", "glow")}
        if k.get("planeta"):
            el["planeta"] = True
        if pequena:
            letra = None
        if letra:
            el["texto"] = letra
        elementos.append(el)
    # --- textos soltos
    for ln in linhas:
        if id(ln) in usadas:
            continue
        n_al = len(_ALNUM.findall(ln["texto"]))
        if (n_al <= 2 and ln["conf"] < 90) or (n_al == 3 and ln["conf"] < 80):
            continue   # letra solta / ruído do fundo
        x, y, w, h = [int(round(q)) for q in ln["caixa"]]
        elementos.append(dict(tipo="texto", caixa=ln["caixa"], texto=ln["texto"], conf=ln["conf"], texto_h=ln["h"],
                              cor=cor_texto(img[y:y + h, x:x + w])))
    # --- setas e trajetórias (fora do que já foi achado)
    passo("procurando setas, órbitas e trajetórias")
    ocup = np.zeros((H, W), np.uint8)
    for el in elementos:
        x, y, w, h = [int(round(q)) for q in el["caixa"]]
        if el["tipo"] == "esfera":
            cv2.circle(ocup, (int(el["cx"]), int(el["cy"])), int(el["r"] * 1.3), 255, -1)
        elif el["tipo"] in ("painel", "cartao"):
            t = max(4, int(min(w, h) * 0.06))
            cv2.rectangle(ocup, (x - 2, y - 2), (x + w + 2, y + h + 2), 255, t)
        else:
            pad = int(0.25 * h)
            cv2.rectangle(ocup, (x - pad, y - pad), (x + w + pad, y + h + pad), 255, -1)
    setas, curvas = formas_de_movimento(img, v, e, ocup, H, W)
    # "seta" quase redonda perto de uma esfera grande é, na verdade, uma mini esfera (vira satélite em órbita)
    grandes_ = [g for g in elementos if g["tipo"] == "esfera" and g.get("r", 0) >= 0.05 * W]
    ficam = []
    for s in setas:
        x, y, w, h = s["caixa"]
        scx, scy = x + w / 2, y + h / 2
        perto_g = any(math.hypot(scx - g["cx"], scy - g["cy"]) < 2.4 * g["r"] for g in grandes_)
        if perto_g and 0.7 <= w / max(1.0, h) <= 1.43:
            elementos.append(dict(tipo="particula", caixa=[x, y, w, h], cx=scx, cy=scy, r=max(w, h) / 2 * 0.8,
                                  cor=s.get("cor") or [200, 200, 255], score=0.5, de_seta=True))
        else:
            ficam.append(s)
    setas = ficam    # curva fechada em volta de texto com cara de pílula = botão neon
    textos_soltos = [el for el in elementos if el["tipo"] == "texto"]
    restantes = []
    for cv in curvas:
        b = cv["caixa"]
        dentro = [t for t in textos_soltos if contido(t["caixa"], b, 0.7)]
        if dentro and b[2] >= 2.0 * b[3] and b[3] < 0.16 * H:
            for t in dentro:
                elementos.remove(t)
                textos_soltos.remove(t)
            principal = max(dentro, key=lambda t: t["texto_h"])
            elementos.append(dict(tipo="botao", caixa=b, raio_borda=b[3] / 2, score=0.7, texto=principal["texto"],
                                  texto_h=principal["texto_h"], texto_caixa=list(principal["caixa"]), texto_conf=principal.get("conf", 0), cor_texto=principal["cor"], cor=cv["cor"],
                                  cor_fundo=cor_media(img[int(b[1] + b[3] * 0.3):int(b[1] + b[3] * 0.7), int(b[0] + b[2] * 0.1):int(b[0] + b[2] * 0.9)])))
        else:
            restantes.append(cv)
    elementos += setas + restantes
    # botão de verdade x área de informação; peças do mesmo botão viram um botão só
    classificar_botoes(img, elementos, H, W)
    # pílula com texto que saiu como "ícone", "cartão", "painel" ou "trajetória" (achado pela bateria de páginas
    # sintéticas: 40% dos botões passavam assim) vira BOTÃO quando a leitura caprichada acha um texto confiável
    passo("conferindo botões que passaram como outra coisa")
    if os.environ.get("SEM_PROMOVER") != "1":
        promover_botoes(img, elementos, H, W)
    # releitura caprichada do texto de cada botão (recorte ampliado, uma linha só)
    passo("relendo o texto dos botões")
    for el in [e for e in elementos if e["tipo"] in ("botao", "campo")][:30]:
        tb = el.get("texto_caixa") or el["caixa"]
        bx = el["caixa"]
        x0 = int(bx[0] + 0.03 * bx[2]); x1 = int(bx[0] + 0.97 * bx[2])
        y0 = int(max(0, tb[1] - 0.25 * tb[3])); y1 = int(min(H, tb[1] + 1.25 * tb[3]))
        rec = img[y0:y1, x0:x1]
        if rec.size == 0:
            continue
        # várias leituras: cinza e o MENOR canal (texto branco sobre botão colorido fica com contraste máximo,
        # ex.: "Ir para a bancada" em botão rosa só saía "bancada"); fica a leitura com mais letras confiáveis
        melhor_ps, melhor_sc = [], -1.0
        for var in (cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY), rec.min(axis=2)):
            g = var.copy()
            if np.median(g) < 128:
                g = 255 - g
            g = cv2.resize(g, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            g = cv2.copyMakeBorder(g, 20, 20, 20, 20, cv2.BORDER_REPLICATE)
            ps_ = [p for p in _tesseract(g, 7) if p["conf"] >= 55]
            sc_ = sum(len(_ALNUM.findall(p["t"])) * p["conf"] / 100.0 for p in ps_)
            if sc_ > melhor_sc:
                melhor_ps, melhor_sc = ps_, sc_
        ps = melhor_ps
        # tira ícone lido como letra no começo / símbolo no fim
        while ps and len(_ALNUM.findall(ps[0]["t"])) <= 2 and len(ps) > 1 and ps[0]["t"] not in ("A", "O", "E", "a", "o", "e", "de", "do", "da"):
            ps = ps[1:]
        palavras = [p for p in ps if _ALNUM.search(p["t"])]
        txt = " ".join(p["t"] for p in ps)
        if palavras and len(_ALNUM.findall(txt)) >= 3 and np.mean([p["conf"] for p in palavras]) >= 72:
            velho = el.get("texto") or ""
            if re.search(r"(->|→|>|›|»)\s*$", velho):
                el["seta_no_fim"] = True
            def _norm(s):
                s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
                return re.sub(r"[^a-z0-9]+", "", s)
            if _norm(txt) and _norm(txt) in _norm(velho):
                txt = re.sub(r"\s*(->|→|>|›|»)\s*$", "", velho).strip() if _norm(txt) == _norm(re.sub(r"\s*(->|→|>|›|»)\s*$", "", velho)) else txt
            if velho != txt:
                el["texto_ocr"] = el.get("texto")
                el["texto"] = txt
            el["texto_conf"] = round(float(np.mean([p["conf"] for p in palavras])), 1)
            cx0 = x0 + (min(p["x"] for p in palavras) - 20) / 3.0
            cx1 = x0 + (max(p["x"] + p["w"] for p in palavras) - 20) / 3.0
            el["texto_caixa"] = [cx0, tb[1], cx1 - cx0, tb[3]]
    # seta desenhada à direita do texto (sem depender do OCR): traço claro entre o texto e a ponta do botão
    for el in elementos:
        if el["tipo"] == "botao" and el.get("texto_caixa"):
            bx, by, bw, bh = el["caixa"]
            tx, ty, tw, th = el["texto_caixa"]
            x0, x1 = int(tx + tw + 0.3 * th), int(bx + bw - 0.25 * bh)
            y0, y1 = int(ty), int(ty + th)
            if x1 - x0 > 0.5 * th:
                rec = v[max(0, y0):y1, max(0, x0):x1].astype(np.float32)
                if rec.size and (rec > max(180, np.median(rec) + 50)).mean() > 0.02:
                    el["seta_no_fim"] = True
    # seta ">" ou "→" no fim do texto do botão vira seta animada do próprio botão
    for el in elementos:
        if el["tipo"] == "botao" and el.get("texto"):
            t = el["texto"].strip()
            m = re.search(r"\s*(->|→|>|›|»)\s*$", t)
            if m:
                t = t[:m.start()].strip()
                el["seta_no_fim"] = True
            # "→" lida como lixo no fim ("-.", "—AÀ", "-)I")
            partes = t.split()
            while len(partes) >= 2 and len(partes[-1]) <= 3 and re.search(r"[^0-9A-Za-zÀ-ÿ]", partes[-1]):
                if re.search(r"[-—>)]", partes[-1]):
                    el["seta_no_fim"] = True
                partes.pop()
            el["texto"] = " ".join(partes)
        if el["tipo"] in ("botao", "campo") and el.get("texto"):
            partes = el["texto"].split()
            # ícone lido como "Q", "88", "+" no começo
            if len(partes) >= 2 and len(partes[0]) <= 2 and len(" ".join(partes[1:])) >= 4:
                el["texto"] = " ".join(partes[1:])
                el["icone_no_inicio"] = True
    # --- normaliza para 0..1
    for i, el in enumerate(elementos):
        el["id"] = "e%d" % (i + 1)
        x, y, w, h = el["caixa"]
        el["caixa"] = [round(x / W, 5), round(y / H, 5), round(w / W, 5), round(h / H, 5)]
        for k in ("cx", "r", "raio_borda", "texto_h"):
            if k in el:
                el[k] = round(el[k] / (W if k != "cy" else H), 5)
        if "cy" in el:
            el["cy"] = round(el["cy"] / H, 5)
        if el.get("texto_caixa"):
            tx, ty, tw, th = el["texto_caixa"]
            el["texto_caixa"] = [round(tx / W, 5), round(ty / H, 5), round(tw / W, 5), round(th / H, 5)]
        d = el.get("dados")
        if d:
            if "pontos" in d:
                d["pontos"] = [[round(p[0] / W, 5), round(p[1] / H, 5)] for p in d["pontos"]]
            if "cx" in d:
                d.update(cx=round(d["cx"] / W, 5), cy=round(d["cy"] / H, 5), rx=round(d["rx"] / W, 5), ry=round(d["ry"] / H, 5))
    # o que o usuário já ensinou (correções guardadas) vale nesta análise também
    try:
        import aprendizado
        rej = []
        for c in REJEITADOS or []:
            if any(math.hypot(c["cx"] - d["cx"], c["cy"] - d["cy"]) < 0.5 * c["r"] for d in rej):
                continue
            rej.append(c)
        rej_n = [dict(cx=c["cx"] / W, cy=c["cy"] / H, r=c["r"] / W,
                      caixa=[(c["cx"] - c["r"]) / W, (c["cy"] - c["r"]) / H, 2 * c["r"] / W, 2 * c["r"] / H]) for c in rej]
        antes = len(elementos)
        n_apr = aprendizado.aplicar(img, elementos, rej_n)
        for j, el in enumerate(elementos[antes:]):
            el["id"] = "a%d" % (j + 1)
            el.setdefault("cor", [200, 200, 255])
        if n_apr:
            avisos.append("Aprendizado: %d ajuste(s) feitos com base nas suas correções anteriores." % n_apr)
    except Exception as ex:
        avisos.append("Aprendizado não aplicado: %s" % ex)
    # (17/11, aval do doug) revisão: esfera absurda (o "botão gigante"), chamadas/campos/menu que eram texto
    try:
        import revisar_analise as RV
        RV.revisar(elementos, W, H, avisos)
        RV.interface(elementos, img, avisos)       # (17/11) botões, ícones, fotos e cartões aprendidos do código dos sites
        try:                                           # (17/11) mesmas palavras de outra página = versão dela (cores/tamanho diferentes)
            import versoes_pagina as VP
            an_v = VP.aplicar(elementos, avisos)
            if an_v and an_v.get("versao_de") and not an_v.get("mesma_tela"):
                avisos.append("Dica: abra a página %s e use “🎨 versão” para fazer esta versão a partir dela, na resolução boa e com os mesmos desenhos." % an_v["versao_de"])
        except Exception as ex_v:
            avisos.append("Versão da mesma página não conferida: %s" % ex_v)
        try:                                           # (17/11) mesmos objetos de uma tela já configurada → mesmos efeitos
            import herdar_efeitos as HE
            HE.herdar(img_original if img_original is not None else img, elementos, avisos)
        except Exception as ex_h:
            avisos.append("Herdar efeitos não aplicado: %s" % ex_h)
    except Exception as ex:
        avisos.append("Revisão da análise não aplicada: %s" % ex)
    borda = np.concatenate([v[:8].ravel(), v[-8:].ravel(), v[:, :8].ravel(), v[:, -8:].ravel()])
    res = dict(versao=1, largura=Wo, altura=Ho, largura_analise=W, altura_analise=H,
               fundo_escuro=bool(np.median(borda) < 110 or np.median(v) < 100),
               cor_borda=cor_media(np.concatenate([img[:6].reshape(-1, 3), img[-6:].reshape(-1, 3)])[:, None, :]),
               paleta=paleta(img), cores_vivas=cores_vivas(img), elementos=elementos, avisos=avisos)
    if usar_visao:
        passo("perguntando ao modelo de visão local")
        nomes = ollama_disponivel()
        if nomes is None:
            avisos.append("Modelo de visão pedido, mas o Ollama não está aberto (http://127.0.0.1:11434). Segui só com OpenCV+Tesseract.")
        else:
            mod = modelo_visao if any(n.startswith(modelo_visao.split(":")[0]) for n in nomes) else None
            if not mod:
                mod = next((n for n in nomes if "vl" in n or "llava" in n or "gemma3" in n), None)
            if not mod:
                avisos.append("Nenhum modelo de visão instalado no Ollama.")
            else:
                try:
                    vis = descrever_com_visao(img, mod)
                    res["visao"] = dict(modelo=mod, **(vis if isinstance(vis, dict) else {}))
                    corrigir_textos(elementos, vis if isinstance(vis, dict) else {})
                except Exception as ex:
                    avisos.append("Modelo de visão falhou: %s" % ex)
    # (30/11, doug) CATÁLOGO DE ELEMENTOS: varredura completa da página (plano de fundo, faixas, imagens e imagem de fundo,
    # ícones, logo, blocos de texto, listas, separadores + detector aprendido com as marcas do doug). Fica numa lista À PARTE
    # (res["catalogo"]): não muda os elementos nem o site até cada classe ser medida e ligada em catalogo.INFLUI.
    try:
        import catalogo as CATL
        res["catalogo"] = CATL.catalogar(img, elementos)
    except Exception as ex:
        avisos.append("Catálogo de elementos não feito: %s" % ex)
    cont = {}
    for el in elementos:
        cont[el["tipo"]] = cont.get(el["tipo"], 0) + 1
    res["contagem"] = cont
    res["segundos"] = round(time.time() - t0, 1)
    return res


# ---------------------------------------------------------------- esfera MARCADA pelo usuário
def _inter_circulos(d, r1, r2):
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return math.pi * min(r1, r2) ** 2
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    b = d - a
    return (r1 * r1 * math.acos(max(-1, min(1, a / r1))) - a * math.sqrt(max(0.0, r1 * r1 - a * a)) +
            r2 * r2 * math.acos(max(-1, min(1, b / r2))) - b * math.sqrt(max(0.0, r2 * r2 - b * b)))


def conferir_esfera_marcada(img_total, cx, cy, r, conhecidas=(), textos=()):
    """(10/11, Douglas) A marcação de esfera quer dizer "DENTRO desta área existe uma esfera: ache-a". Não é "crie".
    Procura na vizinhança (a marcação pode estar torta, pegando só metade, maior ou menor que a esfera) o disco de
    verdade e devolve o círculo da esfera INTEIRA. Se não houver esfera ali, devolve achou=False (quem marcou decide,
    com "se não achar, crie", se uma esfera deve ser criada).
    cx, cy, r normalizados (cx, r pela largura; cy pela altura). conhecidas: [(cx, cy, r)] já achadas pelo detector."""
    H, W = img_total.shape[:2]
    X, Y, R = cx * W, cy * H, max(2.0, r * W)
    # trabalha num recorte em volta da marcação (rápido) com folga para medir o anel de fora da maior esfera possível
    fol = int(3.2 * R + 2.6 * R * 1.8 + 12)
    ox, oy = max(0, int(X - fol)), max(0, int(Y - fol))
    img = img_total[oy:min(H, int(Y + fol)), ox:min(W, int(X + fol))]
    X, Y = X - ox, Y - oy
    Hc, Wc = img.shape[:2]
    jan = int(3.2 * R + 8)
    x0, y0, x1, y1 = max(0, int(X - jan)), max(0, int(Y - jan)), min(Wc, int(X + jan)), min(Hc, int(Y + jan))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return dict(achou=False, motivo="área fora da imagem")
    rec = img[y0:y1, x0:x1]
    V = rec.max(axis=2)
    cands = []
    for k in conhecidas or ():
        cands.append((k[0] * W - ox, k[1] * H - oy, k[2] * W, 0.15, "detector"))
    # 1) bordas redondas (Hough) em várias sensibilidades
    sig = max(1.0, R / 25.0)
    g = cv2.GaussianBlur(cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY), (0, 0), sig)
    for p2 in (30, 22, 15):
        try:
            cs = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, dp=1, minDist=max(4, int(0.4 * R)), param1=80, param2=p2,
                                  minRadius=max(3, int(0.35 * R)), maxRadius=int(2.4 * R) + 2)
        except Exception:
            cs = None
        if cs is not None:
            for a, b, rr in cs[0][:25]:
                cands.append((a + x0, b + y0, float(rr), 0.0, "borda"))
    # 2) discos claros/coloridos (a esfera brilha mais que o fundo em volta)
    fundo = float(np.percentile(V, 35))
    for lim in (fundo + 35, fundo + 60, fundo + 90, 200):
        m = cv2.morphologyEx((V > lim).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        if m.sum() == 0:
            continue
        dt = cv2.distanceTransform(m, cv2.DIST_L2, 5)
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
        for i in range(1, n):
            comp = lab == i
            ri = float(dt[comp].max())
            if ri < 0.3 * R or ri > 2.6 * R:
                continue
            yy, xx = np.unravel_index(int(np.argmax(np.where(comp, dt, 0))), dt.shape)
            cands.append((xx + x0, yy + y0, ri, 0.0, "disco"))
    import vetorizador as _VZ
    Vb = cv2.GaussianBlur(img.max(axis=2).astype(np.float32), (0, 0), max(1.0, R / 40.0))
    Vm = img.max(axis=2)
    bordas = cv2.Canny(cv2.GaussianBlur(Vm, (3, 3), 0), 40, 120)
    melhor = None
    vistos = []
    for (ccx, ccy, cr, bonus, fonte) in cands:
        if cr < 2:
            continue
        if any(math.hypot(ccx - a, ccy - b) < 0.15 * cr and abs(cr - c) < 0.15 * cr for a, b, c in vistos):
            continue
        vistos.append((ccx, ccy, cr))
        ncx, ncy, nr, ac = _VZ.refinar_circulo(img, ccx, ccy, cr, Vb=Vb)
        if ac < 0.45:
            ncx, ncy, nr = ccx, ccy, cr
        # a marcação tem que pegar um bom pedaço da esfera (ou a esfera um bom pedaço da marcação)
        d = math.hypot(ncx - X, ncy - Y)
        ov = _inter_circulos(d, nr, R) / (math.pi * min(nr, R) ** 2 + 1e-6)
        if ov < 0.3 or nr > 3.0 * R or nr < 0.28 * R:
            continue
        dentro = _anel(Vm, ncx, ncy, 0.0, 0.75 * nr)
        fora = _anel(Vm, ncx, ncy, 1.25 * nr, 1.7 * nr)
        if dentro.size < 5 or fora.size < 5:
            continue
        con = (float(np.median(dentro)) + 1) / (float(np.median(fora)) + 1)
        sup = _suporte_circulo(bordas, ncx, ncy, nr)
        # letra redonda ("o", "O") de um texto não é esfera
        bxn = [(ncx + ox - nr) / W, (ncy + oy - nr) / H, 2 * nr / W, 2 * nr / H]
        if any(len(t) > 4 and t[4] >= 3 and inter(bxn, t[:4]) > 0.55 * area(bxn) and 0.5 * 2 * nr <= t[3] * H <= 3.5 * 2 * nr for t in textos or ()):
            continue
        nota = ac + 0.5 * ov + 0.35 * min(1.0, max(0.0, con - 1.0)) + 0.3 * sup + bonus
        if melhor is None or nota > melhor["nota"]:
            melhor = dict(nota=nota, cx=ncx, cy=ncy, r=nr, acerto=ac, ov=ov, con=con, sup=sup, fonte=fonte)
    if melhor is None:
        return dict(achou=False, motivo="nenhum disco redondo nessa área")
    ok = (melhor["acerto"] >= 0.5 and melhor["con"] >= 1.25) or (melhor["acerto"] >= 0.4 and melhor["con"] >= 1.35) or \
        (melhor["fonte"] == "detector" and melhor["ov"] >= 0.4)
    res = dict(achou=bool(ok), cx=float(melhor["cx"] + ox) / W, cy=float(melhor["cy"] + oy) / H, r=float(melhor["r"]) / W,
               acerto=round(melhor["acerto"], 2), contraste=round(melhor["con"], 2), sobreposicao=round(melhor["ov"], 2),
               fonte=melhor["fonte"])
    if not ok:
        res["motivo"] = "o que tem ali não parece uma esfera (borda %.0f%%, contraste %.2f)" % (melhor["acerto"] * 100, melhor["con"])
    return res
