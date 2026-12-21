# -*- coding: utf-8 -*-
"""Aprendizado de máquina com as MARCAÇÕES de erro do usuário (local, numpy, sem modelo externo).

Cada vez que o usuário marca no site "aqui está errado" (círculo/retângulo, com ou sem nota), a marcação vira exemplo:
  - os pedaços (blocos de uma grade) que caem dentro da marcação = ERRO que o usuário vê (1);
  - os outros pedaços da mesma página = o que ele não apontou (0, peso menor: pode ser só que não deu tempo de marcar).
Cada pedaço é descrito por medidas original × site: estrutura (SSIM), cor (CIEDE2000), % de pixels iguais, diferença
de brilho, de saturação e de matiz, energia de detalhe fino (luz concentrada) e se fica numa esfera/botão/texto.
Um modelo de regressão logística aprende QUE TIPO de diferença o usuário considera erro (ex.: ele liga para luz espalhada
"tipo fumaça" na beirada de uma esfera, não para um ruído no céu).

Uso:
  - na régua: lista os "erros prováveis" (onde ele provavelmente marcaria) e desenha no mapa;
  - na calibração: corrige mais forte nesses lugares e nos lugares que ele já marcou nesta imagem.
Arquivos: aprendizado\\apontamentos.jsonl (marcações) e aprendizado\\modelo_erros.json (pesos aprendidos)."""
import os, json, time, math, hashlib
import numpy as np
import cv2

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aprendizado")
ARQ = os.path.join(PASTA, "apontamentos.jsonl")
MODELO = os.path.join(PASTA, "modelo_erros.json")
GX, GY = 32, 18
NOMES = ["1-ssim", "delta_e", "pix_dif", "dV", "dS", "dH", "detalhe_o", "detalhe_s", "detalhe_dif", "esfera", "botao", "texto", "borda_esfera"]


def hash_imagem(img):
    p = cv2.resize(img, (64, 36), interpolation=cv2.INTER_AREA)
    return hashlib.sha1(p.tobytes()).hexdigest()[:16]


def _tiles(shape):
    H, W = shape[:2]
    th, tw = H / GY, W / GX
    for j in range(GY):
        for i in range(GX):
            yield j, i, slice(int(j * th), int((j + 1) * th)), slice(int(i * tw), int((i + 1) * tw))


def caracteristicas(orig, site, analise=None):
    """Matriz (GY*GX, len(NOMES)) de medidas por pedaço, na resolução de orig."""
    from avaliar import _ssim_mapa, ciede2000, _lab
    o = orig; s = cv2.resize(site, (o.shape[1], o.shape[0]), interpolation=cv2.INTER_AREA)
    sm = _ssim_mapa(cv2.cvtColor(o, cv2.COLOR_BGR2GRAY), cv2.cvtColor(s, cv2.COLOR_BGR2GRAY))
    de = ciede2000(_lab(o), _lab(s))
    ho, hs = cv2.cvtColor(o, cv2.COLOR_BGR2HSV).astype(np.float32), cv2.cvtColor(s, cv2.COLOR_BGR2HSV).astype(np.float32)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    to = cv2.morphologyEx(o.max(axis=2), cv2.MORPH_TOPHAT, k).astype(np.float32)
    ts = cv2.morphologyEx(s.max(axis=2), cv2.MORPH_TOPHAT, k).astype(np.float32)
    dif = np.abs(o.astype(np.int16) - s.astype(np.int16)).max(axis=2) > 25
    H, W = o.shape[:2]
    masc = {t: np.zeros((H, W), np.uint8) for t in ("esfera", "botao", "texto", "borda_esfera")}
    for e in (analise or {}).get("elementos", []):
        x, y, w, h = e["caixa"]
        if e["tipo"] == "esfera" and e.get("r"):
            cx, cy, r = int(e["cx"] * W), int(e["cy"] * H), int(e["r"] * W)
            cv2.circle(masc["esfera"], (cx, cy), r, 1, -1)
            cv2.circle(masc["borda_esfera"], (cx, cy), r, 1, max(2, int(0.25 * r)))
        elif e["tipo"] in ("botao", "botao_icone", "campo"):
            masc["botao"][int(y * H):int((y + h) * H), int(x * W):int((x + w) * W)] = 1
        elif e["tipo"] == "texto":
            masc["texto"][int(y * H):int((y + h) * H), int(x * W):int((x + w) * W)] = 1
    X = []
    for j, i, ys, xs in _tiles(o.shape):
        a, b = ho[ys, xs], hs[ys, xs]
        dh = np.abs(((a[..., 0] - b[..., 0]) + 90) % 180 - 90).mean() / 90.0
        X.append([1 - float(sm[ys, xs].mean()), float(de[ys, xs].mean()) / 30.0, float(dif[ys, xs].mean()),
                  float((a[..., 2] - b[..., 2]).mean()) / 255.0, float((a[..., 1] - b[..., 1]).mean()) / 255.0, dh,
                  float(to[ys, xs].mean()) / 40.0, float(ts[ys, xs].mean()) / 40.0, float(np.abs(to[ys, xs] - ts[ys, xs]).mean()) / 40.0,
                  float(masc["esfera"][ys, xs].mean()), float(masc["botao"][ys, xs].mean()), float(masc["texto"][ys, xs].mean()),
                  float(masc["borda_esfera"][ys, xs].mean())])
    return np.array(X, np.float32)


def rotulos(marcas, shape):
    """1 para os pedaços que caem numa marcação (caixas normalizadas)."""
    H, W = shape[:2]
    y = np.zeros(GY * GX, np.float32)
    for n, (j, i, ys, xs) in enumerate(_tiles(shape)):
        cx, cy = (xs.start + xs.stop) / 2 / W, (ys.start + ys.stop) / 2 / H
        for m in marcas:
            x0, y0, w, h = m["caixa"]
            if x0 <= cx <= x0 + w and y0 <= cy <= y0 + h:
                y[n] = 1
    return y


def guardar(pagina_id, img_hash, marcas, X, origem="tela"):
    os.makedirs(PASTA, exist_ok=True)
    with open(ARQ, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), pagina=pagina_id, imagem=img_hash, origem=origem,
                                 marcas=marcas, X=np.round(X, 4).tolist()), ensure_ascii=False) + "\n")


def ler():
    if not os.path.exists(ARQ):
        return []
    out = []
    with open(ARQ, encoding="utf-8") as fh:
        for ln in fh:
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    return out


def treinar(epocas=600, l2=0.02, peso_neg=0.25):
    """Regressão logística com peso de classe (marcados = 1; não marcados = 0 com peso menor). Grava modelo_erros.json."""
    ex = ler()
    if not ex:
        return None
    Xs, ys, ws = [], [], []
    for e in ex:
        X = np.array(e["X"], np.float32)
        y = rotulos(e["marcas"], (GY * 10, GX * 10))
        Xs.append(X); ys.append(y)
        ws.append(np.where(y > 0, 1.0, peso_neg))
    X, y, w = np.vstack(Xs), np.concatenate(ys), np.concatenate(ws)
    if y.sum() == 0:
        return None
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Z = (X - mu) / sd
    w_pos = (w * (1 - y)).sum() / max(1e-6, (w * y).sum())          # equilibra as classes
    w = np.where(y > 0, w * w_pos, w)
    beta, b0 = np.zeros(Z.shape[1], np.float32), 0.0
    lr = 0.1
    for _ in range(epocas):
        p = 1 / (1 + np.exp(-(Z @ beta + b0)))
        g = (w * (p - y))
        beta -= lr * (Z.T @ g / w.sum() + l2 * beta)
        b0 -= lr * float(g.sum() / w.sum())
    p = 1 / (1 + np.exp(-(Z @ beta + b0)))
    # qualidade: os pedaços marcados ficam entre os mais prováveis? (AUC por pares)
    pos, neg = p[y > 0], p[y == 0]
    auc = float((pos[:, None] > neg[None, :]).mean()) if len(pos) and len(neg) else None
    modelo = dict(nomes=NOMES, media=mu.tolist(), desvio=sd.tolist(), pesos=beta.tolist(), vies=b0,
                  exemplos=len(ex), pedacos_marcados=int(y.sum()), auc=round(auc, 3) if auc is not None else None,
                  treinado=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(MODELO, "w", encoding="utf-8") as fh:
        json.dump(modelo, fh, ensure_ascii=False, indent=1)
    return modelo


def carregar():
    try:
        with open(MODELO, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def prever(X, modelo=None):
    modelo = modelo or carregar()
    if not modelo:
        return None
    Z = (X - np.array(modelo["media"])) / np.array(modelo["desvio"])
    return 1 / (1 + np.exp(-(Z @ np.array(modelo["pesos"]) + modelo["vies"])))


def mapa_atencao(orig, site, analise, img_hash=None, n=None):
    """Peso 0..1 por pedaço (GY×GX): onde o usuário já marcou nesta imagem (1) + onde o modelo prevê que ele marcaria."""
    X = caracteristicas(orig, site, analise)
    p = prever(X)
    peso = np.zeros(GY * GX, np.float32) if p is None else np.clip((p - 0.5) * 2, 0, 1)
    if img_hash:
        for e in ler():
            if e.get("imagem") == img_hash:
                peso = np.maximum(peso, rotulos(e["marcas"], orig.shape))
    return peso.reshape(GY, GX), (None if p is None else p.reshape(GY, GX))
