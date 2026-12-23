"""BIOMA: Cria criaturas de matemática que vivem, andam ou morrem, e transforma em relevo para imprimir."""
import numpy as np
from p_util import num, vetor, arr
def nucleo(n, R, aneis):
    """Anel de vizinhança (Lenia), já na forma de Fourier; a grade dá a volta."""
    y, x = np.mgrid[:n, :n]; y = np.minimum(y, n - y); x = np.minimum(x, n - x); r = np.hypot(x, y) / R; k = len(aneis); B = np.minimum(np.floor(r * k).astype(int), k - 1); q = r * k % 1
    K = np.where((r < 1) & (r > 0), np.array(aneis)[B] * np.exp(4 - 1 / np.maximum(q * (1 - q), 1e-9)), 0); return np.fft.rfft2(K / K.sum())
def viver(A, R, mu, si, dt, passos, aneis=(1.,), quadros=0):
    n = len(A); F = nucleo(n, R, aneis); fs = []; ms = []; cs = []; an = np.exp(2j * np.pi * np.arange(n) / n)
    for t in range(passos):
        U = np.fft.irfft2(np.fft.rfft2(A) * F, s=A.shape); A = np.clip(A + dt * (2 * np.exp(-.5 * ((U - mu) / si) ** 2) - 1), 0, 1); m = A.sum(); ms.append(float(m)); cs.append((np.angle((A.sum(0) * an).sum()), np.angle((A.sum(1) * an).sum())))
        if quadros and t % max(1, passos // quadros) == 0: fs.append(A.copy())
        if m < 1e-3: break
    return A, np.array(ms), np.unwrap(np.array(cs), axis=0) * n / 2 / np.pi, fs
def julgar(A, ms, cs, passos, dt):
    """Diz que bicho é: morreu, tomou tudo, ficou parado, anda ou se mexe no lugar."""
    n = len(A); ocup = float((A > .1).mean())
    if ms[-1] < 1e-3 or len(ms) < passos: return dict(tipo="morreu", velocidade=0., estabilidade=0., ocupacao=ocup)
    f = ms[len(ms) // 2:]; est = float(np.exp(-4 * f.std() / (f.mean() + 1e-9))); h = len(cs) // 2; v = float(np.hypot(*(cs[-1] - cs[h])) / max(1, len(cs) - h) / dt)
    # bicho: massa junta, cabendo em meia tela
    w = A / A.sum(); a = np.exp(2j * np.pi * np.arange(n) / n); junto = min(abs((w.sum(0) * a).sum()), abs((w.sum(1) * a).sum())); t = "tomou a tela" if ocup > .5 or junto < .35 else "anda" if v > .05 else "vivo no lugar"
    return dict(tipo=t, velocidade=round(v, 4), estabilidade=round(est, 4), ocupacao=round(ocup, 4), junto=round(float(junto), 3))
def semear(n, R, rng, cheio=.6):
    A = np.zeros((n, n)); s = int(2 * R); q = rng.uniform(0, 1, (s // 3 + 1, s // 3 + 1)); q = np.kron(q, np.ones((3, 3)))[:s, :s]; y, x = np.mgrid[:s, :s] - s / 2 + .5; q = q * (np.hypot(x, y) < R) * cheio * (1 + .6 * x / R); o = n // 2 - s // 2; A[o:o + s, o:o + s] = np.clip(q, 0, 1); return A
def relevo(A, alt, base):
    """Vira peça: altura em cada ponto."""
    return [[round(float(base + alt * v), 3) for v in l] for l in A]
def calcular(e, p):
    n = num(p, "tamanho", 24, 256, 96, True); R = num(e, "raio", 3, 60); mu = num(e, "centro", .01, .9, .15); si = num(e, "largura", .001, .3, .017); dt = 1 / num(e, "ritmo", 1, 100, 10); an = vetor(e.get("aneis", [1]), "aneis"); passos = num(p, "passos", 1, 3000, 300, True); rng = np.random.default_rng(num(p, "semente", 0, None, 0, True))
    if not 1 <= len(an) <= 5 or min(an) < 0 or max(an) <= 0: raise ValueError("'aneis' tem de 1 a 5 forças, e uma delas maior que zero")
    if R * 2 >= n: raise ValueError("o raio não cabe na tela")
    if e.get("comeco") is not None:
        A = arr(e["comeco"], "comeco"); 
        if max(A.shape) > n: raise ValueError("'comeco' é maior que a tela")
        q = np.zeros((n, n)); a, b = (n - A.shape[0]) // 2, (n - A.shape[1]) // 2; q[a:a + A.shape[0], b:b + A.shape[1]] = np.clip(A, 0, 1); A = q
    else: A = semear(n, R, rng)
    A, ms, cs, fs = viver(A, R, mu, si, dt, passos, an, num(p, "quadros", 0, 60, 0, True)); r = julgar(A, ms, cs, passos, dt); o = dict(r, desenho=[[round(float(v), 3) for v in l] for l in A], massa=round(float(ms[-1]), 3), passos_vividos=len(ms))
    if fs: o["quadros"] = [[[round(float(v), 2) for v in l] for l in f] for f in fs]
    if p.get("altura_mm") is not None: o["relevo_mm"] = relevo(A, num(p, "altura_mm", 0, 500), num(p, "base_mm", 0, 100, 1.2))
    return o

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
