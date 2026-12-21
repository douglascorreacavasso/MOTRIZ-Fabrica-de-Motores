# -*- coding: utf-8 -*-
"""LABORATÓRIO ESOTÉRICO · MESA DE SIGILOS E PONTOS RISCADOS. Claude, 06/12/2026 (pedido do doug).
Quatro métodos de desenho, todos por fórmula e sem modelo de terceiros, deterministas (mesma frase + mesma variação = mesmo desenho):
  letras  · letras condensadas (Spare/Carroll): tira as letras repetidas e empilha o traço de cada letra num monograma;
  roda    · roda de letras (variante A–Z da Rosa-Cruz da Golden Dawn): liga as letras, em ordem, sobre um círculo de 26;
  kamea   · quadrado planetário de Agrippa: cada letra vira um número e o traço passa pelas casas na ordem da frase;
  ponto   · estudo de composição de ponto riscado (formas citadas na literatura; NÃO é ponto riscado de verdade).
Há também o COMPARATIVO MEDIDO (unicidade, sensibilidade a uma letra, simplicidade, cruzamentos, quanto a frase vaza no desenho) e a biblioteca por perfil.
Fontes e honestidade: ver padroes_sigilos.py. O Laboratório não mede efeito no mundo; só mede o que se pode medir."""
import hashlib
import math
import random
import time
import secrets
import threading
from functools import wraps
import unicodedata

from . import armazem
from . import padroes_sigilos as P

METODOS = {
    "letras": {"nome": "Letras condensadas (Spare/Carroll)", "resumo": "tira as letras repetidas e junta o traço de cada letra num monograma",
               "vaza": "baixo", "refazer": "difícil de repetir à mão sem anotar a variação"},
    "roda": {"nome": "Roda de letras (Rosa-Cruz, versão A–Z)", "resumo": "liga as letras da frase, em ordem, sobre um círculo de 26 letras",
             "vaza": "alto", "refazer": "fácil: basta o círculo com as letras"},
    "kamea": {"nome": "Quadrado planetário (Agrippa)", "resumo": "cada letra vira um número e o traço passa pelas casas do quadrado do planeta",
              "vaza": "médio", "refazer": "fácil com o quadrado do planeta à mão"},
    "ponto": {"nome": "Estudo de ponto riscado", "resumo": "combina formas da literatura dentro de um círculo; composição, não ritual",
              "vaza": "nenhum", "refazer": "fácil: círculo e formas"},
}
TAM = 200.0


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).upper()) if unicodedata.category(c) != "Mn")


def letras_da_frase(frase):
    return [c for c in sem_acento(frase) if "A" <= c <= "Z"]


def unicas(letras, tirar_vogais=False):
    vistos, out = set(), []
    for c in letras:
        if c in vistos or (tirar_vogais and c in "AEIOU"):
            continue
        vistos.add(c)
        out.append(c)
    return out or list(dict.fromkeys(letras))


def _rng(frase, metodo, semente):
    h = hashlib.sha256(f"{sem_acento(frase)}|{metodo}|{int(semente)}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


def _rot(x, y, ang):
    c, s = math.cos(ang), math.sin(ang)
    return x * c - y * s, x * s + y * c


# ============================================================================ geometria (cada método devolve traços, marcas e fundo no quadrado 200x200)
def g_letras(frase, tirar_vogais=True, semente=1, **_):
    """cada letra que sobra vira o seu traço (fonte de traços), escalado, girado pelo ângulo áureo e centrado: o monograma."""
    ls = unicas(letras_da_frase(frase), tirar_vogais)
    if not ls:
        raise ValueError("Escreva uma frase com letras.")
    rng = _rng(frase, "letras", semente)
    base = rng.uniform(0, 2 * math.pi)
    tracos, passos = [], []
    for i, c in enumerate(ls):
        ang = base + i * 2.39996323                     # ângulo áureo
        tam = 94 - (94 - 36) * i / max(1, len(ls) - 1) + rng.uniform(-2, 2)         # do maior para o menor: as letras ficam encaixadas e dá para ler o desenho
        dx, dy = rng.uniform(-4, 4), rng.uniform(-4, 4)
        for linha in P.TRACOS[c]:
            pts = []
            for (x, y) in linha:
                px, py = _rot((x - .5) * tam, (y - .5) * tam, ang)
                pts.append([round(100 + px + dx, 2), round(100 + py + dy, 2)])
            tracos.append({"pts": pts, "letra": c})
        passos.append(f"{c}: traço girado {round(math.degrees(ang) % 360)}°")
    return {"tracos": tracos, "marcas": [], "fundo": [{"tipo": "circulo", "cx": 100, "cy": 100, "r": 96, "fraco": True}], "letras_que_ficam": ls, "passos": passos,
            "numeros": None, "fino": True}


def g_roda(frase, tirar_vogais=True, **_):
    ls = unicas(letras_da_frase(frase), tirar_vogais)
    if not ls:
        raise ValueError("Escreva uma frase com letras.")
    R = 78.0

    def pos(c, r=R):
        a = -math.pi / 2 + (ord(c) - 65) / 26 * 2 * math.pi
        return [round(100 + r * math.cos(a), 2), round(100 + r * math.sin(a), 2)]
    pts = [pos(c) for c in ls]
    fundo = [{"tipo": "circulo", "cx": 100, "cy": 100, "r": R, "fraco": True}]
    for k in range(26):
        c = chr(65 + k)
        x, y = pos(c, R + 13)
        fundo.append({"tipo": "texto", "x": x, "y": y, "t": c, "forte": c in ls})
    marcas = [{"tipo": "inicio", "x": pts[0][0], "y": pts[0][1]}]
    if len(pts) > 1:
        marcas.append({"tipo": "fim", "x": pts[-1][0], "y": pts[-1][1], "de": pts[-2]})
    return {"tracos": [{"pts": pts}] if len(pts) > 1 else [], "marcas": marcas, "fundo": fundo, "letras_que_ficam": ls, "numeros": None,
            "passos": [f"{c} fica a {round((ord(c) - 65) / 26 * 360)}° do topo" for c in ls]}


def valor_da_letra(c, n2):
    """A=1 … Z=26; se o quadrado tem menos casas que isso (Saturno 9, Júpiter 16), a conta dá a volta (mod n²). Regra moderna e simples; não vem de Agrippa."""
    return (ord(c) - 65) % n2 + 1


def g_kamea(frase, planeta="lua", tirar_vogais=False, repetidas=False, **_):
    pl = next((p for p in P.PLANETAS if p["id"] == planeta), None)
    if pl is None:
        raise ValueError("Planeta desconhecido.")
    q = P.QUADRADOS[planeta]
    n = pl["ordem"]
    pos = {q[i][j]: (j, i) for i in range(n) for j in range(n)}
    base = letras_da_frase(frase)
    ls = base if repetidas else unicas(base, tirar_vogais)
    if not ls:
        raise ValueError("Escreva uma frase com letras.")
    lado = 168.0 / n
    x0 = y0 = (TAM - lado * n) / 2

    def centro(v):
        j, i = pos[v]
        return [round(x0 + (j + .5) * lado, 2), round(y0 + (i + .5) * lado, 2)]
    nums = [valor_da_letra(c, n * n) for c in ls]
    pts = []
    for v in nums:
        p = centro(v)
        if not pts or pts[-1] != p:
            pts.append(p)
    fundo = [{"tipo": "grade", "x": x0, "y": y0, "lado": lado, "n": n}]
    for i in range(n):
        for j in range(n):
            fundo.append({"tipo": "texto", "x": round(x0 + (j + .5) * lado, 2), "y": round(y0 + (i + .5) * lado, 2), "t": str(q[i][j]), "fraco": True, "pequeno": True})
    marcas = [{"tipo": "inicio", "x": pts[0][0], "y": pts[0][1]}]
    if len(pts) > 1:
        marcas.append({"tipo": "fim", "x": pts[-1][0], "y": pts[-1][1], "de": pts[-2]})
    return {"tracos": [{"pts": pts}] if len(pts) > 1 else [], "marcas": marcas, "fundo": fundo, "letras_que_ficam": ls, "numeros": nums,
            "passos": [f"{c} → {v}" for c, v in zip(ls, nums)], "planeta": pl}


# ---------------------------------------------------------------------------- elementos do ponto riscado (formas em [-1,1])
def _arc(cx, cy, r, a0, a1, n=24):
    return [[cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))] for k in range(n + 1)]


def _forma(id_):
    """lista de linhas (cada uma: lista de pontos) e círculos [(cx, cy, r)]"""
    L, C = [], []
    if id_ == "circulo":
        C.append((0, 0, 1))
    elif id_ == "cruz":
        L += [[[0, -1], [0, 1]], [[-1, 0], [1, 0]]]
    elif id_ == "seta":
        L += [[[-1, 0], [1, 0]], [[.55, -.38], [1, 0], [.55, .38]], [[-1, 0], [-.8, -.25]], [[-1, 0], [-.8, .25]]]
    elif id_ == "flecha_arco":
        L += [_arc(-.35, 0, 1, -62, 62), [[-.35 + math.cos(math.radians(-62)), math.sin(math.radians(-62))], [-.35 + math.cos(math.radians(62)), math.sin(math.radians(62))]],
              [[-.6, 0], [1, 0]], [[.65, -.3], [1, 0], [.65, .3]]]
    elif id_ == "estrela5":
        L.append([[math.cos(math.radians(-90 + 144 * k)), math.sin(math.radians(-90 + 144 * k))] for k in range(6)])
    elif id_ == "estrela6":
        L += [[[math.cos(math.radians(-90 + 120 * k)), math.sin(math.radians(-90 + 120 * k))] for k in range(4)],
              [[math.cos(math.radians(90 + 120 * k)), math.sin(math.radians(90 + 120 * k))] for k in range(4)]]
    elif id_ == "ancora":
        C.append((0, -.8, .2))
        L += [[[0, -.6], [0, .9]], [[-.45, -.35], [.45, -.35]], _arc(0, .25, .75, 20, 160)]
        L += [[[-.7, .6], [-.72, .35]], [[.7, .6], [.72, .35]]]
    elif id_ == "ondas":
        for k in (-.6, 0, .6):
            L.append([[x / 10, k + .18 * math.sin(x / 10 * math.pi * 2)] for x in range(-10, 11)])
    elif id_ == "lua":
        L.append(_arc(0, 0, 1, 50, 310) + _arc(.5, 0, .783, 280.3, 79.7))
    elif id_ == "coracao":
        pts = []
        for k in range(0, 65):
            t = math.pi * 2 * k / 64
            pts.append([.058 * 16 * math.sin(t) ** 3 * 1.0, -.058 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + .0])
        L.append([[x * 1.0, y * 1.0] for x, y in pts])
    elif id_ == "machado":
        L += [[[0, -1], [0, 1]], [[0, -.85], [.8, -.95], [.8, -.1], [0, -.3]]]
        L.append([[0, -.85], [-.8, -.95], [-.8, -.1], [0, -.3]])
    elif id_ == "espadim":
        L += [[[0, -1], [.12, -.8], [.12, .35], [-.12, .35], [-.12, -.8], [0, -1]], [[-.5, .35], [.5, .35]], [[0, .35], [0, .85]]]
        C.append((0, .95, .1))
    elif id_ == "triangulo":
        L.append([[math.cos(math.radians(-90 + 120 * k)), math.sin(math.radians(-90 + 120 * k))] for k in range(4)])
    elif id_ == "tridente":
        L += [[[0, -1], [0, 1]], [[-.6, -.95], [-.6, -.25], [0, .1], [.6, -.25], [.6, -.95]]]
    elif id_ == "raio":
        L.append([[.3, -1], [-.45, .1], [.05, .1], [-.3, 1], [.5, -.2], [0, -.2], [.3, -1]])
    elif id_ == "folha":
        L += [[[0, 1], [-.55, .2], [-.55, -.35], [0, -1], [.55, -.35], [.55, .2], [0, 1]], [[0, 1], [0, -.7]]]
    elif id_ == "sol":
        C.append((0, 0, .4))
        for k in range(12):
            a = math.radians(30 * k)
            L.append([[.6 * math.cos(a), .6 * math.sin(a)], [1 * math.cos(a), 1 * math.sin(a)]])
    elif id_ == "espiral":
        L.append([[(.04 * t) * math.cos(t * .5), (.04 * t) * math.sin(t * .5)] for t in range(0, 50)])
    else:
        raise ValueError("Elemento desconhecido: " + str(id_))
    return L, C


def g_ponto(frase, linha="basico", elementos=None, semente=1, **_):
    lin = next((x for x in P.LINHAS if x["id"] == linha), None)
    if lin is None:
        raise ValueError("Linha desconhecida.")
    els = [e for e in (elementos or lin["elementos"]) if e in P.ELEMENTOS and e != "circulo"][:6]
    if not els:
        raise ValueError("Escolha ao menos um elemento.")
    rng = _rng(frase or lin["id"], "ponto:" + lin["id"], semente)
    tracos, passos, circ = [], [], []
    fundo = [{"tipo": "circulo", "cx": 100, "cy": 100, "r": 94}, {"tipo": "circulo", "cx": 100, "cy": 100, "r": 88, "fraco": True}]

    def colocar(id_, cx, cy, tam, ang):
        L, C = _forma(id_)
        for linha_ in L:
            pts = []
            for (x, y) in linha_:
                px, py = _rot(x * tam, y * tam, ang)
                pts.append([round(cx + px, 2), round(cy + py, 2)])
            tracos.append({"pts": pts, "elemento": id_})
        for (x, y, r) in C:
            px, py = _rot(x * tam, y * tam, ang)
            circ.append({"tipo": "circulo", "cx": round(cx + px, 2), "cy": round(cy + py, 2), "r": round(r * tam, 2), "elemento": id_})
    centro, resto = els[0], els[1:]
    colocar(centro, 100, 100, 30, rng.choice([0, math.pi / 2, math.pi, -math.pi / 2]) if centro in ("seta", "flecha_arco", "machado", "espadim", "tridente", "raio", "folha") else 0)
    passos.append(f"no centro: {P.ELEMENTOS[centro]['nome']}")
    off = rng.uniform(0, 2 * math.pi)
    for k, e in enumerate(resto):
        a = off + 2 * math.pi * k / max(1, len(resto))
        colocar(e, 100 + 58 * math.cos(a), 100 + 58 * math.sin(a), 17, a + math.pi / 2 if e in ("seta", "flecha_arco", "machado", "espadim", "tridente", "raio") else 0)
        passos.append(f"ao redor, a {round(math.degrees(a) % 360)}°: {P.ELEMENTOS[e]['nome']}")
    fundo += circ
    return {"tracos": tracos, "marcas": [], "fundo": fundo, "letras_que_ficam": [], "numeros": None, "passos": passos, "linha": lin,
            "leituras": [{"id": e, "nome": P.ELEMENTOS[e]["nome"], "leitura": P.ELEMENTOS[e]["leitura"]} for e in els]}


GERADORES = {"letras": g_letras, "roda": g_roda, "kamea": g_kamea, "ponto": g_ponto}


# ============================================================================ SVG
def svg_de(g, claro=False, tam=360, legenda=None):
    """claro=True: preto no branco, para imprimir; senão, tons pastel no fundo escuro do programa (conforto visual)."""
    fundo_pg = "#ffffff" if claro else "none"
    tinta = "#111111" if claro else "#cfe0f2"
    fraco = "#b8b8b8" if claro else "#5c6b7a"
    ini, fim = ("#1a7f4b", "#b3261e") if claro else ("#a9d6bd", "#e5b3b3")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TAM:.0f} {TAM:.0f}" width="{tam}" height="{tam}" role="img" aria-label="sigilo">']
    if claro:
        out.append(f'<rect width="{TAM:.0f}" height="{TAM:.0f}" fill="{fundo_pg}"/>')
    for f in g["fundo"]:
        cor = fraco if f.get("fraco") else tinta
        if f["tipo"] == "circulo":
            out.append(f'<circle cx="{f["cx"]}" cy="{f["cy"]}" r="{f["r"]}" fill="none" stroke="{cor}" stroke-width="{1 if f.get("fraco") else 2}"/>')
        elif f["tipo"] == "texto":
            cor_t = tinta if f.get("forte") else fraco
            out.append(f'<text x="{f["x"]}" y="{f["y"]}" font-size="{6 if f.get("pequeno") else 9}" text-anchor="middle" dominant-baseline="central" fill="{cor_t}" font-family="Arial">{f["t"]}</text>')
        elif f["tipo"] == "grade":
            n, lado, x, y = f["n"], f["lado"], f["x"], f["y"]
            out.append(f'<rect x="{x}" y="{y}" width="{lado * n:.2f}" height="{lado * n:.2f}" fill="none" stroke="{fraco}" stroke-width="1"/>')
            for k in range(1, n):
                out.append(f'<line x1="{x + k * lado:.2f}" y1="{y}" x2="{x + k * lado:.2f}" y2="{y + lado * n:.2f}" stroke="{fraco}" stroke-width=".5"/>'
                           f'<line x1="{x}" y1="{y + k * lado:.2f}" x2="{x + lado * n:.2f}" y2="{y + k * lado:.2f}" stroke="{fraco}" stroke-width=".5"/>')
    for t in g["tracos"]:
        out.append('<polyline fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" points="%s"/>' % (tinta, "1.5" if g.get("fino") else "2.2", " ".join(f"{x},{y}" for x, y in t["pts"])))
    for m in g["marcas"]:
        if m["tipo"] == "inicio":
            out.append(f'<circle cx="{m["x"]}" cy="{m["y"]}" r="5" fill="none" stroke="{ini}" stroke-width="2"/>')
        else:
            dx, dy = m["x"] - m["de"][0], m["y"] - m["de"][1]
            n = math.hypot(dx, dy) or 1
            nx, ny = -dy / n * 6, dx / n * 6
            out.append(f'<line x1="{m["x"] - nx:.1f}" y1="{m["y"] - ny:.1f}" x2="{m["x"] + nx:.1f}" y2="{m["y"] + ny:.1f}" stroke="{fim}" stroke-width="2.5"/>')
    if legenda:
        out.append(f'<text x="100" y="196" font-size="7" text-anchor="middle" fill="{fraco}" font-family="Arial">{legenda}</text>')
    out.append("</svg>")
    return "".join(out)


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def gerar(d):
    """ação 'sig_gerar': d = {frase, metodo, tirar_vogais, semente, planeta, linha, elementos, claro, tam}"""
    metodo = str(d.get("metodo", "roda"))
    if metodo not in GERADORES:
        raise ValueError("Método desconhecido: " + metodo[:20])
    if not isinstance(d.get("frase", ""), str):
        raise ValueError("A frase é um texto.")
    frase = str(d.get("frase", ""))[:200]
    semente = d.get("semente", 1)
    if isinstance(semente, bool) or not isinstance(semente, int) or not 0 <= semente <= 9999:
        raise ValueError("A variação é um número de 0 a 9999.")
    if metodo != "ponto" and not letras_da_frase(frase):
        raise ValueError("Escreva uma frase com letras.")
    opts = {"frase": frase, "semente": semente, "tirar_vogais": bool(d.get("tirar_vogais", metodo in ("roda", "letras"))), "planeta": str(d.get("planeta", "lua")),
            "linha": str(d.get("linha", "basico")), "elementos": d.get("elementos") if isinstance(d.get("elementos"), list) else None, "repetidas": bool(d.get("repetidas"))}
    if opts["elementos"] is not None:
        opts["elementos"] = [str(e) for e in opts["elementos"]][:8]
    g = GERADORES[metodo](**opts)
    tam = int(d.get("tam") or 360)
    tam = max(80, min(900, tam))
    claro = bool(d.get("claro"))
    return {"metodo": metodo, "metodo_nome": METODOS[metodo]["nome"], "svg": svg_de(g, claro, tam), "letras_que_ficam": g["letras_que_ficam"], "numeros": g["numeros"],
            "passos": g["passos"], "planeta": g.get("planeta"), "linha": g.get("linha"), "leituras": g.get("leituras"), "semente": semente,
            "assinatura": assinatura(g), "aviso": P.AVISO_PONTO if metodo == "ponto" else P.AVISO_SIGILO}


def assinatura(g):
    """impressão digital curta do desenho (para o comparativo e para conferir que o mesmo pedido dá o mesmo desenho)"""
    txt = "|".join(",".join(f"{x:.1f}:{y:.1f}" for x, y in t["pts"]) for t in g["tracos"])
    txt += "#" + ";".join(f"{f['cx']:.1f}:{f['cy']:.1f}:{f['r']:.1f}" for f in g["fundo"] if f.get("tipo") == "circulo" and f.get("elemento"))
    return hashlib.sha256(txt.encode("utf-8")).hexdigest()[:12]


# ============================================================================ galeria: todas as finalidades prontas, em três métodos + ponto
def galeria(tam=150):
    out = []
    for f in P.FINALIDADES:
        item = {"id": f["id"], "nome": f["nome"], "frase": f["frase"], "planeta": f["planeta"], "linha": f["linha"], "desenhos": {}}
        for m, extra in (("letras", {}), ("roda", {}), ("kamea", {"planeta": f["planeta"]}), ("ponto", {"linha": f["linha"]})):
            r = gerar(dict({"frase": f["frase"], "metodo": m, "tam": tam}, **extra))
            item["desenhos"][m] = r["svg"]
        out.append(item)
    return out


# ============================================================================ comparativo MEDIDO
def _amostra(g, n=64):
    """reamostra todos os traços juntos em n pontos por comprimento (para comparar desenhos)"""
    segs = []
    for t in g["tracos"]:
        for a, b in zip(t["pts"], t["pts"][1:]):
            segs.append((a, b, math.dist(a, b)))
    total = sum(s[2] for s in segs) or 1.0
    pts = []
    for k in range(n):
        alvo = total * k / n
        acc = 0.0
        for a, b, L in segs:
            if acc + L >= alvo and L > 0:
                u = (alvo - acc) / L
                pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
                break
            acc += L
        else:
            pts.append(tuple(segs[-1][1]) if segs else (100.0, 100.0))
    return pts


def _cruzamentos(g):
    segs = [(a, b) for t in g["tracos"] for a, b in zip(t["pts"], t["pts"][1:])]

    def ccw(a, b, c):
        return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
    n = 0
    for i in range(len(segs)):
        for j in range(i + 2, len(segs)):
            (a, b), (c, d) = segs[i], segs[j]
            if (a == c or a == d or b == c or b == d):
                continue
            if ccw(a, c, d) * ccw(b, c, d) < 0 and ccw(a, b, c) * ccw(a, b, d) < 0:
                n += 1
    return n


def _comprimento(g):
    return sum(math.dist(a, b) for t in g["tracos"] for a, b in zip(t["pts"], t["pts"][1:]))


def _troca_uma_letra(frase):
    """troca a última CONSONANTE da frase por outra consoante (trocar uma vogal não mexeria em métodos que tiram vogais)"""
    cons = "BCDFGHJKLMNPQRSTVWXYZ"
    ls = list(frase)
    for i in range(len(ls) - 1, -1, -1):
        c = sem_acento(ls[i])
        if c and c in cons:
            ls[i] = cons[(cons.index(c) + 3) % len(cons)].lower()
            break
    return "".join(ls)


_CACHE = {}


def comparar():
    """mede os três métodos de letra nas 16 finalidades prontas (o ponto riscado não entra: é composição temática, não codifica a frase)."""
    if "cmp" in _CACHE:
        return _CACHE["cmp"]
    linhas = []
    for m in ("letras", "roda", "kamea"):
        assin, sens, nseg, cruz, comp = set(), [], [], [], []
        for f in P.FINALIDADES:
            kw = {"planeta": f["planeta"]} if m == "kamea" else {}
            g = GERADORES[m](f["frase"], semente=1, **kw)
            g2 = GERADORES[m](_troca_uma_letra(f["frase"]), semente=1, **kw)
            assin.add(assinatura(g))
            a, b = _amostra(g), _amostra(g2)
            sens.append(sum(math.dist(p, q) for p, q in zip(a, b)) / len(a) / TAM)
            nseg.append(sum(len(t["pts"]) - 1 for t in g["tracos"]))
            cruz.append(_cruzamentos(g))
            comp.append(_comprimento(g) / TAM)
        n = len(P.FINALIDADES)
        linhas.append({"metodo": m, "nome": METODOS[m]["nome"], "unicidade": round(len(assin) / n, 3), "sensibilidade": round(sum(sens) / n, 4),
                       "segmentos": round(sum(nseg) / n, 1), "cruzamentos": round(sum(cruz) / n, 1), "comprimento": round(sum(comp) / n, 2),
                       "vaza": METODOS[m]["vaza"], "refazer": METODOS[m]["refazer"]})
    melhor = {"unicidade": max(linhas, key=lambda x: x["unicidade"])["metodo"], "sensibilidade": max(linhas, key=lambda x: x["sensibilidade"])["metodo"],
              "simplicidade": min(linhas, key=lambda x: (x["segmentos"], x["cruzamentos"]))["metodo"]}
    leitura = ("O ponto riscado fica fora da conta porque não nasce da frase (a frase só escolhe a linha). Mediu-se nas 16 frases prontas. UNICIDADE: quantos desenhos diferentes saíram (1,0 = nenhum igual). SENSIBILIDADE: quanto o desenho muda quando se troca uma letra "
               "da frase (maior = dois pedidos parecidos não viram o mesmo desenho). SIMPLICIDADE: menos segmentos e menos cruzamentos = mais fácil de traçar à mão. "
               "VAZAMENTO: o quanto a frase dá para ser lida de volta no desenho. Não existe 'o melhor' em tudo: o que o Laboratório mede é desenho, nunca efeito no mundo.")
    out = {"metodos": linhas, "melhor_em": melhor, "leitura": leitura, "n_frases": len(P.FINALIDADES)}
    _CACHE["cmp"] = out
    return out


# ============================================================================ biblioteca por perfil
def _sincronizado(fn):
    @wraps(fn)
    def wrapper(self,*a,**kw):
        with self._trava: return fn(self,*a,**kw)
    return wrapper

class Biblioteca:
    def __init__(self, pasta_dados, perfil_ok):
        self.arq = f"{pasta_dados}/sigilos_biblioteca.json"
        self.perfil_ok = perfil_ok
        self._trava = armazem._TRAVA

    def _ler(self):
        return armazem.ler(self.arq, {"itens": []})["itens"]

    @staticmethod
    def _publico(i):
        if not i.get('esconder_frase'): return i
        return dict(i, nome='Sigilo privado', pedido=dict(i['pedido'], frase='(escondida)'))

    @_sincronizado
    def listar(self, perfil):
        return [self._publico(i) for i in self._ler() if i["perfil"] == perfil and not i.get("arquivado")]

    @_sincronizado
    def salvar(self, perfil, d):
        perfil = self.perfil_ok(perfil)
        r = gerar(dict(d, tam=200))
        nome = str(d.get("nome") or "").strip()[:60] or f"{METODOS[r['metodo']]['nome']} · {str(d.get('frase', ''))[:30]}"
        itens = self._ler()
        if sum(1 for i in itens if i["perfil"] == perfil and not i.get("arquivado")) >= 300:
            raise ValueError("A biblioteca está cheia (300 itens). Arquive alguns.")
        item = {"id": "sg" + secrets.token_hex(16), "perfil": perfil, "nome": nome, "criado": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "pedido": {k: d[k] for k in ("frase", "metodo", "tirar_vogais", "semente", "planeta", "linha", "elementos", "repetidas") if d.get(k) is not None}, "assinatura": r["assinatura"],
                "esconder_frase": bool(d.get("esconder_frase"))}
        itens.append(item)
        armazem.gravar(self.arq, {"itens": itens})
        return {"item": self._publico(item), "svg": r["svg"]}

    @_sincronizado
    def ver(self, perfil, id_):
        it = next((i for i in self._ler() if i["perfil"] == perfil and not i.get("arquivado") and i["id"] == id_), None)
        if it is None:
            raise ValueError("Item não encontrado.")
        r = gerar(dict(it["pedido"], tam=360))
        r["item"] = it
        if it.get("esconder_frase"):
            r["pedido_escondido"] = True
            r["item"] = self._publico(it)
            for k in ("letras_que_ficam", "numeros", "passos", "leituras"): r[k] = [] if k != "letras_que_ficam" else ""
        return r

    @_sincronizado
    def arquivar(self, perfil, id_):
        perfil = self.perfil_ok(perfil)
        itens = self._ler()
        achou = False
        for i in itens:
            if i["id"] == id_ and i["perfil"] == perfil and not i.get("arquivado"):
                i["arquivado"] = True
                achou = True
        if achou:
            armazem.gravar(self.arq, {"itens": itens})
        return achou
