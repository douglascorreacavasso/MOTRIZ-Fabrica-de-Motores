"""Leitura e escrita de imagem sem biblioteca externa: PNG de 8 bits (cinza, RGB, RGBA, paleta) ou matriz de números."""
import base64, struct, zlib
import numpy as np
def ler_png(b):
    if b[:8] != b"\x89PNG\r\n\x1a\n": raise ValueError("a imagem precisa ser PNG")
    p, dat, pal = 8, b"", None
    while p < len(b):
        n, t = struct.unpack(">I4s", b[p:p + 8]); c = b[p + 8:p + 8 + n]; p += 12 + n
        if t == b"IHDR": W, H, bit, cor, _, _, ent = struct.unpack(">IIBBBBB", c)
        elif t == b"PLTE": pal = np.frombuffer(c, np.uint8).reshape(-1, 3)
        elif t == b"IDAT": dat += c
        elif t == b"IEND": break
    if bit != 8 or ent or cor not in (0, 2, 3, 4, 6) or W * H > 20_000_000: raise ValueError("salve o PNG em 8 bits, sem entrelaçamento")
    k = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[cor]; raw = np.frombuffer(zlib.decompress(dat), np.uint8).reshape(H, W * k + 1); out = np.zeros((H, W * k), np.uint8); ant = np.zeros(W * k, np.int32)
    for y in range(H):
        f, l = raw[y, 0], raw[y, 1:].astype(np.int32)
        if f == 1: l = np.cumsum(l.reshape(W, k), 0).reshape(-1) & 255
        elif f == 2: l = (l + ant) & 255
        elif f in (3, 4):
            l = l.tolist(); a = ant.tolist()
            for i in range(W * k):
                e = l[i - k] if i >= k else 0; u = a[i]
                if f == 3: v = (e + u) >> 1
                else: q = a[i - k] if i >= k else 0; z = e + u - q; pa, pb, pc = abs(z - e), abs(z - u), abs(z - q); v = e if pa <= pb and pa <= pc else u if pb <= pc else q
                l[i] = (l[i] + v) & 255
            l = np.array(l, np.int32)
        out[y] = l; ant = l
    a = out.reshape(H, W, k)
    return pal[a[..., 0]] if cor == 3 else np.repeat(a[..., :1], 3, 2) if cor in (0, 4) else a[..., :3]
def png(a):
    a = np.clip(np.asarray(a), 0, 255).astype(np.uint8); a = np.repeat(a[..., None], 3, 2) if a.ndim == 2 else a; H, W, _ = a.shape; raw = np.concatenate([np.zeros((H, 1), np.uint8), a.reshape(H, -1)], 1).tobytes(); ch = lambda t, c: struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c))
    return base64.b64encode(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 6)) + ch(b"IEND", b"")).decode()
def imagem(v, nome="imagem"):
    """Devolve sempre RGB em ponto flutuante de 0 a 255."""
    if isinstance(v, str):
        try: return ler_png(base64.b64decode(v.split(",")[-1])).astype(float)
        except (ValueError, zlib.error, struct.error, UnboundLocalError) as x: raise ValueError(f"'{nome}': {x}")
    if not isinstance(v, list) or not v: raise ValueError(f"'{nome}' precisa ser um PNG em base64 ou uma matriz de números de 0 a 255")
    try: a = np.asarray(v, float)
    except (ValueError, TypeError): raise ValueError(f"'{nome}' tem linhas de tamanhos diferentes ou algo que não é número")
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    if a.ndim != 3 or a.shape[2] != 3 or not np.isfinite(a).all() or a.min() < 0 or a.max() > 255 or a.size > 60_000_000: raise ValueError(f"'{nome}' tem formato inválido")
    return a
def cinza(a): return a @ np.array([.299, .587, .114])
def rotular(m, oito=False):
    """Separa manchas ligadas (união de trechos por linha). Devolve o mapa de números e quantas são."""
    H, W = m.shape; pai = [0]; L = np.zeros((H, W), np.int32); ant = []; g = 1 if oito else 0
    def raiz(i):
        while pai[i] != i: pai[i] = pai[pai[i]]; i = pai[i]
        return i
    for y in range(H):
        d = np.diff(np.concatenate([[0], m[y].astype(np.int8), [0]])); at = []; j = 0
        for a, b in zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist()):
            r = 0
            while j < len(ant) and ant[j][1] + g <= a: j += 1
            k = j
            while k < len(ant) and ant[k][0] < b + g:
                q = raiz(ant[k][2])
                if r and q != r: pai[max(q, r)] = min(q, r); r = min(q, r)
                else: r = q
                k += 1
            if not r: r = len(pai); pai.append(r)
            at.append((a, b, r)); L[y, a:b] = r
        ant = at
    num = {}; mapa = np.zeros(len(pai), np.int32)
    for i in range(1, len(pai)): mapa[i] = num.setdefault(raiz(i), len(num) + 1)
    return mapa[L], len(num)
