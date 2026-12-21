"""Conhecimento de design do MOTRIZ: significado das cores e dos símbolos, regras de contraste e de paleta.
Esse conhecimento fica no grafo (nós 'design:*') e cresce: cada ícone criado reforça as escolhas que deram certo."""
import json, os, colorsys, math
GLIFOS = json.load(open(os.path.join(os.path.dirname(__file__), "glifos.json"), encoding="utf-8"))
# matiz (graus) e o que transmite
CORES = {"ciano-dados": (186, "dados, percepção, precisão"), "azul-tecnologia": (215, "tecnologia, confiança"),
         "violeta-imaginacao": (265, "imaginação, previsão, mistério"), "magenta-criacao": (310, "criatividade, arte"),
         "vermelho-alerta": (355, "alerta, validação, risco"), "laranja-energia": (24, "energia, fabricação, movimento"),
         "ambar-valor": (42, "valor, comércio, atenção"), "verde-vida": (145, "vida, crescimento, evolução"),
         "menta-equilibrio": (165, "equilíbrio, saúde, ok"), "grafite-neutro": (210, "neutro, ferramenta")}
# conceito -> (símbolo, cor preferida)
CONCEITOS = {"percepcao": ("olho", "ciano-dados"), "padroes": ("lupa", "ciano-dados"), "series": ("grafico", "azul-tecnologia"),
    "fisica": ("bola", "laranja-energia"), "movimento": ("figura", "violeta-imaginacao"), "evolucao": ("folha", "verde-vida"),
    "ciencia": ("frasco", "ambar-valor"), "risco": ("balanca", "ambar-valor"), "validacao": ("escudo", "vermelho-alerta"),
    "otimizacao": ("alvo", "ciano-dados"), "memoria": ("livro", "azul-tecnologia"), "texto": ("texto", "magenta-criacao"),
    "audio": ("nota", "magenta-criacao"), "emocao": ("coracao", "vermelho-alerta"), "comercio": ("sacola", "ambar-valor"),
    "material": ("cristal", "laranja-energia"), "previsao": ("lua", "violeta-imaginacao"), "vida": ("celulas", "verde-vida"),
    "robotica": ("mao", "laranja-energia"), "conhecimento": ("rede", "violeta-imaginacao"), "design": ("paleta", "magenta-criacao"),
    "classificacao": ("alvo", "menta-equilibrio"), "energia": ("raio", "laranja-energia"), "tempo": ("relogio", "azul-tecnologia"),
    "geral": ("engrenagem", "grafite-neutro")}
REGRAS = ["traço branco sobre fundo escuro: contraste mínimo 4,5:1", "símbolo dentro de 50% do quadro (zona segura do ícone)",
          "degradê da mesma família de cor, claro no alto-esquerda e escuro embaixo-direita",
          "matiz a pelo menos 25° dos motores que já existem, para não confundir na barra de tarefas",
          "cor de destaque complementar (matiz + 180°) só em detalhes"]
def hsl(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, l, s); return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))
def lum(hx):
    c = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
def contraste(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + .05) / (lb + .05)
def paleta(conceito, matizes_existentes, banco=None):
    """Escolhe matiz perto do significado do conceito e longe dos motores existentes; devolve paleta completa."""
    cor = CONCEITOS.get(conceito, CONCEITOS["geral"])[1]; base = CORES[cor][0]
    # o grafo pode ter aprendido preferência: cor mais usada com sucesso para o conceito
    if banco:
        r = banco.q("""SELECT n2.nome, a.peso FROM nos n1 JOIN arestas a ON a.origem=n1.id JOIN nos n2 ON n2.id=a.destino
                       WHERE n1.tipo='conceito' AND n1.nome=? AND n2.tipo='design:cor' ORDER BY a.peso DESC LIMIT 1""", (conceito,))
        if r and r[0]["nome"] in CORES: cor = r[0]["nome"]; base = CORES[cor][0]
    melhor = None; maior = -1; dist_de = lambda h: min([min(abs(h - m) % 360, 360 - abs(h - m) % 360) for m in matizes_existentes] or [180])
    for d in range(0, 181, 5):
        for h in (base + d, base - d):
            dist = dist_de(h)
            if dist >= 25: melhor = h % 360; break
            if dist - d / 12 > maior: maior, reserva = dist - d / 12, h % 360   # sem espaço livre: o mais afastado possível, perto do significado
        if melhor is not None: break
    if melhor is None: melhor = reserva
    h = base if melhor is None else melhor
    sat = .12 if cor == "grafite-neutro" else .78
    p = {"claro": hsl(h, sat, .62), "escuro": hsl(h, min(sat, .7), .16), "fundo": hsl(h, .35, .06), "painel": hsl(h, .3, .11),
         "destaque": hsl(h + 180, .75, .62), "texto": "#eef2f7", "matiz": round(h), "familia": cor}
    p["contraste_traco"] = round(contraste("#ffffff", p["escuro"]), 2)
    return p
def icone_svg(conceito, pal, tam=512):
    g = GLIFOS.get(CONCEITOS.get(conceito, CONCEITOS["geral"])[0], GLIFOS["engrenagem"]); s = tam
    sc = s * .5 / 24; off = s * .25
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 {s} {s}"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{pal["claro"]}"/><stop offset="1" stop-color="{pal["escuro"]}"/></linearGradient></defs>'
            f'<rect width="{s}" height="{s}" rx="{s*.21:.0f}" fill="url(#g)"/>'
            f'<circle cx="{s/2}" cy="{s/2}" r="{s*.4:.0f}" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="{s*.012:.1f}" stroke-dasharray="{s*.02:.1f} {s*.035:.1f}" stroke-linecap="round"/>'
            f'<circle cx="{s*.8:.0f}" cy="{s*.2:.0f}" r="{s*.035:.0f}" fill="{pal["destaque"]}"/>'
            f'<g transform="translate({off} {off}) scale({sc})" fill="none" stroke="#fff" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round">{g}</g></svg>')
def semear(banco):
    """Base inicial de design no grafo."""
    for k, (h, sig) in CORES.items(): banco.no("design:cor", k, {"matiz": h, "significa": sig})
    for k, (glifo, cor) in CONCEITOS.items():
        c = banco.no("conceito", k); banco.liga(c, banco.no("design:simbolo", glifo), "representado_por")
        banco.liga(c, banco.no("design:cor", cor, None), "combina_com")
    for r in REGRAS: banco.no("design:regra", r)
