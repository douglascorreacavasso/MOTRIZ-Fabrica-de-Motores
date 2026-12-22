"""FLUIDO: lê o CSS e acha as animações que fazem o aparelho redesenhar a tela a cada quadro. Diz o que trocar e, quando a troca é
segura, já entrega o CSS convertido para transform/opacity."""
import re
LAYOUT = {"width", "height", "top", "left", "right", "bottom", "margin", "padding", "font-size", "line-height", "border-width", "inset", "max-height", "max-width", "min-height", "min-width", "flex-basis", "gap", "letter-spacing"}
LEVE = {"transform", "opacity", "translate", "rotate", "scale", "offset-distance"}
FILTRO = {"filter", "backdrop-filter", "-webkit-backdrop-filter", "-webkit-filter"}
CONTROLE = {"animation-timing-function", "animation-composition"}
def _limpar(s): return re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
def _blocos(s):
    """[(cabeçalho, corpo)] do nível de cima; respeita texto entre aspas."""
    out, i, ini, n, cab, asp = [], 0, 0, 0, "", None
    while i < len(s):
        c = s[i]
        if asp:
            if c == "\\": i += 1
            elif c == asp: asp = None
        elif c in "\"'": asp = c
        elif c == "{":
            if n == 0: cab = s[ini:i].strip(); ini = i + 1
            n += 1
        elif c == "}":
            n -= 1
            if n < 0: raise ValueError("CSS com chave fechada a mais")
            if n == 0: out.append((cab, s[ini:i])); ini = i + 1
        elif c == ";" and n == 0: ini = i + 1
        i += 1
    if n: raise ValueError("CSS com chave aberta sem fechar")
    return out
def _decl(c):
    d, par, asp, ini, partes = {}, 0, None, 0, []
    for i, x in enumerate(c):
        if asp: asp = None if x == asp else asp
        elif x in "\"'": asp = x
        elif x == "(": par += 1
        elif x == ")": par -= 1
        elif x == ";" and par == 0: partes.append(c[ini:i]); ini = i + 1
    for q in partes + [c[ini:]]:
        if ":" in q: k, v = q.split(":", 1); d[k.strip().lower()] = v.strip()
    return d
def _peso(k):
    if k in LEVE: return 0
    if k in LAYOUT or k.startswith(("margin-", "padding-")) or re.match(r"border(-\w+)?-width$", k): return 3
    return 2
def _peso_em(k, qs):
    """Filtro de cor (brilho, matiz, contraste) o navegador anima na placa de vídeo, sem repintar. Desfoque e sombra em filtro também não
    repintam, mas a conta do desfoque se repete a cada quadro e pesa em celular fraco."""
    if k not in FILTRO: return _peso(k)
    return 2 if k.endswith("backdrop-filter") or any(re.search(r"blur|drop-shadow|url", q.get(k, "")) for _, q in qs) else 0
def _px(v):
    m = re.fullmatch(r"(-?[\d.]+)(px)?", v.replace("!important", "").strip()); return float(m.group(1)) if m and (m.group(2) or float(m.group(1)) == 0) else None
def _f(x): return f"{x:.4f}".rstrip("0").rstrip(".") or "0"
def _converter(nome, qs, regra, todas):
    """CSS novo quando a troca é segura; senão None."""
    sel, d = regra; props = {k for _, q in qs for k in q} - CONTROLE
    if any("animation-timing-function" in q for _, q in qs) or "," in d.get("animation", ""): return None
    if props <= {"left", "top"}:  # posição em px vira translate
        if d.get("position") not in ("absolute", "relative", "fixed", "sticky") or any(k in d for k in ("transform", "translate", "right", "bottom")): return None
        base = {k: _px(d[k]) if k in d else None for k in props}
        if any(v is None for v in base.values()) or any(set(q) != props or any(_px(v) is None for v in q.values()) for _, q in qs): return None
        if not {"0%", "100%"} <= {x for t, _ in qs for x in t}: return None
        ks = " ".join(f"{', '.join(t)} {{ transform: translate({_f(_px(q['left']) - base['left']) if 'left' in q else 0}px, {_f(_px(q['top']) - base['top']) if 'top' in q else 0}px); }}" for t, q in qs)
        return f"@keyframes {nome} {{ {ks} }}"
    if props == {"box-shadow"} and len({q["box-shadow"] for _, q in qs}) == 2 and d.get("position") in ("absolute", "relative", "fixed", "sticky"):
        # brilho que pulsa: a sombra forte fica pronta numa camada e só a opacidade muda
        if "overflow" in d or "clip-path" in d or "contain" in d: return None  # cortaria a sombra da camada nova
        if "::" in sel or "," in sel or any(sel + p in s for s in todas for p in ("::after", ":after")): return None
        fim = {x: q["box-shadow"] for t, q in qs for x in t}
        if not {"0%", "100%"} <= set(fim) or fim["0%"] == "" : return None
        a = fim["0%"]; b = next(v for v in (q["box-shadow"] for _, q in qs) if v != a); anim = d.get("animation")
        if not anim or a not in ("none",) and a != d.get("box-shadow"): return None
        if a != "none": return None  # duas sombras somadas mudariam a cor
        ks = " ".join(f"{', '.join(t)} {{ opacity: {0 if q['box-shadow'] == a else 1}; }}" for t, q in qs)
        return f"{sel} {{ animation: none; }}\n{sel}::after {{ content: \"\"; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; box-shadow: {b}; animation: {anim}; }}\n@keyframes {nome} {{ {ks} }}"
    return None
def _porque(ps):
    if any(_peso(k) == 3 for k in ps): return "muda tamanho ou posição: o aparelho recalcula a página inteira a cada quadro. Troque por transform: translate ou scale."
    if ps & FILTRO: return "desfoque animado: não repinta, mas a placa de vídeo refaz o desfoque a cada quadro. Em celular fraco, deixe o desfoque parado numa camada e anime só a opacity dela."
    if any("shadow" in k for k in ps): return "sombra ou brilho animado: repinta a cada quadro. Deixe a sombra pronta numa camada ::after e anime só a opacity."
    if any(k.startswith(("background", "color", "fill", "stroke", "border")) for k in ps): return "cor ou fundo animado: repinta a cada quadro. Use duas camadas e anime a opacity da de cima."
    return "não é transform nem opacity: repinta a cada quadro."
def calcular(e, p):
    css = e.get("css")
    if not isinstance(css, str) or not css.strip(): raise ValueError("'css' precisa ser o texto do CSS")
    if len(css) > 3_000_000: raise ValueError("CSS maior que 3 MB")
    kf, regras, fila = {}, [], [_limpar(css)]
    while fila:
        for cab, corpo in _blocos(fila.pop(0)):
            m = re.match(r"@(?:-webkit-|-moz-)?keyframes\s+[\"']?([\w-]+)", cab)
            if m:
                qs = []
                for t, c in _blocos(corpo): qs.append(([{"from": "0%", "to": "100%"}.get(x.strip().lower(), x.strip()) for x in t.split(",")], _decl(c)))
                kf[m.group(1)] = qs
            elif cab.startswith("@") and re.match(r"@(media|supports|layer|container)", cab): fila.append(corpo)
            elif not cab.startswith("@"): regras.append((re.sub(r"\s+", " ", cab), _decl(corpo)))
    todas = [s for s, _ in regras]; achados, novos, leves = [], [], 0
    for nome, qs in kf.items():
        us = [(s, d) for s, d in regras if re.search(rf"(?<![\w-]){re.escape(nome)}(?![\w-])", d.get("animation", "") + " " + d.get("animation-name", ""))]
        props = {k for _, q in qs for k in q} - CONTROLE; pesos = {k: _peso_em(k, qs) for k in props}; ruins = {k for k in props if pesos[k]}
        if not ruins: leves += 1; continue
        novo = _converter(nome, qs, us[0], todas) if len(us) == 1 and todas.count(us[0][0]) == 1 else None
        if novo: novos.append(novo)
        achados.append({"tipo": "animacao", "nome": nome, "onde": [s for s, _ in us], "propriedades": sorted(ruins), "peso": max(pesos[k] for k in ruins) if us else 0, "sem_parar": any("infinite" in d.get("animation", "") + d.get("animation-iteration-count", "") for _, d in us), "por_que": _porque(ruins) if us else "não é usada por nenhuma regra deste CSS", "convertida": bool(novo)})
    for s, d in regras:
        for tr in re.split(r",(?![^(]*\))", d.get("transition", "") + "," + d.get("transition-property", "")):
            k = tr.split()[0].lower() if tr.split() else ""
            if k in ("", "none", "inherit", "initial", "unset") or re.match(r"[\d.]", k): continue
            if k == "all" or _peso(k) == 3: achados.append({"tipo": "transicao", "nome": k, "onde": [s], "propriedades": [k], "peso": 1, "sem_parar": False, "por_que": "'all' anima qualquer coisa que mudar: liste só transform e opacity" if k == "all" else _porque({k}), "convertida": False})
    achados.sort(key=lambda a: (-a["sem_parar"], -a["peso"], a["nome"]))
    return {"pesadas": sum(a["peso"] >= 2 for a in achados), "leves": leves, "sem_parar_pesadas": sum(a["sem_parar"] and a["peso"] >= 2 for a in achados), "achados": achados, "css_novo": "\n".join(novos),
            "aviso": "confira o CSS convertido na tela: no meio do pulso o brilho cresce um pouco diferente. Este motor lê só o CSS: desenho em canvas e animação feita por JavaScript não aparecem aqui. Meça no aparelho com o CADÊNCIA."}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
