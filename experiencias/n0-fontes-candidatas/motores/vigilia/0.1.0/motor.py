"""VIGÍLIA: Percebe quando uma série de leituras mudou de vez e aponta as leituras estranhas."""
import math, random
from p_util import num, vetor, lista
class Adwin:
    """Janela que cresce enquanto o mundo é o mesmo e se corta quando a média muda. Guarda a história em baldes de tamanho 1, 2, 4…"""
    def __init__(s, delta=.002, M=5): s.d = delta; s.M = M; s.b = []; s.t = 0
    def tam(s): return sum(n for n, _, _ in s.b)
    def media(s): n = s.tam(); return sum(x for _, x, _ in s.b) / n if n else 0.
    def por(s, x):
        s.b.append((1, x, 0.)); s.t += 1; k = 1; mudou = False
        while True:
            ix = [i for i, q in enumerate(s.b) if q[0] == k]
            if len(ix) <= s.M: break
            (n1, a, v1), (n2, c, v2) = s.b[ix[0]], s.b[ix[1]]; s.b[ix[0]:ix[1] + 1] = [(n1 + n2, a + c, v1 + v2 + n1 * n2 / (n1 + n2) * (a / n1 - c / n2) ** 2)]; k *= 2
        while s.tam() >= 10:
            n = s.tam(); tot = sum(q[1] for q in s.b); m = tot / n; var = sum(q[2] + q[0] * (q[1] / q[0] - m) ** 2 for q in s.b) / n; n0 = s0 = 0; cortar = False
            for q in s.b[:-1]:
                n0 += q[0]; s0 += q[1]; n1 = n - n0
                if n0 < 5 or n1 < 5: continue
                dl = math.log(2 * math.log(n) / s.d); mm = 1 / (1 / n0 + 1 / n1); eps = math.sqrt(2 / mm * var * dl) + 2 / 3 / mm * dl * s.esc
                if abs(s0 / n0 - (tot - s0) / n1) > eps: cortar = True; break
            if not cortar: break
            s.b.pop(0); mudou = True
        return mudou
    esc = 1.
class Arvores:
    """Half-Space Trees: divide o espaço ao acaso e desconfia de quem cai onde quase ninguém caiu."""
    def __init__(s, d, sem=0, n=20, h=7, jan=64):
        r = random.Random(sem); s.h = h; s.jan = jan; s.c = 0; s.pronto = False; s.A = []
        for _ in range(n):
            def faz(lo, hi, k):
                if k == h: return None
                q = r.randrange(d); m = lo[q] + (hi[q] - lo[q]) * (.35 + .3 * r.random()); a = hi[:]; a[q] = m; b = lo[:]; b[q] = m; return [q, m, faz(lo, a, k + 1), faz(b, hi, k + 1)]
            s.A.append((faz([-.15] * d, [1.15] * d, 0), {}, {}))
    def caminho(s, no, x):
        k = 1
        while True:
            yield k, no
            if no is None: return
            dir_ = x[no[0]] >= no[1]; k = 2 * k + dir_; no = no[3 if dir_ else 2]
    def nota(s, x):
        if not s.pronto: return 0.
        t = 0
        for no, ref, _ in s.A:
            for prof, (k, _n) in enumerate(s.caminho(no, x)):
                m = ref.get(k, 0); v = m * 2 ** prof
                if m < .1 * s.jan: break
            t += v
        return 1 - min(1, t / (len(s.A) * s.jan * 2 ** s.h)) if t else 1.
    def aprender(s, x):
        for no, _, novo in s.A:
            for k, _n in s.caminho(no, x): novo[k] = novo.get(k, 0) + 1
        s.c += 1
        if s.c == s.jan: s.c = 0; s.pronto = True; s.A = [(a, n, {}) for a, _, n in s.A]
def vigiar(X, delta=.002, sem=0, jan=64, corte=6.):
    """Anda linha por linha: só usa o passado. Escala tirada do começo, robusta a valor estragado."""
    d = len(X[0]); ini = min(len(X), jan); esc = []
    for j in range(d): c = sorted(x[j] for x in X[:ini]); a, m, b = c[ini // 4], c[ini // 2], c[(3 * ini) // 4]; esc.append((m, max((b - a) * .7413, 1e-9 * (abs(m) + 1), 1e-12)))
    ad = [Adwin(delta) for _ in range(d)]; arv = Arvores(d, sem, jan=jan); mud = []; est = []; notas = []; hist = []
    for i, x in enumerate(X):
        z = [(v - m) / s for v, (m, s) in zip(x, esc)]; u = [min(1.1, max(-.1, .5 + q / 12)) for q in z]; n = arv.nota(u); ref = hist[-jan:]; far = 0.
        if len(ref) >= 20:
            for j in range(d):
                c = sorted(h[j] for h in ref); q = len(c); med = c[q // 2]; lar = max((c[3 * q // 4] - c[q // 4]) * .7413, .05); far = max(far, abs(z[j] - med) / lar)
        notas.append(n); fora = i >= jan and far > corte or n > .995 and i >= 2 * jan and far > corte / 2
        if fora: est.append((i, n, far))
        ch = [j for j in range(d) if ad[j].por(min(10., max(-10., z[j])))]
        if ch and not (mud and i - mud[-1]["linha"] < 10 and mud[-1]["colunas"] == ch): mud.append({"linha": i, "colunas": ch, "media_nova": [round(ad[j].media() * esc[j][1] + esc[j][0], 6) for j in ch]})
        hist.append(z); arv.aprender(u)
    return mud, est, ad, esc, notas
def calcular(e, p):
    d = lista(e, "leituras", 30, 20000); X = [vetor(x if isinstance(x, list) else [x], "leituras") for x in d]
    if len({len(x) for x in X}) != 1 or len(X[0]) > 20: raise ValueError("todas as leituras precisam ter o mesmo número de colunas, até 20")
    mud, est, ad, esc, _ = vigiar(X, num(p, "risco_de_alarme_falso", 1e-9, .5, .002), num(p, "semente", 0, None, 0, True), corte=num(p, "distancia_do_normal", 2, 50, 6.))
    return {"mudou": bool(mud), "mudancas": mud[:200], "estranhas": [{"linha": i, "estranheza": round(n, 4), "distancia_do_normal": round(f, 2)} for i, n, f in est[:500]], "quantas_estranhas": len(est), "media_de_agora": [round(a.media() * s + m, 6) for a, (m, s) in zip(ad, esc)], "leituras_que_valem_agora": [a.tam() for a in ad]}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
