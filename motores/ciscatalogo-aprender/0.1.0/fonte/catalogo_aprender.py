# -*- coding: utf-8 -*-
"""(30/11, doug) DETECTOR APRENDIDO DO CATÁLOGO — "qualquer marcação minha num item que ele não detectou vira aprendizado".

Três partes, todas só com OpenCV + numpy + sklearn (floresta de árvores; nenhum modelo de IA de fora):
  foto    — cada quadradinho da imagem (12 px) diz se é FOTO/ILUSTRAÇÃO ou interface lisa, pela aparência (textura,
            cor, brilho) em 3 tamanhos de vizinhança. Aprende com as imagens do gabarito e as fotos que o doug marcou.
  icone   — cada mancha pequena diz se é ÍCONE (ou enfeite/letra solta), pela forma e pela vizinhança.
  clique  — propostas de caixa (retângulos, texto com folga, fileiras e colunas de texto, manchas) viram botão, campo,
            cartão, lista ou nada. Aprende com as caixas do doug (classe pela nota), os pontos de clique da bancada e o
            que o CIS já achava.
Treinar: catalogo_aprender.py treinar   (lê aprendizado\\aval_doug.jsonl + aprendizado\\catalogo_gabarito.json)
Grava aprendizado\\catalogo_modelo.pkl, que o catalogo.py usa sozinho.
Autoria: infraestrutura escrita pelo Claude (30/11), não aprendizado autônomo do Nerael.
"""
import json
import os
import pickle
import re
import sys
import time
import unicodedata

import cv2
import numpy as np

from caminhos_cis import SAIDAS

AQUI = os.path.dirname(os.path.abspath(__file__))
B = 12
CL_CLIQUE = ["nada", "botao", "campo", "cartao", "lista"]


# ================================================================== utilidades
def _area(b):
    return max(0.0, b[2]) * max(0.0, b[3])


def iou(a, b):
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / max(1e-9, _area(a) + _area(b) - i)


def _dentro(a, b):
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return ix * iy / max(1e-9, _area(a))


def _centro_em(a, b):
    cx, cy = a[0] + a[2] / 2, a[1] + a[3] / 2
    return b[0] <= cx <= b[0] + b[2] and b[1] <= cy <= b[1] + b[3]


def casa_forte(g, e):
    if iou(g, e) >= 0.45:
        return True
    r = _area(e) / max(1e-9, _area(g))
    return _centro_em(g, e) and _centro_em(e, g) and 0.5 <= r <= 2.0


def _px(c, W, H):
    return [int(round(c[0] * W)), int(round(c[1] * H)), max(1, int(round(c[2] * W))), max(1, int(round(c[3] * H)))]


def _nn(b, W, H):
    return [b[0] / float(W), b[1] / float(H), b[2] / float(W), b[3] / float(H)]


class Mapas:
    """mapas da imagem pequena usados por todas as partes (calculados uma vez)"""

    def __init__(self, im, elementos):
        import catalogo as K
        self.im = im
        H, W = im.shape[:2]
        self.H, self.W = H, W
        self.lab = K._lab(im)
        L = self.lab[..., 0]
        gx = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)
        self.mag = cv2.magnitude(gx, gy)
        self.sat = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)[..., 1].astype(np.float32)
        self.els = [e for e in (elementos or []) if e.get("caixa") and e.get("origem") != "aval_doug"
                    and (not e.get("ignorar") or "trocado pela marcação do doug" in str(e.get("revisao") or ""))]
        self.txt = [e for e in self.els if e.get("tipo") in ("texto", "botao", "campo") and str(e.get("texto") or "").strip()]
        tm = np.zeros((H, W), np.float32)
        for e in self.txt:
            x, y, w, h = _px(e["caixa"], W, H)
            tm[max(0, y):y + h, max(0, x):x + w] = 1
        self.tmask = tm
        self.canny = cv2.Canny(cv2.GaussianBlur(im.max(axis=2), (3, 3), 0), 40, 120)


# ================================================================== FOTO (quadradinhos)
def feats_blocos(M):
    H, W = M.H, M.W
    mag = M.mag
    mapas = [(mag < 2).astype(np.float32), (mag < 5).astype(np.float32), ((mag > 10) & (mag < 160)).astype(np.float32),
             (mag >= 160).astype(np.float32), M.lab[..., 0] / 255.0, M.sat / 255.0]
    cores = [M.lab[..., k] for k in range(3)]
    ys = np.arange(B // 2, H, B); xs = np.arange(B // 2, W, B)
    YY, XX = np.meshgrid(ys, xs, indexing="ij")
    cols = []
    for s in (B, 3 * B, 7 * B):
        for m in mapas:
            cols.append(cv2.blur(m, (s, s))[YY, XX])
        for c in cores:
            m1 = cv2.blur(c, (s, s)); m2 = cv2.blur(c * c, (s, s))
            cols.append(np.sqrt(np.maximum(0, m2 - m1 * m1))[YY, XX] / 50.0)
    for s in (B, 3 * B):
        cols.append(cv2.blur(M.tmask, (s, s))[YY, XX])
    cols += [YY / float(H), XX / float(W), np.full(YY.shape, H / float(W))]
    F = np.stack([c.ravel() for c in cols], 1).astype(np.float32)
    return F, YY.shape


def mapa_foto(mf, M):
    F, sh = feats_blocos(M)
    p = mf.predict_proba(F)[:, 1].reshape(sh).astype(np.float32)
    return cv2.resize(p, (M.W, M.H), interpolation=cv2.INTER_LINEAR)


def rotulos_blocos(M, gt_img, gt_n, so_positivos):
    H, W = M.H, M.W
    gi = np.zeros((H, W), np.float32); nz = np.zeros((H, W), np.float32)
    for c in gt_img:
        x, y, w, h = _px(c, W, H); gi[max(0, y):y + h, max(0, x):x + w] = 1
    for c in gt_n:
        x, y, w, h = _px(c, W, H); nz[max(0, y):y + h, max(0, x):x + w] = 1
    ys = np.arange(B // 2, H, B); xs = np.arange(B // 2, W, B)
    YY, XX = np.meshgrid(ys, xs, indexing="ij")
    fi = cv2.blur(gi, (B, B))[YY, XX].ravel(); fn = cv2.blur(nz, (B, B))[YY, XX].ravel()
    y = np.full(fi.shape, -1, np.int8)
    y[fi >= 0.8] = 1
    if not so_positivos:
        y[(fi <= 0.05) & (fn <= 0.2)] = 0
    return y


# ================================================================== ÍCONES (manchas)
def cand_icones(M):
    import catalogo as K
    H, W = M.H, M.W
    ms, fg = K.manchas(M.im, M.lab)
    s = min(H, W)
    out = []
    for x, y, w, h, a in ms:
        L = max(w, h)
        if L < max(5, 0.02 * s) or L > 0.16 * s or min(w, h) < 0.25 * L:
            continue
        if x <= 1 or y <= 1 or x + w >= W - 1 or y + h >= H - 1:
            continue
        out.append([x, y, w, h, a])
    return out


def feats_icones(M, cands, pf=None):
    H, W = M.H, M.W
    s = float(min(H, W))
    txt = [_px(e["caixa"], W, H) for e in M.txt]
    clic = [_px(e["caixa"], W, H) for e in M.els if e.get("tipo") in ("botao", "botao_icone", "cartao", "campo")]
    F = []
    for i, (x, y, w, h, a) in enumerate(cands):
        b = [x, y, w, h]
        L = max(w, h)
        r = M.lab[y:y + h, x:x + w].reshape(-1, 3)
        p = max(2, int(0.4 * L))
        a0, b0, a1, b1 = max(0, x - p), max(0, y - p), min(W, x + w + p), min(H, y + h + p)
        anel = M.lab[b0:b1, a0:a1].reshape(-1, 3)
        row = sum(1 for j, c in enumerate(cands) if j != i and abs((c[1] + c[3] / 2) - (y + h / 2)) < 0.3 * h and abs(c[3] - h) < 0.35 * h
                  and min(abs(c[0] - (x + w)), abs(x - (c[0] + c[2]))) < 0.8 * h)
        rep = sum(1 for j, c in enumerate(cands) if j != i and 0.7 < max(c[2], c[3]) / float(L) < 1.4 and
                  (abs((c[1] + c[3] / 2) - (y + h / 2)) < 0.3 * h or abs((c[0] + c[2] / 2) - (x + w / 2)) < 0.3 * w))
        dt = min([max(0.0, max(t[0] - (x + w), x - (t[0] + t[2]), 0) + max(t[1] - (y + h), y - (t[1] + t[3]), 0)) for t in txt] or [s]) / float(L)
        F.append([L / s, w / float(h), a / float(w * h), np.abs(r.mean(0) - anel.mean(0)).sum() / 100.0, r[:, 0].std() / 50.0,
                  M.sat[y:y + h, x:x + w].mean() / 255.0, y / float(H), x / float(W), M.tmask[y:y + h, x:x + w].mean(),
                  (pf[y:y + h, x:x + w].mean() if pf is not None else 0.0), row, rep, min(dt, 10.0),
                  max([_dentro(b, c) for c in clic] or [0.0]), M.mag[y:y + h, x:x + w].mean() / 100.0, H / float(W)])
    return np.array(F, np.float32).reshape(-1, 16)


# ================================================================== CLIQUE (propostas)
def propostas(M, itens):
    import catalogo as K
    H, W = M.H, M.W
    P = []

    def add(b, src):
        x, y, w, h = [int(v) for v in b]
        x, y = max(0, x), max(0, y); w, h = min(W - x, w), min(H - y, h)
        if w < 6 or h < 6 or w * h > 0.4 * W * H:
            return
        for q in P:
            if iou(q[0], [x, y, w, h]) > 0.8:
                return
        P.append(([x, y, w, h], src))

    for r in K.retangulos(M.im, amin=0.0006, amax=0.35, ret=0.75):
        add(r, 0)
    tx = sorted([_px(e["caixa"], W, H) for e in M.txt], key=lambda b: (b[1], b[0]))
    for b in tx:
        h = b[3]
        add([b[0] - 0.9 * h, b[1] - 0.55 * h, b[2] + 1.8 * h, b[3] + 1.1 * h], 1)
    # fileiras de texto (menus, "cada palavra é um botão") e colunas (listas)
    usado = set()
    for i, a in enumerate(tx):
        if i in usado:
            continue
        g = [a]
        for j in range(i + 1, len(tx)):
            c = tx[j]
            if abs((c[1] + c[3] / 2) - (g[-1][1] + g[-1][3] / 2)) < 0.45 * a[3] and 0 <= c[0] - (g[-1][0] + g[-1][2]) < 4 * a[3]:
                g.append(c); usado.add(j)
        if len(g) >= 2:
            u = K._uniao(g); add([u[0] - 0.5 * a[3], u[1] - 0.5 * a[3], u[2] + a[3], u[3] + a[3]], 2)
    for i, a in enumerate(tx):
        g = [a]
        for c in tx[i + 1:]:
            if abs(c[0] - a[0]) < 0.6 * a[3] and abs(c[3] - a[3]) < 0.4 * a[3] and c[1] - (g[-1][1] + g[-1][3]) < 3.5 * a[3]:
                g.append(c)
        if len(g) >= 3:
            u = K._uniao(g); add([u[0] - 0.5 * a[3], u[1] - 0.5 * a[3], u[2] + a[3], u[3] + a[3]], 3)
    ms, fg = K.manchas(M.im, M.lab)
    for k in (7, 15):
        f2 = cv2.dilate(fg, np.ones((k // 2, k), np.uint8))
        n, lb, st, cen = cv2.connectedComponentsWithStats(f2, 8)
        for i in range(1, n):
            x, y, w, h, a = st[i]
            if 0.0006 * W * H < w * h < 0.12 * W * H:
                add([x, y, w, h], 4)
    for it in itens:
        if it["classe"] in ("lista", "cartao", "imagem"):
            add(_px(it["caixa"], W, H), 5)
    return P


def feats_propostas(M, P, pf=None):
    H, W = M.H, M.W
    tipos = {"texto": [], "botao": [], "campo": [], "cartao": [], "imagem": []}
    for e in M.els:
        t = e.get("tipo")
        t = "botao" if t == "botao_icone" else ("cartao" if t in ("painel", "info") else t)
        if t in tipos:
            tipos[t].append(_px(e["caixa"], W, H))
    txt = [_px(e["caixa"], W, H) for e in M.txt]
    F = []
    for b, src in P:
        x, y, w, h = b
        r = M.lab[y:y + h, x:x + w].reshape(-1, 3)
        p = max(2, int(0.15 * min(w, h)) + 2)
        a0, b0, a1, b1 = max(0, x - p), max(0, y - p), min(W, x + w + p), min(H, y + h + p)
        mo = np.ones((b1 - b0, a1 - a0), bool); mo[y - b0:y - b0 + h, x - a0:x - a0 + w] = False
        anel = M.lab[b0:b1, a0:a1][mo] if mo.any() else r
        bd = np.concatenate([M.canny[y, x:x + w], M.canny[min(H - 1, y + h - 1), x:x + w], M.canny[y:y + h, x], M.canny[y:y + h, min(W - 1, x + w - 1)]])
        tin = [t for t in txt if _centro_em(t, b)]
        th = np.mean([t[3] for t in tin]) / float(h) if tin else 0.0
        rep = sum(1 for q, _ in P if q is not b and 0.8 < q[2] / float(w) < 1.25 and 0.8 < q[3] / float(h) < 1.25 and
                  (abs(q[1] - y) < 0.3 * h or abs(q[0] - x) < 0.3 * w) and iou(q, b) < 0.3)
        f = [x / float(W), y / float(H), w / float(W), h / float(H), np.log(w * h / float(W * H)), np.log(w / float(h)),
             r[:, 0].mean() / 255.0, r[:, 1].mean() / 255.0, r[:, 2].mean() / 255.0, r[:, 0].std() / 50.0,
             np.abs(r.mean(0) - anel.mean(0)).sum() / 100.0, bd.mean() / 255.0, M.canny[y:y + h, x:x + w].mean() / 255.0,
             (M.mag[y:y + h, x:x + w] < 5).mean(), M.sat[y:y + h, x:x + w].mean() / 255.0, len(tin), M.tmask[y:y + h, x:x + w].mean(),
             th, rep, (pf[y:y + h, x:x + w].mean() if pf is not None else 0.0), H / float(W)]
        for k in ("texto", "botao", "campo", "cartao", "imagem"):
            f.append(max([iou(b, c) for c in tipos[k]] or [0.0]))
        f += [1.0 if src == k else 0.0 for k in range(6)]
        F.append(f)
    return np.array(F, np.float32).reshape(-1, 32)


# ================================================================== IMAGENS (propostas de foto/ilustração/produto)
def prop_imagens(M, pf, itens):
    import catalogo as K
    H, W = M.H, M.W
    P = []

    def add(b):
        x, y, w, h = [int(v) for v in b]
        x, y = max(0, x), max(0, y); w, h = min(W - x, w), min(H - y, h)
        if w < 8 or h < 8 or w * h < 0.002 * W * H:
            return
        for q in P:
            if iou(q, [x, y, w, h]) > 0.85:
                return
        P.append([x, y, w, h])

    tx_px = [_px(e["caixa"], W, H) for e in M.txt]
    if pf is not None:
        for t in (0.35, 0.5, 0.7):
            fts, _ = K.imagens(M.im, tx_px, M.lab, P=(pf > t).astype(np.uint8))
            for f in fts:
                add(f["px"])
    else:
        fts, _ = K.imagens(M.im, tx_px, M.lab)
        for f in fts:
            add(f["px"])
    s = min(H, W)
    for kk in (0.2, 0.35):
        k = min(99, (int(kk * s) | 1))
        bg = cv2.medianBlur(M.im, max(3, k))
        d = np.linalg.norm(M.lab - K._lab(bg), axis=2)
        fg = cv2.morphologyEx((d > 22).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lb, st, cen = cv2.connectedComponentsWithStats(fg, 8)
        for i in range(1, n):
            x, y, w, h, a = st[i]
            if max(w, h) >= 0.08 * s and a >= 0.2 * w * h:
                add([x, y, w, h])
    for r in K.retangulos(M.im, amin=0.003, amax=0.9, ret=0.8):
        add(r)
    for it in itens:
        if it["classe"] in ("imagem", "cartao"):
            add(_px(it["caixa"], W, H))
    # (01/12, rodada 2) a FOTO DO CARTÃO: a parte sem texto de um cartão/botão grande (em cima do 1º texto ou à esquerda
    # dele). Era o que faltava nos itens 8 (produtos da New Arrivals) e 17 (miniaturas dos cursos): foto clara em fundo claro
    # não tem textura de foto, mas é a parte de cima/esquerda do cartão.
    for b in partes_sem_texto(M, itens):
        add(b)
    return P


def partes_sem_texto(M, itens):
    """caixas (px) da parte sem texto dos cartões/botões grandes: em cima do primeiro texto e à esquerda dele"""
    H, W = M.H, M.W
    out = []
    caixas = [it["caixa"] for it in itens if it["classe"] in ("cartao", "botao") and it["caixa"][2] * it["caixa"][3] >= 0.006]
    caixas += [e["caixa"] for e in M.els if e.get("tipo") in ("botao", "cartao") and e["caixa"][2] * e["caixa"][3] >= 0.006]
    txt = [_px(e["caixa"], W, H) for e in M.txt if e.get("tipo") == "texto"]
    for c in caixas:
        x, y, w, h = _px(c, W, H)
        tin = [t for t in txt if _centro_em(t, [x, y, w, h]) and t[2] * t[3] < 0.6 * w * h]
        if not tin:
            continue
        p = max(2, int(0.03 * min(w, h)))
        topo = min(t[1] for t in tin) - p - y
        if topo >= 0.3 * h:
            out.append([x + p, y + p, w - 2 * p, topo - p])
        esq = min(t[0] for t in tin) - p - x
        if esq >= 0.22 * w:
            out.append([x + p, y + p, esq - p, h - 2 * p])
    return out


def feats_imagens(M, P, pf):
    H, W = M.H, M.W
    F = []
    for b in P:
        x, y, w, h = b
        r = M.lab[y:y + h, x:x + w]
        q = (M.im[y:y + h, x:x + w][::2, ::2] // 32).reshape(-1, 3).astype(np.int32)
        ncor = len(np.unique(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]))
        p = max(2, int(0.1 * min(w, h)) + 2)
        a0, b0, a1, b1 = max(0, x - p), max(0, y - p), min(W, x + w + p), min(H, y + h + p)
        mo = np.ones((b1 - b0, a1 - a0), bool); mo[y - b0:y - b0 + h, x - a0:x - a0 + w] = False
        pin = pf[y:y + h, x:x + w].mean() if pf is not None else 0.0
        pout = pf[b0:b1, a0:a1][mo].mean() if (pf is not None and mo.any()) else 0.0
        bd = np.concatenate([M.canny[y, x:x + w], M.canny[min(H - 1, y + h - 1), x:x + w], M.canny[y:y + h, x], M.canny[y:y + h, min(W - 1, x + w - 1)]])
        ntx = sum(1 for e in M.txt if _centro_em(_px(e["caixa"], W, H), b))
        F.append([x / float(W), y / float(H), w / float(W), h / float(H), np.log(w * h / float(W * H)), np.log(w / float(h)),
                  pin, pout, pin - pout, r[..., 0].std() / 50.0, r[..., 1].std() / 50.0, r[..., 2].std() / 50.0, ncor / 50.0,
                  M.sat[y:y + h, x:x + w].mean() / 255.0, (M.mag[y:y + h, x:x + w] < 2).mean(), ((M.mag[y:y + h, x:x + w] > 10) & (M.mag[y:y + h, x:x + w] < 160)).mean(),
                  M.canny[y:y + h, x:x + w].mean() / 255.0, bd.mean() / 255.0, M.tmask[y:y + h, x:x + w].mean(), ntx, H / float(W)])
    return np.array(F, np.float32).reshape(-1, 21)


def rotular_imagens(s, M, P):
    H, W = M.H, M.W
    cheio = bool(s.get("mao"))
    gt = [g for c, g, _ in s.get("mao", []) if c == "imagem"] + [g for c, g, _ in s["doug"] if c in ("imagem", "imagem_anim")]
    nz = [g for c, g, _ in s.get("mao", []) if c == "n"]
    y = []
    for b in P:
        bn = _nn(b, W, H)
        if any(casa_forte(g, bn) for g in s.get("neg") or []):
            y.append(0)
        elif any(casa_forte(g, bn) for g in gt):
            y.append(1)
        elif cheio and not any(iou(g, bn) > 0.2 or _centro_em(bn, g) for g in gt) and not any(_centro_em(bn, g) or iou(g, bn) > 0.3 for g in nz):
            y.append(0)
        else:
            y.append(-1)
    return np.array(y, np.int8)


def prever_imagens(m, M, pf, itens):
    if m.get("imagem") is None:
        return None
    P = prop_imagens(M, pf, itens)
    if not P:
        return []
    pr = m["imagem"].predict_proba(feats_imagens(M, P, pf))[:, 1]
    # (01/12, rodada 2) fotos REPETIDAS na mesma fileira (grade de produtos/jogos) valem com certeza menor: uma confirma a outra
    med = [(float(p), b) for p, b in zip(pr, P) if LIM_IRMAO <= p < LIM_IMAGEM]
    def _irma(b):
        return any(q is not b and iou(b, q) < 0.1 and abs((q[1] + q[3] / 2) - (b[1] + b[3] / 2)) < 0.25 * b[3]
                   and 0.75 < q[2] / float(b[2]) < 1.33 and 0.75 < q[3] / float(b[3]) < 1.33 for _, q in med + [(1, q2) for p2, q2 in zip(pr, P) if p2 >= LIM_IMAGEM])
    out = sorted([(float(p), b) for p, b in zip(pr, P) if p >= LIM_IMAGEM] + [(p, b) for p, b in med if _irma(b)], key=lambda t: -t[0])
    fica = []
    for p, b in out:
        if any(iou(b, q) > 0.4 for _, q in fica):
            continue
        fica.append((p, b))
    return [dict(px=b, conf=round(p, 2)) for p, b in fica]


LIM_IRMAO = 0.6           # (01/12, rodada 2) foto com irmã do mesmo tamanho na fileira
LIM_IMAGEM = 0.8          # (30/11) escolhido na validação cruzada: imagens 32/42 achadas com 81% de precisão


# ================================================================== rótulos de treino de um site
def rotular(s, M, itens, mf=None):
    """s: dict com doug=[(classe, caixa, nota)], mao=[(classe, caixa, sub)], cliques=[(nome, k, x, y)], neg=[caixa] (x do doug)"""
    H, W = M.H, M.W
    negs = s.get("neg") or []
    cheio = bool(s.get("mao"))
    gt_img = [g for c, g, _ in s.get("mao", []) if c == "imagem"] + [g for c, g, _ in s["doug"] if c in ("imagem", "imagem_anim")]
    gt_n = [g for c, g, _ in s.get("mao", []) if c == "n"]
    Fb, _ = feats_blocos(M)
    yb = rotulos_blocos(M, gt_img, gt_n, so_positivos=not cheio)
    pf = mapa_foto(mf, M) if mf is not None else None
    # ícones
    ci = cand_icones(M)
    Fi = feats_icones(M, ci, pf)
    gi = [g for c, g, _ in s.get("mao", []) if c in ("icone", "logo")] + [g for c, g, _ in s["doug"] if c == "botao" and g[2] * g[3] < 0.01]
    pts_b = [(x, y) for _, k, x, y in s.get("cliques", []) if k == "b"]
    yi = []
    for x, y, w, h, a in ci:
        bn = _nn([x, y, w, h], W, H)
        if any(casa_forte(g, bn) for g in negs):
            yi.append(0)
        elif any(iou(g, bn) >= 0.3 or (_centro_em(bn, g) and _area(bn) > 0.15 * _area(g)) for g in gi):
            yi.append(1)
        elif cheio and any(bn[0] <= px <= bn[0] + bn[2] and bn[1] <= py <= bn[1] + bn[3] for px, py in pts_b) and M.tmask[y:y + h, x:x + w].mean() < 0.2:
            yi.append(1)
        elif cheio and not any(_centro_em(bn, g) or iou(g, bn) > 0.2 for g in gt_n):
            yi.append(0)
        else:
            yi.append(-1)
    # clique
    P = propostas(M, itens)
    Fp = feats_propostas(M, P, pf)
    gtc = [("cartao" if c == "grande" else c, g) for c, g, _ in s["doug"] if c in ("botao", "campo", "cartao", "lista", "grande")] + [("cartao", g) for c, g, _ in s.get("mao", []) if c == "cartao"]
    # (13:34) itens do CIS dentro de uma caixa "vários itens" do doug estão errados: não ensinam o tipo que o CIS deu
    errados = set()
    for c, g, _ in s["doug"]:
        if c == "varios":
            errados |= {id(e) for e in itens_dentro(g, M.els)}
    cis = []
    for e in M.els:
        if id(e) in errados:
            continue
        t = e.get("tipo")
        t = "botao" if t == "botao_icone" else t
        if t in ("botao", "campo", "cartao"):
            cis.append((t, e["caixa"]))
    yp = []
    for b, src in P:
        bn = _nn(b, W, H)
        lab = None
        for c, g in gtc:
            if casa_forte(g, bn):
                lab = c
        if lab is None and cheio:
            for _, k, px, py in s.get("cliques", []):
                if bn[0] <= px <= bn[0] + bn[2] and bn[1] <= py <= bn[1] + bn[3]:
                    if k == "b" and _area(bn) < 0.05 and sum(1 for t in M.txt if _centro_em(_px(t["caixa"], W, H), b)) <= 1:
                        lab = "botao"
                    elif k == "c" and _area(bn) < 0.08:
                        lab = "campo"
                    elif k == "k" and _area(bn) < 0.3:
                        lab = "cartao"
        if lab is None:
            for c, g in cis:
                if iou(g, bn) >= 0.6:
                    lab = c
        if lab is None and any(casa_forte(g, bn) for g in negs):
            lab = "nada"
        if lab is None and any(c == "varios" and (iou(g, bn) > 0.15 or _centro_em(bn, g)) for c, g, _ in s["doug"]):
            lab = -1
        if lab is None:
            perto = any(iou(g, bn) > 0.15 or _centro_em(g, bn) for _, g in gtc) or any(iou(g, bn) > 0.3 for _, g in cis)
            if cheio:
                perto = perto or any(bn[0] <= px <= bn[0] + bn[2] and bn[1] <= py <= bn[1] + bn[3] for _, k, px, py in s.get("cliques", []))
                perto = perto or any(_centro_em(bn, g) for g in gt_n)
            lab = None if perto else "nada"
        yp.append(-1 if lab in (None, -1) else CL_CLIQUE.index(lab))
    return dict(Fb=Fb, yb=yb, Fi=Fi, yi=np.array(yi, np.int8), Fp=Fp, yp=np.array(yp, np.int8))


def _rf(n=120, prof=14):
    from sklearn.ensemble import RandomForestClassifier
    return RandomForestClassifier(n_estimators=n, max_depth=prof, min_samples_leaf=2, class_weight="balanced_subsample",
                                  n_jobs=1, random_state=7)


def treinar(sites, carregar_img, so_foto=False):
    """sites: lista de dicts (dados.sites); carregar_img(s) -> imagem BGR. Devolve o modelo (dict)."""
    import catalogo as K
    t0 = time.time()
    prep = []
    for s in sites:
        im, f = K._preparar(carregar_img(s))
        M = Mapas(im, s["elementos"])
        itens = K.catalogar(im, s["elementos"], usar_aprendido=False)["itens"]
        prep.append((s, M, itens))
    # 1) foto
    Xb, Yb = [], []
    for s, M, itens in prep:
        Fb, _ = feats_blocos(M)
        cheio = bool(s.get("mao"))
        yb = rotulos_blocos(M, [g for c, g, _ in s.get("mao", []) if c == "imagem"] + [g for c, g, _ in s["doug"] if c in ("imagem", "imagem_anim")],
                            [g for c, g, _ in s.get("mao", []) if c == "n"], so_positivos=not cheio)
        k = yb >= 0
        Xb.append(Fb[k]); Yb.append(yb[k])
    mf = _rf(80, 12).fit(np.concatenate(Xb), np.concatenate(Yb))
    m = dict(foto=mf, versao="catalogo_aprendido_v1", quando=time.strftime("%Y-%m-%d %H:%M"), sites=len(sites))
    if so_foto:
        return m
    Xi, Yi, Xp, Yp = [], [], [], []
    for s, M, itens in prep:
        r = rotular(s, M, itens, mf)
        k = r["yi"] >= 0; Xi.append(r["Fi"][k]); Yi.append(r["yi"][k])
        k = r["yp"] >= 0; Xp.append(r["Fp"][k]); Yp.append(r["yp"][k])
    Xm, Ym = [], []
    for s, M, itens in prep:
        pf = mapa_foto(mf, M)
        P = prop_imagens(M, pf, itens)
        y = rotular_imagens(s, M, P)
        k = y >= 0
        if k.any():
            Xm.append(feats_imagens(M, P, pf)[k]); Ym.append(y[k])
    Ym = np.concatenate(Ym)
    if len(set(Ym.tolist())) == 2:
        m["imagem"] = _rf(300, 12).fit(np.concatenate(Xm), Ym)
    Yi = np.concatenate(Yi)
    if len(set(Yi.tolist())) == 2:
        m["icone"] = _rf(120, 10).fit(np.concatenate(Xi), Yi)
    Yp = np.concatenate(Yp)
    m["clique"] = _rf(150, 14).fit(np.concatenate(Xp), Yp)
    m["exemplos"] = dict(blocos=int(sum(len(y) for y in Yb)), icones=int(len(Yi)), imagens=int(len(Ym)), imagens_sim=int((Ym == 1).sum()), propostas=int(len(Yp)),
                         por_classe={CL_CLIQUE[k]: int((Yp == k).sum()) for k in range(len(CL_CLIQUE))})
    m["segundos"] = round(time.time() - t0, 1)
    return m


# ================================================================== uso pelo catálogo
LIM_CLIQUE = 0.6          # (30/11) validação cruzada: mesma cobertura que 0,7 e mais caixas do doug


def prever(m, im, elementos, itens, M=None, pf=None):
    M = M or Mapas(im, elementos)
    H, W = M.H, M.W
    if m.get("clique") is None:
        return []
    if pf is None and m.get("foto") is not None:
        pf = mapa_foto(m["foto"], M)
    P = propostas(M, itens)
    if not P:
        return []
    F = feats_propostas(M, P, pf)
    pr = m["clique"].predict_proba(F)
    cls = list(m["clique"].classes_)
    out = []
    for (b, src), p in zip(P, pr):
        k = int(np.argmax(p))
        c = CL_CLIQUE[cls[k]]
        if c == "nada" or p[k] < LIM_CLIQUE:
            continue
        out.append(dict(classe=c, caixa=[round(v, 4) for v in _nn(b, W, H)], conf=round(float(p[k]), 2), origem="aprendido:clique"))
    out.sort(key=lambda d: -d["conf"])
    fica = []
    for d in out:
        if any(iou(d["caixa"], q["caixa"]) > 0.4 for q in fica):
            continue
        fica.append(d)
    return fica


# ================================================================== treino a partir do aval (dentro do CIS)
def _n(t):
    return unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()


def classe_doug(nota):
    t = _n(nota)
    if re.search(r"lista|list |list$|formular|cada letra|varios|cada palavra|cada u ?m|\d+ bot|dois bot|area cheia|cada des|ignorados|area de texto e botao", t):
        return "lista"
    if re.search(r"campo|text ?box|textt|e-?mail|\bnome\b|senha|check ?box|area de texto|area text", t) and "botao" not in t:
        return "campo"
    if re.search(r"cardapio|area clicavel|area toda|area de link|acessar item", t):
        return "cartao"
    if re.search(r"\bfoto\b", t):
        return "imagem"
    if re.search(r"anima|efeito|movimento|\bluz\b", t):
        return "imagem_anim"
    return "botao"


def itens_dentro(caixa, elementos):
    """(30/11 13:34, regra do doug) os itens do CIS que a caixa dele pega: centro dentro e do tamanho da caixa ou menor
    (a foto grande por trás nunca conta: a caixa pequena sobre botões em cima de uma foto fala dos botões)."""
    out = []
    a = caixa[2] * caixa[3]
    for e in elementos or []:
        c = e.get("caixa")
        if not c or e.get("origem") == "aval_doug" or (e.get("ignorar") and e.get("tipo") != "texto"):
            continue
        cx, cy = c[0] + c[2] / 2, c[1] + c[3] / 2
        if caixa[0] <= cx <= caixa[0] + caixa[2] and caixa[1] <= cy <= caixa[1] + caixa[3] and c[2] * c[3] <= 1.3 * a:
            out.append(e)
    return out


def classe_doug_caixa(nota, caixa, elementos):
    """(30/11 13:31, regra do doug) caixa SEM nota: grande = imagem de fundo/bloco que não foi pego inteiro (ou o cartão
    inteiro); larga e baixa em cima de texto = título que faltou; o resto (ícone pequeno, item de menu, o botão que o CIS
    tinha chamado de esfera) = botão. Caixa sobre o que o CIS já achou = o TIPO estava errado (ou faltou efeito)."""
    if str(nota or "").strip():
        return classe_doug(nota)
    a = caixa[2] * caixa[3]
    if a >= 0.12:
        return "grande"            # (13:34) foto/fundo inteiro: os itens em cima dela NÃO estão errados
    dentro = itens_dentro(caixa, elementos)
    if len(dentro) >= 2:
        tx = [e for e in dentro if e.get("tipo") == "texto"]
        ys = [e["caixa"][1] + e["caixa"][3] / 2 for e in tx]
        hmax = max([e["caixa"][3] for e in tx] or [0])
        partido = len(tx) == len(dentro) and (max(ys) - min(ys) < 0.6 * hmax or caixa[3] <= 2.5 * hmax)   # título em pedaços
        if not partido:
            return "varios"        # (13:34) caixa que pega VÁRIOS itens: todos os de dentro estão errados
    for e in elementos or []:
        if e.get("tipo") == "texto" and e.get("caixa") and e.get("origem") != "aval_doug":
            c = e["caixa"]
            ix = max(0.0, min(c[0] + c[2], caixa[0] + caixa[2]) - max(c[0], caixa[0]))
            iy = max(0.0, min(c[1] + c[3], caixa[1] + caixa[3]) - max(c[1], caixa[1]))
            if ix * iy >= 0.3 * c[2] * c[3] and caixa[3] >= 0.035 and caixa[2] >= 0.3:
                return "titulo"
    return "botao"


def sites_do_aval(raiz_teste=None):
    """os sites com caixas do doug (aval_doug.jsonl) + o gabarito à mão dos itens 1–17 (aprendizado\\catalogo_gabarito.json)"""
    raiz_teste = raiz_teste or AQUI
    aval = os.path.join(raiz_teste, "aprendizado", "aval_doug.jsonl")
    M = {}
    for ln in open(aval, encoding="utf-8"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        cx = [c for c in r.get("caixas") or [] if c.get("lado", "imagem") == "imagem" and c.get("caixa")]
        ng = [c["caixa"] for c in r.get("negativas") or [] if str(c.get("id") or "").startswith("cat") and len(c.get("caixa") or []) == 4]
        if cx or ng:
            M[r.get("titulo")] = (cx, ng)        # a última avaliação vale
    try:
        GJ = json.load(open(os.path.join(AQUI, "aprendizado", "catalogo_gabarito.json"), encoding="utf-8"))
    except Exception:
        GJ = {}
    pasta_saidas = SAIDAS if os.path.abspath(raiz_teste) == os.path.abspath(AQUI) else os.path.join(raiz_teste, "saidas")
    itens = json.load(open(os.path.join(pasta_saidas, "_aval", "itens.json"), encoding="utf-8"))
    out = []
    for it in itens:
        n = it["num"]
        g = GJ.get(it.get("titulo") or "") or {}
        if it.get("titulo") not in M and not g:
            continue
        pasta = os.path.join(pasta_saidas, it["trabalho"])
        ent = next((os.path.join(pasta, f) for f in ("entrada.png", "entrada.jpg") if os.path.isfile(os.path.join(pasta, f))), None)
        try:
            an = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))
        except Exception:
            continue
        if not ent:
            continue
        an = an.get("analise", an)
        doug = []
        cxs, ngs = M.get(it.get("titulo")) or ([], [])
        for c in cxs:
            b = [float(v) for v in c["caixa"]]
            b = [max(0.0, b[0]), max(0.0, b[1]), b[2] + min(0.0, b[0]), b[3] + min(0.0, b[1])]
            doug.append((classe_doug_caixa(c.get("nota"), b, an.get("elementos")), b, str(c.get("nota") or "")))
        out.append(dict(num=n, titulo=it.get("titulo"), img=ent, elementos=an.get("elementos") or [], doug=doug, neg=ngs,
                        mao=[tuple(x) for x in g.get("mao", [])], cliques=[tuple(x) for x in g.get("cliques", [])]))
    return out


def _ler(s):
    return cv2.imdecode(np.fromfile(s["img"], np.uint8), cv2.IMREAD_COLOR)


def treinar_e_gravar(destino=None):
    sys.path.insert(0, AQUI)
    S = sites_do_aval()
    m = treinar(S, _ler)
    destino = destino or os.path.join(AQUI, "aprendizado", "catalogo_modelo.pkl")
    tmp = destino + ".tmp"
    pickle.dump(m, open(tmp, "wb"))
    os.replace(tmp, destino)
    return dict(sites=len(S), exemplos=m.get("exemplos"), segundos=m.get("segundos"), arquivo=destino)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "treinar":
        print(json.dumps(treinar_e_gravar(), ensure_ascii=False))
