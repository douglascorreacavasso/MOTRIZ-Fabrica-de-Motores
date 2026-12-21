# -*- coding: utf-8 -*-
"""(17/11, aval do doug nos sites 1 a 6) REVISÃO DA ANÁLISE antes de gerar o site. Erros que ele apontou:

  1. "Botão enorme redondo/oval no meio do site, ocupando 70%": era uma ESFERA achada sozinha com raio absurdo
     (r = 0,55 da largura). Esfera de verdade é um disco que cabe na imagem e não engole textos e fotos.
  2. "Nenhum botão funciona": os links do menu (Home, Features, Pricing...), os botões com chamada (Get Started, Send,
     Load More, Shop Now...) ficavam como texto. Os campos de formulário (Your Name, E-mail, Password...) também.
  3. Raio e vento que não existem na imagem: agora só quando a pessoa marca (gerador.py).

Regras (sem modelo de fora; só a geometria e o texto que o próprio CIS leu):
  - esfera achada sozinha (não marcada) some se: cobre mais de 5% da imagem, ou o raio passa de 18% da largura, ou o
    disco sai da imagem mais que 15% do raio, ou tem 3 ou mais textos dentro;
  - texto com palavra de chamada (pt/en) vira botão; texto de campo (nome, e-mail, senha...) vira campo;
  - linha de menu no topo (3 ou mais palavras curtas na mesma linha) vira um botão por palavra;
  - tudo que muda fica anotado em el["revisao"] e nos avisos (dá para desfazer no editor).
"""
CONTROLES_AUTOMATICOS = False      # (17/11) deslizante/chave automáticos ainda erram; o caminho é marcar uma vez e o CIS aprender
import difflib
import re

CHAMADA = ["get started", "start", "sign up", "sign in", "log in", "login", "register", "subscribe", "send", "submit", "buy",
           "shop now", "shop", "add to cart", "learn more", "read more", "view all", "see all", "load more", "contact us",
           "book now", "download", "try", "join", "explore", "watch demo", "create account", "order", "checkout", "continue",
           "comprar", "enviar", "entrar", "cadastrar", "cadastre", "inscrever", "inscreva", "assinar", "saiba mais", "ver todos",
           "ver mais", "carregar mais", "começar", "comece", "entendi", "iniciar", "explorar", "fazer nova", "como jogar", "reservar", "baixar", "fale conosco", "contato", "acessar",
           "criar conta", "todos os posts", "ver tudo", "jogar", "play", "next", "próximo", "voltar", "back", "ok", "confirmar"]
CAMPO = ["your name", "name", "full name", "email", "e-mail", "email address", "password", "senha", "nome", "telefone", "phone",
         "message", "mensagem", "subject", "assunto", "search", "buscar", "pesquisar", "address", "endereço", "username",
         "usuário", "seu nome", "seu e-mail", "cpf", "cep", "cidade", "city", "company", "empresa", "date", "data"]
MENU = ["home", "início", "inicio", "about", "sobre", "features", "pricing", "preços", "blog", "contact", "contato", "shop",
        "loja", "gallery", "galeria", "collections", "categories", "categorias", "faq", "support", "suporte", "services",
        "serviços", "portfolio", "news", "notícias", "docs", "team", "equipe", "products", "produtos", "work", "journal"]


def _cx_txt(q):
    return q.get("caixa_texto") or q["caixa"]


LIGACAO = {"por", "ou", "do", "da", "de", "dos", "das", "no", "na", "em", "com", "para", "um", "uma", "the", "of", "or", "by", "for", "to",
           "and", "in", "with", "your", "seu", "sua", "os", "as"}

def _fixo(e):
    """(17/11, doug) marcado à mão ou FIXADO (🔒): a revisão e a identificação não mexem."""
    return bool(e.get("manual") or e.get("travado") or e.get("fixado"))


def _norm(t):
    return re.sub(r"[^a-zà-ú0-9 \-]", "", str(t or "").lower()).strip()


def _dentro(px, py, c):
    return c[0] <= px <= c[0] + c[2] and c[1] <= py <= c[1] + c[3]


def _parecido(t, c):
    """mesma chamada lida com 1 letra trocada pelo OCR ("Gat Started" = "get started")."""
    return len(t) >= 4 and abs(len(t) - len(c)) <= 2 and difflib.SequenceMatcher(None, t, c).ratio() >= 0.84


CAMPO_EXTRA = ["first name", "last name", "nome completo", "sobrenome", "email address", "endereço de e-mail"]


def _parece_campo(t):
    """(24/11, item 2: "FullNeme", "Ô Password", "Your email address") rótulo de campo lido torto: tira o ícone lido como
    letra solta no começo e o "your/seu/sua"; aceita 1 letra trocada pelo leitor (comparando sem espaço)."""
    if any(t == c or t.startswith(c + " ") for c in CAMPO):
        return True
    if not FORMA_23NOV.get("campo2"):
        return False
    p = t.split()
    while p and (len(p[0]) == 1 or p[0] in ("your", "seu", "sua", "o", "a")):
        p = p[1:]
    t2 = " ".join(p)
    if not t2 or len(p) > 3:
        return False
    for c in CAMPO + CAMPO_EXTRA:
        if t2 == c or t2.startswith(c + " ") or (len(c) >= 5 and _parecido(t2.replace(" ", ""), c.replace(" ", ""))):
            return True
    return False


def _chamada_torta(t):
    """(25/11) o texto começa por uma chamada, mesmo lida com 1 letra trocada ou perdida ("==xplore the Collection")."""
    p = _norm(t).replace("-", " ").split()
    if not p or len(p) > 5:
        return False
    for c in CHAMADA:
        k = len(c.split())
        if len(p) >= k and len(c) >= 5 and (" ".join(p[:k]) == c or _parecido(" ".join(p[:k]), c)):
            return True
    return False


def revisar(elementos, W, H, avisos=None):
    """Corrige a lista de elementos (coordenadas normalizadas 0..1). Devolve o número de mudanças."""
    avisos = avisos if avisos is not None else []
    mud = 0
    textos = [e for e in elementos if e.get("tipo") == "texto" and e.get("caixa")]
    asp = H / float(W or 1)
    # 1) esferas absurdas
    for e in elementos:
        if e.get("tipo") != "esfera" or _fixo(e) or e.get("ignorar") or e.get("cx") is None:
            continue
        cx, cy, r = float(e["cx"]), float(e["cy"]), float(e.get("r") or 0)
        ry = r / max(asp, 1e-6)                      # raio na altura, em fração da altura
        x, y, w, h = e["caixa"]
        fora = max(0.0, r - cx, cx + r - 1, ry - cy, cy + ry - 1) / max(r, 1e-6)
        n_txt = sum(1 for t in textos if _dentro(t["caixa"][0] + t["caixa"][2] / 2, t["caixa"][1] + t["caixa"][3] / 2, e["caixa"]))
        motivo = ("cobre %.0f%% da imagem" % (100 * w * h) if w * h > 0.05 else "raio de %.0f%% da largura" % (100 * r) if r > 0.18 else
                  "sai da imagem" if fora > 0.15 else "%d textos dentro" % n_txt if n_txt >= 3 else None)
        if motivo:
            e["ignorar"] = True
            e["revisao"] = "esfera descartada na revisão: %s (não é uma esfera de verdade)" % motivo
            mud += 1
    # 1b) (17/11, site 6 refeito) esfera achada sozinha DENTRO da foto de um cartão (pedra, árvore, duna...): foto de
    # cartão não tem esfera; medido: o contorno e a textura não separam esfera de verdade de foto, o cartão separa.
    fotos = [q for q in elementos if q.get("tipo") in ("cartao", "imagem", "foto") and q.get("caixa") and not q.get("ignorar")]
    for e in elementos:
        if e.get("tipo") != "esfera" or _fixo(e) or e.get("ignorar") or not e.get("caixa"):
            continue
        x, y, w, h = e["caixa"]
        for q in fotos:
            if _dentro(x + w / 2, y + h / 2, q["caixa"]) and w * h < 0.5 * q["caixa"][2] * q["caixa"][3]:
                e["ignorar"] = True
                e["revisao"] = "esfera descartada na revisão: está dentro da foto do %s %s (foto de cartão não tem esfera)" % (q["tipo"], q.get("id"))
                mud += 1
                break
    # 1c) (17/11, doug: "as imagens de cima não são de clique, são só demonstração") cartão achado sozinho em cima
    # de uma foto, sem texto de verdade dentro (o OCR leu "e fi y"): não é cartão
    for e in elementos:
        if e.get("tipo") != "cartao" or _fixo(e) or e.get("ignorar") or e.get("acao") or not e.get("caixa"):
            continue
        tx = e.get("texto") or ""
        dentro_ = [t for t in textos if _dentro(t["caixa"][0] + t["caixa"][2] / 2, t["caixa"][1] + t["caixa"][3] / 2, e["caixa"])]
        if max([len(w) for w in re.findall(r"[A-Za-zÀ-ú]+", tx)] or [0]) < 4 and not dentro_:
            e["ignorar"] = True
            e["revisao"] = "cartão descartado na revisão: é uma foto sem texto (demonstração), não um clique"
            mud += 1
    # 2) chamada → botão; texto de campo → campo
    # altura típica do texto: conta também o que já virou botão/campo (com a altura do texto de antes), para a revisão
    # dar o mesmo resultado se rodar de novo
    # (17/11, contrato do triângulo: rodar de novo mudava texto→botão) a régua e os vizinhos não podem mudar entre uma
    # rodada e outra: não contam os links que a própria revisão cria e usam a caixa da LETRA (antes de virar campo)
    _base = [q for q in elementos if q.get("caixa") and (q.get("texto") or "").strip() and q.get("tipo") in ("texto", "botao", "campo")
             and not q.get("link_menu")]
    _alts = sorted(q.get("altura_texto", q["caixa"][3]) for q in _base) or [0]
    alt_med = _alts[len(_alts) // 2]
    for e in textos:
        if e.get("ignorar") or _fixo(e):
            continue
        if alt_med and e["caixa"][3] > 1.7 * alt_med:      # (17/11) título grande não é botão ("Sign Up" de cabeçalho)
            continue
        t = _norm(e.get("texto"))
        if not t or len(t.split()) > 3:
            continue
        menu_solto = e["caixa"][1] < 0.16 and len(t.split()) <= 2 and any(w_ in MENU for w_ in t.split())
        x_, y_, w_, h_ = e["caixa"]
        paragrafo = any(q is not e and abs(_cx_txt(q)[1] - y_) < 1.8 * h_ and abs(_cx_txt(q)[1] - y_) > 0.3 * h_
                        and _cx_txt(q)[0] < x_ + w_ and _cx_txt(q)[0] + _cx_txt(q)[2] > x_ for q in _base)
        if paragrafo and not menu_solto:
            continue                      # (17/11) "Continue explorando!" no fim de um parágrafo não é botão
        if menu_solto or any(t == c or t.startswith(c + " ") or _parecido(t, c) for c in CHAMADA):
            e["tipo"] = "botao"; e["texto_conf"] = 100; e.setdefault("raio_borda", round(e["caixa"][3] * 0.5, 5))
            e["revisao"] = "link do menu virou botão" if menu_solto else "texto de chamada virou botão"
            mud += 1
        elif _parece_campo(t) and len(t) <= 30:
            e["tipo"] = "campo"
            x, y, w, h = e["caixa"]
            e["altura_texto"] = h
            e["caixa_texto"] = list(e["caixa"])
            e["caixa"] = [max(0.0, x - 0.01), max(0.0, y - h * 0.6), min(1.0 - max(0.0, x - 0.01), max(w * 2.2, 0.2)), h * 2.2]
            e["revisao"] = "texto de campo virou campo do formulário"
            mud += 1
    # 3) linha de menu no topo: um botão (link) por palavra
    novos = []
    for e in textos:
        if e.get("ignorar") or _fixo(e) or e.get("tipo") != "texto":
            continue
        x, y, w, h = e["caixa"]
        pal = str(e.get("texto") or "").split()
        if y > 0.16 or len(pal) < 3 or len(pal) > 8 or any(len(p) > 14 for p in pal):
            continue
        conhecidas = sum(1 for p in pal if _norm(p) in MENU)
        if conhecidas < 1 and not all(len(p) <= 9 for p in pal):
            continue
        # (17/11, doug: busca do catálogo virou 7 links) frase com palavra de ligação ("por nome ou código do nó") ou
        # terminada em reticências é texto de campo/frase, não menu
        if conhecidas < 1 and (any(_norm(p) in LIGACAO for p in pal) or str(e.get("texto") or "").rstrip().endswith(("...", "…"))):
            if str(e.get("texto") or "").rstrip().endswith(("...", "…")):
                e["tipo"] = "campo"; e["altura_texto"] = h
                e["revisao"] = "frase com reticências no topo (busca): virou campo"
                mud += 1
            continue
        total = sum(len(p) for p in pal) + (len(pal) - 1)
        # chamada de 2 palavras dentro do menu ("Get Started", mesmo lida torta como "Gat Started") fica junta
        grupos, k = [], 0
        while k < len(pal):
            if k + 1 < len(pal) and any(len(c.split()) == 2 and _parecido(_norm(pal[k] + " " + pal[k + 1]), c) for c in CHAMADA):
                grupos.append((k, pal[k] + " " + pal[k + 1])); k += 2
            else:
                grupos.append((k, pal[k])); k += 1
        cx = x
        for n_, (k, p) in enumerate(grupos):
            pw = w * len(p) / float(total)
            novos.append(dict(id="%s_m%d" % (e["id"], n_ + 1), tipo="botao", texto=p, texto_conf=100, caixa=[round(cx, 5), y, round(pw, 5), h],
                              raio_borda=round(h * 0.5, 5), link_menu=True, revisao="palavra do menu virou link"))
            cx += pw + w / float(total)
        e["ignorar"] = True
        e["revisao"] = "linha do menu dividida em %d links" % len(pal)
        mud += 1
    elementos.extend(novos)
    if mud:
        avisos.append("Revisão da análise: %d correção(ões) (esferas absurdas, botões, campos e links do menu). Veja o campo 'revisao' de cada item." % mud)
    return mud


# ====================================================================== (17/11) INTERFACE PELA IMAGEM
# O doug, no blog "Quebra-cabeças": logo, 4 ícones de redes sociais (em cima e embaixo), "Assine", "Todos os Posts",
# cada post (foto + texto) é link, cada foto do Instagram amplia; as fotos de cima são só demonstração.
# Quem acha é o próprio CIS: identificar_ui (aprendido do CÓDIGO dos 162 sites reais importados) + as regras abaixo.

def _textos_dentro(c, textos):
    return [t for t in textos if _dentro(t["caixa"][0] + t["caixa"][2] / 2, t["caixa"][1] + t["caixa"][3] / 2, c)]


def _iou_(a, b):
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / max(1e-9, a[2] * a[3] + b[2] * b[3] - i)


def grade_de_fotos(img, c):
    """caixa (0..1) com 4 ou mais fotos do mesmo tamanho (grade do Instagram, galeria) → as caixas de cada foto.
    Acha os VÃOS (linhas e colunas quase só de fundo, mesmo de 2 px) e corta a grade neles."""
    import numpy as np
    H, W = img.shape[:2]
    x0, y0, x1, y1 = int(max(0, c[0] * W)), int(max(0, c[1] * H)), int(min(W, (c[0] + c[2]) * W)), int(min(H, (c[1] + c[3]) * H))
    if x1 - x0 < 40 or y1 - y0 < 40:
        return []
    r = img[y0:y1, x0:x1].astype(np.float32)
    borda = np.concatenate([r[:2].reshape(-1, 3), r[-2:].reshape(-1, 3), r[:, :2].reshape(-1, 3), r[:, -2:].reshape(-1, 3)])
    fundo = np.median(borda, axis=0)
    m = np.linalg.norm(r - fundo, axis=2) > 18

    def faixas(perfil, n):
        cheio = perfil > 0.35
        out, ini = [], None
        for i, v in enumerate(list(cheio) + [False]):
            if v and ini is None:
                ini = i
            elif not v and ini is not None:
                if i - ini >= max(12, 0.08 * n):
                    out.append((ini, i))
                ini = None
        return out

    cols = faixas(m.mean(axis=0), x1 - x0)
    cel = []
    for a, b in cols:
        for p, q in faixas(m[:, a:b].mean(axis=1), y1 - y0):
            cel.append((a, p, b - a, q - p))
    if len(cel) < 4:
        return []
    ws, hs = np.median([s[2] for s in cel]), np.median([s[3] for s in cel])
    cel = [s for s in cel if 0.7 * ws < s[2] < 1.4 * ws and 0.7 * hs < s[3] < 1.4 * hs and 0.4 < s[2] / float(s[3]) < 2.5]
    if len(cel) < 4 or sum(s[2] * s[3] for s in cel) < 0.45 * (x1 - x0) * (y1 - y0):
        return []
    return [[(x0 + s[0]) / W, (y0 + s[1]) / H, s[2] / W, s[3] / H] for s in sorted(cel, key=lambda s: (s[1] // max(1, hs / 2), s[0]))]


def fileiras_de_icones(img, ocupados):
    """3 a 8 desenhos pequenos do mesmo tamanho numa linha, com espaço igual (redes sociais, ícones do rodapé)."""
    import cv2
    import numpy as np
    H, W = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    g = np.zeros((H, W), np.float32)
    for k in range(3):
        g = np.maximum(g, np.abs(cv2.Sobel(lab[:, :, k], cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(lab[:, :, k], cv2.CV_32F, 0, 1)))
    m = cv2.dilate((g > 60).astype(np.uint8), np.ones((3, 3), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    lado_min, lado_max = max(6, 0.006 * W), 0.045 * W
    peq = [s for s in st[1:] if lado_min <= s[2] <= lado_max and lado_min <= s[3] <= lado_max and 0.6 < s[2] / float(s[3]) < 1.6]
    peq.sort(key=lambda s: (s[1] + s[3] / 2, s[0]))
    usados, filas = set(), []
    for i, a in enumerate(peq):
        if i in usados:
            continue
        cy, h = a[1] + a[3] / 2, a[3]
        fila = [j for j, b in enumerate(peq) if j not in usados and abs(b[1] + b[3] / 2 - cy) < 0.3 * h and 0.7 * h < b[3] < 1.4 * h]
        fila.sort(key=lambda j: peq[j][0])
        melhor = []
        for k0 in range(len(fila)):
            seq = [fila[k0]]
            for k in range(k0 + 1, len(fila)):
                gap = peq[fila[k]][0] - (peq[seq[-1]][0] + peq[seq[-1]][2])
                if gap < 0.2 * h or gap > 3.5 * h:
                    continue
                if len(seq) >= 2:
                    g0 = peq[seq[1]][0] - (peq[seq[0]][0] + peq[seq[0]][2])
                    if abs(gap - g0) > 0.45 * max(g0, gap) + 2:
                        continue
                seq.append(fila[k])
            if len(seq) > len(melhor):
                melhor = seq
        if 3 <= len(melhor) <= 8:
            caixas = [[peq[j][0] / W, peq[j][1] / H, peq[j][2] / W, peq[j][3] / H] for j in melhor]
            if not any(_iou_(c, o) > 0.2 or _dentro(c[0] + c[2] / 2, c[1] + c[3] / 2, o) for c in caixas for o in ocupados):
                filas.append(caixas)
                usados.update(melhor)
    return filas


def interface(elementos, img, avisos=None):
    """Acrescenta o que é clicável e não foi achado: botões, links, ícones, campos, fotos que ampliam, cartões de post
    e o logo. Tudo marcado em el["revisao"] e el["origem_ui"]. Devolve o número de itens novos."""
    avisos = avisos if avisos is not None else []
    if img is None:
        return 0
    try:
        import identificar_ui as IU
        achados = IU.achar(img, elementos)
    except Exception as ex:
        avisos.append("Identificação aprendida não aplicada: %s" % ex)
        achados = []
    textos = [e for e in elementos if e.get("tipo") == "texto" and e.get("caixa") and not e.get("ignorar")]
    _alts = sorted(t["caixa"][3] for t in textos) or [0]
    alt_med = _alts[len(_alts) // 2]
    k = [0]

    def novo(tipo, caixa, texto="", **kw):
        k[0] += 1
        e = dict(id="u%d" % k[0], tipo=tipo, caixa=[round(float(v), 5) for v in caixa], texto=texto, origem_ui=True, **kw)
        elementos.append(e)
        return e

    # (17/11, doug: "Today", "Access", "Plan and organize" viraram botão) cada botão que o detector antigo achou sozinho é
    # conferido pelo que o CIS aprendeu do código dos sites: se nada indica clique ali (nem forma de botão), volta a ser texto.
    try:
        import identificar_ui as IU
        for e in elementos:
            if e.get("tipo") == "nuvem" and not _fixo(e) and not e.get("ignorar") and not e.get("herdado_de") and len(str(e.get("texto") or "").strip()) >= 3:
                e["tipo"] = "botao" if any(_norm(e.get("texto")).startswith(c_) for c_ in CHAMADA) else "texto"
                e["revisao"] = "tinha texto dentro: não é nuvem"
        sus = [e for e in elementos if e.get("tipo") in ("botao", "botao_icone") and not _fixo(e) and not e.get("ignorar") and not e.get("origem_ui")
               and e.get("caixa") and not e.get("evidencia_ui_plana") and "menu" not in (e.get("revisao") or "") and "chamada" not in (e.get("revisao") or "")]
        P_ = IU.pontuar(img, [e["caixa"] for e in sus]) if sus else None
        if P_:
            try:
                formas_ = formas_de_formulario(img)
                formas_ = formas_[0] + formas_[1]
            except Exception:
                formas_ = []
            mantidas_ = []
            for e, pp in zip(sus, P_):
                clic = pp.get("botao", 0) + pp.get("link", 0) + pp.get("icone", 0)
                if clic >= 0.12 or any(_iou_(e["caixa"], f_) > 0.4 for f_ in formas_):
                    continue
                if FORMA_23NOV.get("chamada_torta") and _chamada_torta(e.get("texto")):
                    # (25/11, item 8: "==xplore the Collection") chamada lida torta é botão; a mesma lida 2 vezes conta 1
                    if any(_iou_(e["caixa"], q["caixa"]) > 0.6 and _norm(q.get("texto")) == _norm(e.get("texto")) for q in mantidas_):
                        e["ignorar"] = True
                        e["revisao"] = "mesma chamada lida 2 vezes no mesmo lugar: fica uma só"
                    else:
                        mantidas_.append(e)
                    continue
                if (e.get("texto") or "").strip():
                    e["tipo"] = "texto"
                else:
                    e["ignorar"] = True
                e["revisao"] = "não é botão: o aprendido do código dos sites dá %.0f%% de chance de clique aqui e não há forma de botão" % (100 * clic)
    except Exception as ex:
        avisos.append("Conferência dos botões não feita: %s" % ex)
    ocupados = [e["caixa"] for e in elementos if e.get("caixa") and not e.get("ignorar") and e.get("tipo") in ("botao", "botao_icone", "campo", "cartao")]
    for a in achados:
        t, c, p = a["tipo"], a["caixa"], a["prob"]
        if any(_iou_(c, o) > 0.3 for o in ocupados):
            continue
        dentro = _textos_dentro(c, textos)
        motivo = "achado pela identificação aprendida do código dos sites (%s, %.0f%%)" % (t, 100 * p)
        celulas = grade_de_fotos(img, c) if t in ("imagem", "link", "botao") and c[2] * c[3] > 0.004 else []
        if len(celulas) >= 4:
            for j, cc in enumerate(celulas):
                novo("cartao", cc, "foto %d" % (j + 1), acao="ampliar", revisao="foto de uma grade (%d fotos): amplia ao clicar" % len(celulas))
                ocupados.append(cc)
            continue
        if t == "imagem":
            if len(dentro) >= 2:            # foto + título/resumo = cartão de post: abre o post
                tit = max(dentro, key=lambda q: len(q.get("texto") or ""))
                c0 = novo("cartao", c, tit.get("texto") or "post", acao="link", revisao="cartão de post (foto e texto): abre o post. " + motivo)
                ocupados.append(c)
                for cc in cartoes_irmaos(c0, textos, ocupados):
                    tt = max(_textos_dentro(cc, textos), key=lambda q: len(q.get("texto") or ""))
                    novo("cartao", cc, tt.get("texto") or "post", acao="link", revisao="cartão de post repetido (mesmo desenho do %s): abre o post" % c0["id"])
                    ocupados.append(cc)
            continue                          # foto sozinha: só demonstração (o doug: "as de cima não são de clique")
        if t in ("botao", "link"):
            if alt_med and dentro and max(q["caixa"][3] for q in dentro) > 1.7 * alt_med:
                continue                       # título grande, não é link
            txt = " ".join((q.get("texto") or "") for q in sorted(dentro, key=lambda q: q["caixa"][0])).strip()
            if t == "link" and not txt:
                continue
            extra = {"estilo_link": True} if t == "link" else {}
            novo("botao", c, txt or "botão", revisao=motivo, **extra)
            ocupados.append(c)
        elif t == "icone":
            novo("botao_icone", c, "", revisao=motivo)
            ocupados.append(c)
        elif t == "campo":
            novo("campo", c, (dentro[0].get("texto") if dentro else "") or "", revisao=motivo)
            ocupados.append(c)
    # (17/11) formulário: campos empilhados do mesmo tamanho, botão de enviar colorido, botões redondos (Google/Apple)
    try:
        campos_f, botoes_f, redondos_f = formas_de_formulario(img)
        # caixa de "campo" com texto de chamada dentro ("Watch Demo") é botão
        for cc in list(campos_f):
            if any(_norm(q.get("texto")) in CHAMADA or any(_norm(q.get("texto")).startswith(c_ + " ") for c_ in CHAMADA) for q in _textos_dentro(cc, textos)):
                campos_f.remove(cc)
                botoes_f.append(cc)
        campos_f = [cc for cc in campos_f if cc[3] * img.shape[0] <= 0.065 * img.shape[1]
                    and sum(len(str(q.get("texto") or "").split()) for q in _textos_dentro(cc, textos)) <= 3]
        for cc in campos_f:
            ja = [e for e in elementos if e.get("tipo") == "campo" and not e.get("ignorar") and e.get("caixa")
                  and _dentro(e["caixa"][0] + e["caixa"][2] / 2, e["caixa"][1] + e["caixa"][3] / 2, cc)]
            ja = [e for e in ja if not _fixo(e)] or ja if any(not _fixo(e) for e in ja) else ja
            if ja and all(_fixo(e) for e in ja):
                continue
            if ja:
                for e in ja:
                    e["caixa"] = [round(v, 5) for v in cc]
                    e["revisao"] = (e.get("revisao") or "") + "; caixa ajustada na borda do campo desenhado"
                continue
            if any(_iou_(cc, o) > 0.3 for o in ocupados):
                continue
            dentro = _textos_dentro(cc, textos)
            novo("campo", cc, (dentro[0].get("texto") if dentro else "") or "", revisao="campo de formulário (caixa de canto redondo, igual às outras do formulário)")
            ocupados.append(cc)
        for cc in botoes_f:
            if any(_iou_(cc, o) > 0.3 for o in ocupados):
                continue
            dentro = _textos_dentro(cc, textos)
            if not dentro:
                continue                  # (17/11) caixa colorida sem nenhum texto dentro (ilustração, fila de esferas)
            if sum(len(str(q.get("texto") or "").split()) for q in dentro) > 5:
                continue                  # frase dentro: é um quadro de aviso, não botão
            if sum(1 for q in elementos if q.get("tipo") in ("esfera", "botao_icone", "particula") and not q.get("ignorar") and q.get("caixa")
                   and _dentro(q["caixa"][0] + q["caixa"][2] / 2, q["caixa"][1] + q["caixa"][3] / 2, cc)) >= 2:
                continue                  # tem desenhos dentro (fila de esferas): é ilustração
            novo("botao", cc, " ".join(q.get("texto") or "" for q in dentro).strip() or "botão", revisao="botão do formulário (caixa larga pintada de cor)")
            ocupados.append(cc)
        for cc in redondos_f:
            if any(_iou_(cc, o) > 0.3 for o in ocupados):
                continue
            novo("botao_icone", cc, "", revisao="botão redondo de uma fileira de botões iguais (entrar com Google/Apple...)")
            ocupados.append(cc)
    except Exception as ex:
        avisos.append("Formulário não conferido: %s" % ex)
    try:
        try:
            import controles_site as CTL
            n_ctl = CTL.achar_pelo_catalogo(img, elementos)
            if n_ctl:
                avisos.append("Controles: %d achado(s) pelo catálogo (formas que você já marcou)." % n_ctl)
        except Exception as ex_c:
            avisos.append("Catálogo de controles não conferido: %s" % ex_c)
        if CONTROLES_AUTOMATICOS:              # (17/11) desligado até acertar: na tela Configurações ainda erra (ver histórico)
            controles(img, elementos, avisos)
        grupos_de_opcao(img, elementos, avisos)
    except Exception as ex:
        avisos.append("Controles não conferidos: %s" % ex)
    try:
        barras_de_nivel(img, elementos, avisos)
    except Exception as ex:
        avisos.append("Barra de nível não conferida: %s" % ex)
    try:
        esferas_pela_forma(img, elementos, avisos)
    except Exception as ex:
        avisos.append("Esferas pela forma não conferidas: %s" % ex)
    try:
        _agrupar_opcoes(img, elementos)
    except Exception as ex:
        avisos.append("Grupos de opção não conferidos: %s" % ex)
    # ícones em fileira (redes sociais)
    try:
        palavras = [t["caixa"] for t in textos if max([len(w) for w in re.findall(r"[A-Za-zÀ-ú]+", t.get("texto") or "")] or [0]) >= 4]
        for fila in fileiras_de_icones(img, ocupados + palavras):
            for cc in fila:
                novo("botao_icone", cc, "", revisao="ícone de uma fileira de %d ícones iguais (redes sociais/atalhos)" % len(fila))
                ocupados.append(cc)
    except Exception as ex:
        avisos.append("Fileira de ícones não conferida: %s" % ex)
    # logo: o nome do site no canto de cima à esquerda volta ao topo
    cand = [t for t in textos if t["caixa"][1] < 0.1 and t["caixa"][0] < 0.3 and t["caixa"][2] <= 0.3 and 3 <= len((t.get("texto") or "").strip()) <= 30
            and _norm(t.get("texto")) not in MENU and not any(_iou_(t["caixa"], o) > 0.3 for o in ocupados)]
    if cand:
        lg = min(cand, key=lambda t: (t["caixa"][1], t["caixa"][0]))
        x, y, w, h = lg["caixa"]
        _nm = lg.get("texto") or ""
        if re.search(r"[^A-Za-zÀ-ú0-9 .\-]", _nm):      # leitura torta do logo desenhado ("Ç_NERAE«B"): nome genérico
            _nm = "logo"
        novo("botao", [x - 0.004, y - 0.004, w + 0.008, h + 0.008], _nm, acao="topo", manter_desenho=True,
             revisao="nome do site no canto de cima: vira o logo (volta ao topo)")
    try:
        k[0] += clicaveis_do_aval_22nov(elementos, img, novo)
    except Exception as ex:
        avisos.append("Regras do aval de 22/11 não aplicadas: %s" % ex)
    try:                                               # (23/11) o que é clique pela FORMA (tinta da imagem)
        k[0] += clique_pela_forma_23nov(img, elementos, novo, avisos)
    except Exception as ex:
        avisos.append("Clique pela forma não aplicado: %s" % ex)
    if k[0]:
        avisos.append("Identificação de interface: %d item(ns) clicável(is) acrescentado(s) (aprendido do código dos sites reais)." % k[0])
    return k[0]


SETAS = set("<>‹›«»←→❮❯⟨⟩〈〉▶◀►◄")
MENU_ICONE = set("≡☰")


def clicaveis_do_aval_22nov(elementos, img=None, novo=None):
    """(22/11, aval do doug nos itens 1–17: "o que é clicável não virou botão") regras do que é clique:
      1. SETA sozinha (> < › ‹ → ← ▶ ◀ …) é botão (próximo/anterior, carrossel, ir para o lado);
      2. ícone de MENU (≡ ☰) é botão;
      3. FILEIRA de palavras curtas na mesma linha (3 ou mais, cada uma com 1–2 palavras, com vão entre elas e sem
         parágrafo em volta) é menu/categorias: cada palavra vira um botão (Ofertas · Novidades · Produtos · Início;
         Paisagens · Urbano · Pessoas · Viagens).
    Devolve quantos viraram clique."""
    n = 0
    textos = [e for e in elementos if e.get("tipo") == "texto" and e.get("caixa") and not e.get("ignorar") and not _fixo(e)]
    for e in textos:
        t = str(e.get("texto") or "").strip()
        if t and len(t) <= 3 and all(ch in SETAS or ch.isspace() for ch in t):
            e["tipo"] = "botao"
            e["revisao"] = "seta sozinha: botão (próximo/anterior ou ir para o lado)"
            n += 1
        elif t and len(t) <= 2 and all(ch in MENU_ICONE or ch.isspace() for ch in t):
            e["tipo"] = "botao_icone"
            e["revisao"] = "ícone de menu: botão"
            n += 1
    # (23/11) o leitor de texto junta o menu numa linha só ("Início Produtos Novidades Ofertas") e erra a altura das
    # caixas: a linha é dividida pelos VÃOS que existem na imagem e a fileira aceita alturas diferentes
    dividir = bool(img is not None and novo is not None and FORMA_23NOV.get("dividir"))
    pecas = []                                   # cada peça: dict(id, caixa, texto, de=elemento de origem, k=nº do pedaço)
    ctx = None
    if dividir:
        try:
            ctx = _ctx_forma(img)
        except Exception:
            ctx = None
    for e in textos:
        t = str(e.get("texto") or "").strip()
        if e.get("tipo") != "texto":
            continue
        if (dividir or FORMA_23NOV.get("fileira2")) and (_preco(t) or re.fullmatch(r"[\d.,/%: $R€£]+", t)):
            continue                             # preço e número solto não são menu
        ped = _dividir_por_vaos(ctx, e) if ctx is not None and len(t.split()) >= 2 else []
        if ped and all(2 <= len(p_[1]) <= 18 and len(p_[1].split()) <= 3 for p_ in ped):
            for k_, (cx_, tx_) in enumerate(ped):
                pecas.append(dict(id="%s_p%d" % (e["id"], k_ + 1), caixa=cx_, texto=tx_, de=e, k=k_, n=len(ped)))
        elif 1 <= len(t.split()) <= 2 and 2 <= len(t) <= 16:
            pecas.append(dict(id=e["id"], caixa=e["caixa"], texto=t, de=e, k=None, n=1))
    usados = set()
    for e in pecas:
        if e["id"] in usados:
            continue
        x, y, w, h = e["caixa"]
        if dividir:
            fila = sorted([q for q in pecas if q["id"] not in usados and abs((q["caixa"][1] + q["caixa"][3] / 2) - (y + h / 2)) < 0.5 * min(h, q["caixa"][3]) + 0.002
                           and 0.33 < q["caixa"][3] / h < 3.0], key=lambda q: q["caixa"][0])
        elif FORMA_23NOV.get("fileira2"):
            # (24/11, item 8: Makeup · Skincare · Fragrance · Tools) o leitor erra a altura das caixas de palavras
            # pequenas: aceita altura de 1/2 a 2 vezes; cada palavra começa com maiúscula (rótulo de menu/categoria)
            fila = sorted([q for q in pecas if q["id"] not in usados and abs((q["caixa"][1] + q["caixa"][3] / 2) - (y + h / 2)) < 0.5 * max(h, q["caixa"][3])
                           and 0.5 < q["caixa"][3] / h < 2.0 and not str(q["texto"])[:1].islower()], key=lambda q: q["caixa"][0])
            if str(e["texto"])[:1].islower():
                continue
        else:
            fila = sorted([q for q in pecas if q["id"] not in usados and abs((q["caixa"][1] + q["caixa"][3] / 2) - (y + h / 2)) < 0.4 * h
                           and 0.7 < q["caixa"][3] / h < 1.4], key=lambda q: q["caixa"][0])
        # vizinhos de verdade: vão entre uma palavra e a outra (não é a mesma frase quebrada) e não muito longe
        seq = [fila[0]] if fila else []
        for q in fila[1:]:
            vao = q["caixa"][0] - (seq[-1]["caixa"][0] + seq[-1]["caixa"][2])
            hv = min(h, q["caixa"][3], seq[-1]["caixa"][3]) if dividir else h
            if (0.8 * hv <= vao <= (0.3 if dividir else 0.25)) or (q["de"] is seq[-1]["de"] and q["k"] is not None):
                seq.append(q)
            elif len(seq) < 3:
                seq = [q]
            else:
                break
        if len(seq) < 3 or not any(q is e for q in seq):
            continue
        # uma linha dividida só entra inteira
        if any(q["k"] is not None and sum(1 for z in seq if z["de"] is q["de"]) != q["n"] for q in seq):
            continue
        x0, x1 = seq[0]["caixa"][0], seq[-1]["caixa"][0] + seq[-1]["caixa"][2]
        origem = [q["de"] for q in seq]
        paragrafo = any(all(q is not o for o in origem) and abs(q["caixa"][1] - y) < 1.6 * h and abs(q["caixa"][1] - y) > 0.4 * h
                        and q["caixa"][0] < x1 and q["caixa"][0] + q["caixa"][2] > x0 and len(str(q.get("texto") or "").split()) > 3 for q in textos)
        if paragrafo:
            continue
        for q in seq:
            usados.add(q["id"])
            motivo = "palavra de uma fileira de %d (menu/categorias): botão" % len(seq)
            if q["k"] is None:
                o = q["de"]
                o["tipo"] = "botao"
                o["link_menu"] = True
                o.setdefault("raio_borda", round(o["caixa"][3] * 0.5, 5))
                o["revisao"] = motivo
            else:
                novo("botao", q["caixa"], q["texto"], link_menu=True, texto_conf=100, raio_borda=round(q["caixa"][3] * 0.5, 5),
                     revisao=motivo + " (a linha lida junta foi dividida pelos vãos da imagem)")
                if not q["de"].get("ignorar"):
                    q["de"]["ignorar"] = True
                    q["de"]["revisao"] = "linha do menu/categorias dividida em %d links (pelos vãos entre as palavras na imagem)" % q["n"]
            n += 1
    return n


# ====================================================================== (23/11) CLIQUE PELA FORMA
# Aval do doug nos itens 1–17 ("o que é clicável não vira clique; às vezes cria botão onde não é"). O leitor de texto
# erra muito nas telas pequenas (junta o menu numa linha só, pula palavras, lê a lupa como "Q"), então aqui o CIS olha
# a TINTA da imagem (o que é diferente do fundo em volta): palavras e ícones na mesma linha do menu, as 3 barrinhas,
# setas pela forma, fotos do mesmo tamanho lado a lado, cartão de produto (foto + nome + preço) com o coração separado.
# Cada parte liga/desliga aqui (medido uma a uma na bancada E:\PROJETOS\CIS\BANCADA_CLIQUE: só fica o que sobe).
# (23/11) medido no gabarito dos itens 1–17 + 35 telas de controle: "dividir" e "barra" inventavam botão em painel cheio de
# rótulo (tela 435: 20→50 cliques); sem os dois: certos 89→109 de 163, errados 86→82, controle igual. Ficam desligados.
# (24/11, Opus) cada chave nova medida uma a uma (só fica o que sobe; contrato do triângulo 0 falhas):
#   setas2     seta com haste/longa, par ← → em cima de foto (carrossel), bolinha REDONDA de verdade, sem "→" de parágrafo
#   esferas    esfera falsa sai (letra lida, pontinho, sem contorno redondo, dentro de cartão) — errados 82→44
#   conferir_menu  linha do topo dividida sem VÃO na imagem volta a ser texto ("O app que organiza", "Vitrine de...")
#   topo       só a BARRA DO SITE (1ª linha de cima com 3+ itens, sem frase, sem números embaixo): divide pelos vãos,
#              acha palavra pulada, lupa/carrinho/coração/perfil e o logo (a "barra" geral continua desligada)
#   fileira2   fileira de categorias aceita altura diferente, mas cada palavra com maiúscula e sem preço
#   pilulas, campo2, pergunta, carrossel2, rotulo_no_cartao: faixa na fileira, campo lido torto, "conta? Entrar",
#              fotos entre o par de setas, rótulo solto dentro do cartão
#   total: certos 109→143 de 163, errados 82→27, controle 543→450 (as 5 telas que subiram ganharam clique de verdade)
FORMA_23NOV = dict(dividir=False, barra=False, hamburguer=True, setas=True, fotos=True, precos=True, coracao=True,
                   carrossel=True, esferas=True, sem_nada=True, setas2=True, conferir_menu=True, topo=True, fileira2=True,
                   pilulas=True, campo2=True, pergunta=True, carrossel2=True, rotulo_no_cartao=True,
                   esferas2=True, chamada_torta=True, grade_completa=True, irmaos=True, paineis=True, quadros_claros=True, enviar_campos=True, irmao_unico=True)
LARG_FORMA = 1000.0


def _preco(t):
    t = str(t or "").strip()
    if not re.search(r"\d", t):
        return False
    return bool(re.match(r"^(r\$|rs|us\$|\$|€|£)\s?[\dsSoO.,]{1,9}$", t, re.I) or re.match(r"^\d{1,4}[.,]\d{2}$", t))


def _ctx_forma(img):
    """imagem na largura de 1000 px + o mapa de TINTA (pixel diferente do fundo em volta dele)."""
    import cv2
    import numpy as np
    H, W = img.shape[:2]
    f = LARG_FORMA / W
    p = img if abs(f - 1) < 1e-3 else cv2.resize(img, (int(LARG_FORMA), max(8, int(round(H * f)))),
                                                 interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)
    lab = cv2.cvtColor(p, cv2.COLOR_BGR2LAB)
    fundo = cv2.merge([cv2.medianBlur(lab[:, :, k], 41) for k in range(3)])
    d = cv2.absdiff(lab, fundo).astype(np.float32)
    dif = np.maximum(d[:, :, 0], 0.7 * np.maximum(d[:, :, 1], d[:, :, 2]))
    tinta = (dif > 30).astype(np.uint8)
    return dict(p=p, lab=lab, fundo=fundo, tinta=tinta, W=tinta.shape[1], H=tinta.shape[0])


def _px(ctx, c):
    return [c[0] * ctx["W"], c[1] * ctx["H"], c[2] * ctx["W"], c[3] * ctx["H"]]


def _nm(ctx, b):
    return [b[0] / float(ctx["W"]), b[1] / float(ctx["H"]), b[2] / float(ctx["W"]), b[3] / float(ctx["H"])]


def _cobre(a, b):
    """fração da caixa a que está dentro da caixa b."""
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return ix * iy / max(1e-9, a[2] * a[3])


def _clicavel(e):
    return e.get("tipo") in ("botao", "botao_icone", "campo", "cartao", "deslizante", "chave") and e.get("caixa") and not e.get("ignorar")


def _segmentos_por_vaos(ctx, caixa):
    """pedaços de tinta de uma linha de texto separados por VÃO largo (mais que 3/4 da altura da letra), em px da
    imagem de trabalho: [[x0, x1], ...]. Palavras de uma frase (espaço normal) ficam num pedaço só."""
    import numpy as np
    x, y, w, h = _px(ctx, caixa)
    x0, x1, y0, y1 = int(max(0, x)), int(min(ctx["W"], x + w)), int(max(0, y)), int(min(ctx["H"], y + h))
    m = ctx["tinta"][y0:y1, x0:x1]
    if m.size == 0 or not m.any():
        return []
    perfil = m.sum(axis=1).astype(float)
    cheias = np.where(perfil >= 0.25 * perfil.max())[0]
    hl = float(cheias[-1] - cheias[0] + 1)
    col = list(m[cheias[0]:cheias[-1] + 1].sum(axis=0) > 0) + [False]
    runs, ini = [], None
    for i, v in enumerate(col):
        if v and ini is None:
            ini = i
        elif not v and ini is not None:
            runs.append([ini, i]); ini = None
    if not runs:
        return []
    seg = [runs[0][:]]
    for a, b in runs[1:]:
        if a - seg[-1][1] < 0.75 * hl:
            seg[-1][1] = b
        else:
            seg.append([a, b])
    return [[x0 + s[0], x0 + s[1]] for s in seg if s[1] - s[0] >= 0.5 * hl]


def conferir_menu_dividido(ctx, elementos):
    """(24/11, aval do doug: "O app que organiza", "Vitrine de (Loja Geral)" viraram botões) a revisão divide em links
    a linha curta do topo sem ver a imagem. Aqui o CIS confere na imagem: menu de verdade tem VÃO largo entre os links;
    título e frase têm só o espaço normal entre as palavras. Sem vão → a linha volta a ser texto."""
    n = 0
    for o in elementos:
        if not o.get("ignorar") or _fixo(o) or not str(o.get("revisao") or "").startswith("linha do menu dividida em") or not o.get("caixa"):
            continue
        pecas = [q for q in elementos if re.fullmatch(re.escape(str(o.get("id"))) + r"_m\d+", str(q.get("id") or "")) and not q.get("ignorar") and not _fixo(q)]
        if len(pecas) < 2:
            continue
        seg = _segmentos_por_vaos(ctx, o["caixa"])
        if len(seg) >= 2 or not seg:
            continue
        o.pop("ignorar", None)
        o["revisao"] = "linha curta do topo SEM vão entre as palavras na imagem: é título/frase, continua texto"
        for q in pecas:
            q["ignorar"] = True
            q["revisao"] = "desfeito: a linha %s não tem vão de menu na imagem (é título/frase)" % o.get("id")
        n += 1
    return n


def _dividir_por_vaos(ctx, e):
    """texto que o leitor juntou numa linha só ("Início Produtos Novidades Ofertas"): se na imagem há VÃO largo entre
    as palavras (maior que 3/4 da altura da letra), devolve os pedaços [(caixa 0..1, texto)]; senão []."""
    import numpy as np
    pal = str(e.get("texto") or "").split()
    if len(pal) < 2 or len(pal) > 8:
        return []
    x, y, w, h = _px(ctx, e["caixa"])
    x0, x1, y0, y1 = int(max(0, x)), int(min(ctx["W"], x + w)), int(max(0, y)), int(min(ctx["H"], y + h))
    m = ctx["tinta"][y0:y1, x0:x1]
    if m.size == 0 or not m.any():
        return []
    # altura da letra = a faixa de linhas mais cheia (tira sujeira de cima/baixo da caixa do leitor)
    perfil = m.sum(axis=1).astype(float)
    cheias = np.where(perfil >= 0.25 * perfil.max())[0]
    hl = float(cheias[-1] - cheias[0] + 1)
    col = list(m[cheias[0]:cheias[-1] + 1].sum(axis=0) > 0) + [False]
    runs, ini = [], None
    for i, v in enumerate(col):
        if v and ini is None:
            ini = i
        elif not v and ini is not None:
            runs.append([ini, i]); ini = None
    if not runs:
        return []
    seg = [runs[0][:]]
    for a, b in runs[1:]:
        if a - seg[-1][1] < 0.75 * hl:
            seg[-1][1] = b
        else:
            seg.append([a, b])
    seg = [s for s in seg if s[1] - s[0] >= 0.5 * hl]
    if len(seg) < 2 or len(seg) > len(pal):
        return []
    # palavras → pedaços: pela conta de letras de cada palavra contra a largura de cada pedaço
    tot_l, tot_w = float(sum(len(p_) for p_ in pal)), float(sum(s[1] - s[0] for s in seg))
    out, k = [], 0
    for j, s in enumerate(seg):
        resto_seg = len(seg) - j - 1
        grupo = [pal[k]]; k += 1
        alvo = (s[1] - s[0]) / tot_w * tot_l
        while k < len(pal) - resto_seg and (j == len(seg) - 1 or sum(len(p_) for p_ in grupo) + 0.5 * len(pal[k]) < alvo):
            grupo.append(pal[k]); k += 1
        out.append(([round(v, 5) for v in _nm(ctx, [x0 + s[0], y0 + cheias[0], s[1] - s[0], hl])], " ".join(grupo)))
    return out


def _blobs(mask, kx=1, ky=1):
    """componentes da máscara (depois de engordar kx × ky para juntar letras em palavras): [x, y, w, h] sem a engorda."""
    import cv2
    import numpy as np
    m = cv2.dilate(mask, np.ones((max(1, int(ky)), max(1, int(kx))), np.uint8)) if kx > 1 or ky > 1 else mask
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    out = []
    ax, ay = (int(kx) - 1) // 2, (int(ky) - 1) // 2
    for s in st[1:]:
        x0, y0 = max(0, s[0] + (ax if s[0] > 0 else 0)), max(0, s[1] + (ay if s[1] > 0 else 0))
        x1 = s[0] + s[2] - (ax if s[0] + s[2] < mask.shape[1] else 0)
        y1 = s[1] + s[3] - (ay if s[1] + s[3] < mask.shape[0] else 0)
        if x1 - x0 >= 2 and y1 - y0 >= 2:
            out.append([int(x0), int(y0), int(x1 - x0), int(y1 - y0)])
    return out


def _ler_pedacos(ctx, e, seg):
    """lê de novo cada pedaço de tinta (separado por vão) de uma linha: [(caixa 0..1, texto), ...]."""
    try:
        import analisador as _A
    except Exception:
        return []
    x, y, w, h = _px(ctx, e["caixa"])
    out = []
    for s0, s1 in seg:
        m_ = 0.25 * h
        try:
            lido = _A._ler_linha(ctx["p"], [s0 - m_, y - 0.15 * h, s1 - s0 + 2 * m_, 1.3 * h])
        except Exception:
            lido = None
        txt = (lido[0] if lido else "").strip()
        out.append(([round(v, 5) for v in _nm(ctx, [s0, y, s1 - s0, h])], txt or "Link"))
    return out


def menu_do_topo(ctx, elementos, novo, avisos=None):
    """(24/11, aval do doug nos itens 12, 13, 14, 17) a BARRA DO SITE: a primeira linha de cima (no terço de cima da
    imagem) com 3 ou mais itens curtos. Só nela: a linha que o leitor juntou ("Início Produtos Novidades Ofertas") é
    dividida pelos VÃOS da imagem e cada pedaço vira link; depois a barra_de_navegacao acha a palavra pulada, os ícones
    (lupa, carrinho, coração, perfil) e o logo. Fora dessa linha nada muda (painel cheio de rótulos não vira menu)."""
    import numpy as np
    W, H = ctx["W"], ctx["H"]
    def _pal(e):
        return str(e.get("texto") or "").split()
    cand = [e for e in elementos if e.get("tipo") in ("texto", "botao") and not e.get("ignorar") and not _fixo(e) and e.get("caixa")
            and e["caixa"][1] + e["caixa"][3] / 2 < 0.35 and 1 <= len(_pal(e)) <= 8 and len(str(e.get("texto")).strip()) <= 60
            and e["caixa"][3] * H < 70 and e.get("acao") in (None, "", "opcao") and not _preco(e.get("texto"))]
    # palavra de frase: menu não tem "de", "the", "on"... nem pergunta/frase com pontuação
    liga = LIGACAO | {"on", "at", "is", "a", "e", "o", "que", "his", "her", "its", "our", "my", "we", "you", "it", "from", "este", "esta", "nos", "nós"}
    def _frase(t):
        t = str(t or "").strip()
        return bool(re.search(r"[?!]", t)) or any(_norm(p_) in liga for p_ in t.split())
    linhas = []
    for e in sorted(cand, key=lambda e: e["caixa"][1] + e["caixa"][3] / 2):
        c = _px(ctx, e["caixa"]); cy = c[1] + c[3] / 2
        for L in linhas:
            if abs(L["cy"] - cy) < 0.6 * max(10.0, min(L["h"], c[3])):
                if not any(_iou_(e["caixa"], q["caixa"]) > 0.4 for q in L["m"]):      # a mesma palavra lida 2 vezes conta 1
                    L["m"].append(e); L["h"] = min(L["h"], c[3])
                break
        else:
            linhas.append(dict(cy=cy, h=c[3], m=[e]))
    numero = re.compile(r"^[\d.,%:/+\-$€£kKmMbB\s]+$")
    textos = [t for t in elementos if t.get("tipo") in ("texto", "botao", "info") and t.get("caixa") and not t.get("ignorar") and (t.get("texto") or "").strip()]
    for L in sorted(linhas, key=lambda L: L["cy"]):
        itens, divs, frase = 0, [], False
        for e in L["m"]:
            pal = _pal(e)
            if _frase(e.get("texto")):
                frase = True; break
            if (e.get("tipo") == "texto" or (e.get("tipo") == "botao" and e.get("link_menu") is None and "menu" in str(e.get("revisao") or ""))) and len(pal) >= 2:
                seg = _segmentos_por_vaos(ctx, e["caixa"])
                ped = _dividir_por_vaos(ctx, e) if len(seg) >= 2 else []
                if not ped and len(pal) < len(seg) <= 8:
                    ped = _ler_pedacos(ctx, e, seg)        # o leitor pulou palavra ("Trilhas [Planos] Blog"): lê cada pedaço
                if ped and all(2 <= len(p_[1]) <= 18 and len(p_[1].split()) <= 3 for p_ in ped) and not any(p_[1][:1].islower() for p_ in ped):
                    divs.append((e, ped)); itens += len(ped); continue
            if len(pal) > 3 or len(str(e.get("texto")).strip()) > 18:
                frase = True; continue
            itens += 1
        botoes = sum(1 for e in L["m"] if e.get("tipo") == "botao")
        if itens < 3 or frase or not (divs or botoes >= 2):
            continue
        # painel de rótulos: número embaixo de cada rótulo (STARS 282.7K, REPOS 5...) não é menu
        x0 = min(_px(ctx, e["caixa"])[0] for e in L["m"]); x1 = max(_px(ctx, e["caixa"])[0] + _px(ctx, e["caixa"])[2] for e in L["m"])
        nums = [t for t in textos if numero.match(str(t.get("texto")).strip()) and 0 < _px(ctx, t["caixa"])[1] - L["cy"] < 3.5 * L["h"]
                and x0 <= _px(ctx, t["caixa"])[0] + _px(ctx, t["caixa"])[2] / 2 <= x1]
        if len(nums) >= 2:
            break
        n = 0
        for e, ped in divs:
            for k_, (cx_, tx_) in enumerate(ped):
                novo("botao", cx_, tx_, link_menu=True, texto_conf=100, raio_borda=round(cx_[3] * 0.5, 5),
                     revisao="link da barra do site (a linha lida junta foi dividida pelos vãos da imagem)")
                n += 1
            e["ignorar"] = True
            e["revisao"] = "linha da barra do site dividida em %d links (pelos vãos entre as palavras na imagem)" % len(ped)
        n += barra_de_navegacao(ctx, elementos, novo, avisos, so_cy=L["cy"])
        if avisos is not None:
            avisos.append("Barra do site: linha %s (%d item(ns) novos/mudados)." % (" | ".join(str(e.get("texto")) for e in L["m"])[:120], n))
        return n
    return 0


def barra_de_navegacao(ctx, elementos, novo, avisos=None, so_cy=None):
    """Na LINHA de um menu já achado (3 ou mais links na mesma linha), o que mais houver de tinta e não foi marcado:
    palavra que o leitor pulou vira link; desenho pequeno e isolado (lupa, carrinho/sacola, coração, perfil) vira
    botão de ícone; o nome do site à esquerda vira o logo (volta ao topo). Só vale no mesmo fundo liso da barra."""
    import numpy as np
    W, H, tinta, fundo = ctx["W"], ctx["H"], ctx["tinta"], ctx["fundo"]
    def _curto(e):
        t = str(e.get("texto") or "").strip()
        return 2 <= len(t) <= 18 and len(t.split()) <= 3 and not _preco(t) and re.search(r"[A-Za-zÀ-ú]{2}", t)
    anc = [e for e in elementos if e.get("tipo") in ("botao", "texto") and not e.get("ignorar") and e.get("caixa") and _curto(e)
           and e["caixa"][3] * H < 70 and (not e.get("acao") or (so_cy is not None and e.get("acao") == "opcao"))]
    linhas = []
    for e in sorted(anc, key=lambda e: e["caixa"][1] + e["caixa"][3] / 2):
        c = _px(ctx, e["caixa"]); cy = c[1] + c[3] / 2
        for L in linhas:
            if abs(L["cy"] - cy) < 0.6 * max(10.0, min(L["h"], c[3])):
                L["m"].append(e); L["cy"] = float(np.mean([_px(ctx, q["caixa"])[1] + _px(ctx, q["caixa"])[3] / 2 for q in L["m"]]))
                L["h"] = min(L["h"], c[3]); break
        else:
            linhas.append(dict(cy=cy, h=c[3], m=[e]))
    n = 0
    tem_logo = any(e.get("acao") == "topo" and not e.get("ignorar") for e in elementos)
    try:
        import analisador as _A
    except Exception:
        _A = None
    for L in linhas:
        if so_cy is not None and abs(L["cy"] - so_cy) > 0.6 * max(10.0, L["h"]):
            continue                              # (24/11) só a linha da barra do site
        botoes_l = [q for q in L["m"] if q.get("tipo") == "botao"]
        if len(L["m"]) < 3 or len(botoes_l) < 2:
            continue                              # barra = 3 ou mais palavras curtas na linha, 2 delas já são botão/link
        s = float(np.clip(np.median([_px(ctx, q["caixa"])[3] for q in L["m"]]), 12, 44))
        y0, y1 = int(max(0, L["cy"] - 1.3 * s)), int(min(H, L["cy"] + 1.3 * s))
        faixa = tinta[y0:y1]
        if faixa.size == 0 or faixa.mean() > (0.3 if so_cy is not None else 0.2):
            continue                              # a linha passa por cima de foto/desenho: não é barra lisa
        letras = [b for b in _blobs(faixa) if abs(b[1] + b[3] / 2 - (L["cy"] - y0)) < 0.6 * s and 0.3 * s < b[3] < 1.6 * s]
        if len(letras) < 6:
            continue
        hl = float(np.median([b[3] for b in letras]))
        cor_barra = np.median([fundo[int(min(H - 1, max(0, c[1] + c[3] / 2))), int(min(W - 1, max(0, c[0] + c[2] / 2)))].astype(float)
                               for c in (_px(ctx, q["caixa"]) for q in L["m"])], axis=0)
        cand = []
        for b in _blobs(faixa, kx=max(3, int(round(0.55 * hl))) | 1, ky=max(3, int(round(0.4 * hl))) | 1):
            bx, by, bw, bh = b[0], b[1] + y0, b[2], b[3]
            if abs(by + bh / 2 - L["cy"]) > 0.7 * hl or bh < 0.45 * hl or bh > 3.2 * hl or bw < 0.45 * hl or bw > 0.3 * W or bh >= 0.95 * (y1 - y0):
                continue
            m_ = 0.6 * hl
            pts = [(bx - m_, by + bh / 2), (bx + bw + m_, by + bh / 2), (bx + bw / 2, by - m_), (bx + bw / 2, by + bh + m_)]
            cores = [fundo[int(min(H - 1, max(0, py_))), int(min(W - 1, max(0, px_)))].astype(float) for px_, py_ in pts]
            if float(np.linalg.norm(np.median(cores, axis=0) - cor_barra)) > 16:
                continue                          # fundo diferente do da barra (botão pintado, foto ao lado)
            cand.append([bx, by, bw, bh])
        novos_b, letras_soltas = [], []
        for b in cand:
            cn = _nm(ctx, b)
            coberto = False
            for e in elementos:
                if e.get("ignorar") or not e.get("caixa"):
                    continue
                if e.get("tipo") in ("texto", "orbita") and len(re.findall(r"[A-Za-zÀ-ú0-9]", str(e.get("texto") or ""))) <= 2:
                    if _cobre(cn, e["caixa"]) > 0.3:
                        letras_soltas.append((b, e))
                    continue
                if e.get("tipo") in ("texto", "botao", "botao_icone", "campo", "cartao", "info", "deslizante", "chave", "barra_jogo") \
                        and (_cobre(cn, e["caixa"]) > 0.3 or _cobre(e["caixa"], cn) > 0.5) and e["caixa"][2] < 0.6:
                    coberto = True; break
            if not coberto:
                novos_b.append(b)
        if len(novos_b) > 10:
            continue
        eh_palavra = lambda b: b[2] >= 1.8 * hl and b[2] / float(b[3]) >= 1.7
        # palavras da linha (as já marcadas e as novas): ícone colado numa palavra é o desenho dela, não outro botão
        palavras = [_px(ctx, e["caixa"]) for e in elementos if e.get("caixa") and not e.get("ignorar") and e.get("tipo") in ("texto", "botao")
                    and len(str(e.get("texto") or "").strip()) >= 3 and abs(_px(ctx, e["caixa"])[1] + _px(ctx, e["caixa"])[3] / 2 - L["cy"]) < 1.2 * s]
        palavras += [b for b in novos_b if eh_palavra(b)]
        for b in sorted(novos_b, key=lambda b: b[0]):
            bx, by, bw, bh = b
            if eh_palavra(b):
                txt = ""
                if _A is not None:
                    try:
                        lido = _A._ler_linha(ctx["p"], [bx - 0.4 * hl, by - 0.35 * hl, bw + 0.8 * hl, bh + 0.7 * hl])
                        txt = (lido[0] if lido else "").strip()
                    except Exception:
                        txt = ""
                if len(txt.split()) > 3:
                    continue
                novo("botao", _nm(ctx, [bx - 0.2 * hl, by - 0.3 * hl, bw + 0.4 * hl, bh + 0.6 * hl]), txt or "item do menu", link_menu=True, texto_conf=100,
                     revisao="palavra na linha do menu que o leitor de texto pulou: link do menu (achada pela tinta da imagem)")
                n += 1
            else:
                if bh < 0.6 * hl or bw / float(bh) > 1.9 or bh / float(bw) > 1.9:
                    continue
                colado = any(q is not b and abs((q[1] + q[3] / 2) - (by + bh / 2)) < 1.2 * hl and
                             (-0.3 * hl <= bx - (q[0] + q[2]) < 0.9 * hl or -0.3 * hl <= q[0] - (bx + bw) < 0.9 * hl) for q in palavras)
                if colado:
                    continue
                m_ = 0.25 * max(bw, bh)
                novo("botao_icone", _nm(ctx, [bx - m_, by - m_, bw + 2 * m_, bh + 2 * m_]), "",
                     revisao="desenho pequeno e isolado na linha do menu (lupa, carrinho, coração, perfil...): botão de ícone")
                for b2, e2 in letras_soltas:
                    if b2 is b and not _fixo(e2):
                        e2["ignorar"] = True
                        e2["revisao"] = "era um ícone do menu lido como letra (%s): virou botão de ícone" % (e2.get("texto") or "")
                n += 1
        x_prim = min(q["caixa"][0] for q in botoes_l)
        for q in L["m"]:
            if q.get("tipo") != "texto" or _fixo(q) or q["caixa"][0] < x_prim:
                continue
            if so_cy is not None and any(c_.get("tipo") == "campo" and not c_.get("ignorar") and c_.get("caixa") and _cobre(q["caixa"], c_["caixa"]) > 0.5 for c_ in elementos):
                continue                          # (24/11) texto de dentro da caixa de busca não é link
            c = _px(ctx, q["caixa"])
            cor_q = fundo[int(min(H - 1, max(0, c[1] + c[3] / 2))), int(min(W - 1, max(0, c[0] + c[2] / 2)))].astype(float)
            if float(np.linalg.norm(cor_q - cor_barra)) > 16:
                continue
            q["tipo"] = "botao"; q["link_menu"] = True
            q.setdefault("raio_borda", round(q["caixa"][3] * 0.5, 5))
            q["revisao"] = "palavra curta na linha do menu (entre os links): link do menu"
            n += 1
        # logo: o texto mais à esquerda da linha, antes do primeiro link
        if not tem_logo:
            cand_l = [e for e in elementos if e.get("tipo") == "texto" and e.get("caixa") and e["caixa"][0] + e["caixa"][2] <= x_prim + 0.005
                      and (not e.get("ignorar") or e.get("aprendido"))
                      and e["caixa"][0] < 0.4 and 3 <= len(str(e.get("texto") or "").strip()) <= 30 and len(str(e.get("texto")).split()) <= 3
                      and abs(_px(ctx, e["caixa"])[1] + _px(ctx, e["caixa"])[3] / 2 - L["cy"]) < 1.2 * s and not _fixo(e)
                      and not any(_clicavel(q) and _cobre(e["caixa"], q["caixa"]) > 0.3 for q in elementos)]
            if cand_l:
                lg = min(cand_l, key=lambda e: e["caixa"][0])
                x, y, w, h = lg["caixa"]
                nome_l = lg.get("texto") or ""
                if re.search(r"[^A-Za-zÀ-ú0-9 .+\-]", nome_l):
                    nome_l = "logo"
                novo("botao", [max(0.0, x - 0.004), max(0.0, y - 0.004), w + 0.008, h + 0.008], nome_l, acao="topo", manter_desenho=True,
                     revisao="nome do site à esquerda do menu: vira o logo (volta ao topo)")
                tem_logo = True
                n += 1
    return n


def menu_tres_barras(ctx, elementos, novo):
    """ícone de menu pela FORMA: 3 barrinhas deitadas, da mesma largura, uma embaixo da outra com o mesmo espaço."""
    import cv2
    W, H = ctx["W"], ctx["H"]
    nlab, _, st, _ = cv2.connectedComponentsWithStats(ctx["tinta"], connectivity=8)
    barras = [s for s in st[1:] if 14 <= s[2] <= 95 and s[3] >= 2 and s[2] >= 3.2 * s[3] and s[4] >= 0.6 * s[2] * s[3]]
    barras.sort(key=lambda s: (s[0], s[1]))
    n, usados = 0, set()
    for i, a in enumerate(barras):
        if i in usados:
            continue
        col = sorted([j for j, b in enumerate(barras) if j not in usados and abs(b[0] - a[0]) < 0.15 * a[2] and abs(b[2] - a[2]) < 0.2 * a[2]],
                     key=lambda j: barras[j][1])
        extra = []
        if len(col) > 3 and FORMA_23NOV.get("setas2"):
            # (24/11, item 16) a sombra de cada barrinha vira uma linha mais curta no meio: ficam as 3 mais largas
            wmax = max(barras[j][2] for j in col)
            extra = [j for j in col if barras[j][2] < 0.92 * wmax]
            col = [j for j in col if barras[j][2] >= 0.92 * wmax]
        if len(col) != 3:
            continue                              # 4 ou mais linhas iguais: é lista/texto, não o ícone de menu
        t = [barras[j] for j in col]
        if extra and not all(t[0][1] < barras[j][1] < t[2][1] for j in extra):
            continue
        p1, p2 = t[1][1] - t[0][1], t[2][1] - t[1][1]
        if not (0.15 * a[2] <= p1 <= 0.6 * a[2] and abs(p1 - p2) <= 0.25 * max(p1, p2) + 1):
            continue
        x0, y0 = min(b[0] for b in t), t[0][1]
        x1, y1 = max(b[0] + b[2] for b in t), t[2][1] + t[2][3]
        m_ = int(0.45 * (x1 - x0))
        viz = ctx["tinta"][max(0, y0 - m_):min(H, y1 + m_), max(0, x0 - m_):min(W, x1 + m_)]
        if viz.sum() - sum(int(b[4]) for b in t) - sum(int(barras[j][4]) for j in extra) > 0.06 * viz.size:
            continue                              # tem mais tinta em volta: não está isolado
        usados.update(col); usados.update(extra)
        cn = _nm(ctx, [x0 - 0.3 * (x1 - x0), y0 - 0.3 * (x1 - x0), 1.6 * (x1 - x0), (y1 - y0) + 0.6 * (x1 - x0)])
        if any(_clicavel(e) and (_cobre(cn, e["caixa"]) > 0.3 or _cobre(e["caixa"], cn) > 0.5) and e["caixa"][2] * e["caixa"][3] < 6 * cn[2] * cn[3] for e in elementos):
            continue
        novo("botao_icone", cn, "menu", revisao="3 barrinhas iguais uma embaixo da outra: ícone de menu (botão)")
        n += 1
    return n


def setas_pela_forma(ctx, elementos, novo):
    """SETA pela FORMA (não pelo texto lido): desenho pequeno e isolado, igual em cima e embaixo e diferente dos lados
    ( < > ← → ). Vale quando está dentro de uma bolinha/anel (botão redondo), quando é seta com haste, ou quando há o
    par esquerda/direita na mesma altura (carrossel). Devolve as setas (novas e as que já eram botão)."""
    import numpy as np
    W, H, tinta, lab = ctx["W"], ctx["H"], ctx["tinta"], ctx["lab"].astype(np.float32)

    def abre(parte):
        ls = np.where(parte.any(axis=1))[0]
        return float(ls[-1] - ls[0]) if len(ls) else 0.0
    achadas = []
    for bx, by, bw, bh in _blobs(tinta, kx=3, ky=3):
        s = max(bw, bh)
        # (24/11) seta com haste comprida ("→" fino de 80 px na tela ampliada) também vale
        longa = FORMA_23NOV.get("setas2") and bw >= 1.4 * bh and bw >= 30
        if s < 12 or s > (96 if longa else 64) or min(bw, bh) < (0.3 if longa else 0.4) * s or bx < 2 or by < 2 or bx + bw > W - 2 or by + bh > H - 2:
            continue
        m = tinta[by:by + bh, bx:bx + bw].astype(bool)
        if m.mean() > 0.55 or m.mean() < 0.12:
            continue
        iou_v = (m & m[::-1]).sum() / float(max(1, (m | m[::-1]).sum()))
        iou_h = (m & m[:, ::-1]).sum() / float(max(1, (m | m[:, ::-1]).sum()))
        # lado da ponta: na divisa (< >) a ponta é o lado mais "fechado"; na seta com haste a cabeça é o lado mais aberto
        t3 = max(1, bw // 3)
        ab_e, ab_d = abre(m[:, :t3]), abre(m[:, -t3:])
        meio = float(m[max(0, bh // 2 - 1):bh // 2 + 2].any(axis=0).mean())
        haste = meio > 0.85 and bw >= (0.9 if FORMA_23NOV.get("setas2") else 1.25) * bh
        if iou_v < 0.55 or iou_h > (0.7 if haste and s >= 24 and FORMA_23NOV.get("setas2") else 0.5):
            continue
        if abs(ab_e - ab_d) < 0.25 * bh:
            continue
        direita = (ab_d > ab_e) if haste else (ab_d < ab_e)
        cx, cy = bx + bw / 2.0, by + bh / 2.0
        e2_ = int(0.9 * s)
        Lz = lab[max(0, by - e2_):min(H, by + bh + e2_), max(0, bx - e2_):min(W, bx + bw + e2_), 0].copy()
        fz = ctx["fundo"][max(0, by - e2_):min(H, by + bh + e2_), max(0, bx - e2_):min(W, bx + bw + e2_), 0].astype(np.float32)
        p80 = float(np.percentile(np.abs(Lz - fz), 80))
        textura = p80 > 9 and float(np.std(fz)) > 14
        # bolinha pintada em volta (o desenho está num disco de outra cor) ou anel desenhado em volta
        d4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
        perto = [lab[int(np.clip(cy + dy * 0.85 * s, 0, H - 1)), int(np.clip(cx + dx * 0.85 * s, 0, W - 1))] for dx, dy in d4]
        longe = [lab[int(np.clip(cy + dy * 2.6 * s, 0, H - 1)), int(np.clip(cx + dx * 2.6 * s, 0, W - 1))] for dx, dy in d4]
        disco = float(np.std(np.array(perto), axis=0).max()) < 10 and sum(1 for a_, b_ in zip(perto, longe) if float(np.linalg.norm(a_ - b_)) > 18) >= 2
        if disco and FORMA_23NOV.get("setas2"):
            # (24/11: brilho no lábio e miolo de flor viravam "seta numa bolinha") bolinha de verdade é REDONDA: a cor
            # do miolo acaba na mesma distância do centro em todas as 8 direções
            cor0 = np.mean(np.array(perto), axis=0)
            raios_d = []
            for k in range(8):
                ux, uy = np.cos(k * np.pi / 4), np.sin(k * np.pi / 4)
                for r_ in np.arange(0.85 * s, 3.2 * s, 1.0):
                    px_, py_ = int(round(cx + ux * r_)), int(round(cy + uy * r_))
                    if not (0 <= px_ < W and 0 <= py_ < H):
                        break
                    if float(np.linalg.norm(lab[py_, px_] - cor0)) > 15:
                        raios_d.append(r_); break
            disco = len(raios_d) >= 7 and (max(raios_d) - min(raios_d)) <= 0.35 * float(np.mean(raios_d)) + 2
        anel, raios = 0, []
        for k in range(8):
            ux, uy = np.cos(k * np.pi / 4), np.sin(k * np.pi / 4)
            for r_ in np.arange(0.75 * s, 2.3 * s, 1.0):
                px_, py_ = int(round(cx + ux * r_)), int(round(cy + uy * r_))
                if not (0 <= px_ < W and 0 <= py_ < H):
                    break
                if tinta[py_, px_]:
                    anel += 1; raios.append(r_); break
        redondo = bool(disco or anel >= 7)
        if FORMA_23NOV.get("setas2") and not disco and anel >= 7:
            # (24/11) anel de verdade: a tinta em volta está na MESMA distância (num parágrafo ela está em qualquer lugar)
            redondo = bool(max(raios) - min(raios) <= 0.45 * s)
        e_ = int(0.4 * s)
        viz = tinta[max(0, by - e_):min(H, by + bh + e_), max(0, bx - e_):min(W, bx + bw + e_)]
        # (24/11) o anel da bolinha em volta da seta encosta na margem: não é vizinho de letra
        if viz.sum() - m.sum() > (0.07 if redondo and FORMA_23NOV.get("setas2") else 0.04) * viz.size:
            continue                              # tem vizinho colado: é letra de uma palavra
        if textura and not FORMA_23NOV.get("setas2"):
            continue                              # entorno cheio de textura: pedaço de foto, não seta
        if FORMA_23NOV.get("setas2") and not disco:
            # (24/11, tela 321: "→" no meio do parágrafo) seta de verdade não tem palavra colada dos lados
            fx = int(0.6 * s)
            lados_ = [tinta[by:by + bh, max(0, bx - fx):bx], tinta[by:by + bh, bx + bw:min(W, bx + bw + fx)]]
            if any(l_.size and l_.mean() > 0.05 for l_ in lados_):
                continue
        if FORMA_23NOV.get("setas2") and haste and not redondo and p80 > 12:
            continue                              # (24/11) "seta com haste" no meio de foto (brilho, nuvem): entorno cheio de tinta
        achadas.append(dict(b=[bx, by, bw, bh], s=s, cx=cx, cy=cy, direita=direita, haste=haste, disco=redondo, textura=textura,
                            limpa=iou_v >= 0.8 and iou_h <= 0.35))
    setas = []
    for a in achadas:
        irma = lambda b: b is not a and abs(b["cy"] - a["cy"]) < 0.5 * a["s"] and 0.6 < b["s"] / a["s"] < 1.6 and b["direita"] != a["direita"]
        par = any(irma(b) and abs(b["cx"] - a["cx"]) > 0.2 * W for b in achadas)
        vizinha = any(irma(b) and abs(b["cx"] - a["cx"]) < 4 * a["s"] and b["haste"] and a["haste"] for b in achadas)
        if a.get("textura") and not (par and a["limpa"]):
            continue                              # (24/11) em cima de foto: só o par esquerda/direita bem desenhado (carrossel)
        if not (a["disco"] or a["haste"] or par or vizinha):
            continue
        r_ = (1.25 if a["disco"] else 0.8) * a["s"]
        cn = _nm(ctx, [a["cx"] - r_, a["cy"] - r_, 2 * r_, 2 * r_])
        cn = [max(0.0, cn[0]), max(0.0, cn[1]), min(cn[2], 1 - max(0.0, cn[0])), min(cn[3], 1 - max(0.0, cn[1]))]
        nucleo = _nm(ctx, a["b"])
        ja = [e for e in elementos if _clicavel(e) and _cobre(nucleo, e["caixa"]) > 0.5 and (e.get("tipo") != "cartao" or e["caixa"][2] * e["caixa"][3] < 12 * cn[2] * cn[3])]
        if ja:
            for e in ja:                          # já é botão (ou está dentro de um botão com texto): só anota a direção
                if e.get("tipo") == "botao_icone" and not _fixo(e) and not e.get("seta"):
                    e["seta"] = 1 if a["direita"] else -1
                    setas.append(e)
            continue
        if any(e.get("tipo") == "texto" and not e.get("ignorar") and e.get("caixa") and len(str(e.get("texto") or "").strip()) >= 3
               and _cobre(nucleo, e["caixa"]) > 0.5 for e in elementos):
            continue                              # está dentro de um texto lido (letra)
        if FORMA_23NOV.get("setas2"):
            # (24/11, item 8: "Shop Now →") seta na ponta de uma faixa pintada com texto (o leitor viu a faixa como "info"):
            # a faixa inteira é o botão; a seta é o desenho dele, não outro botão
            faixa = [e for e in elementos if e.get("tipo") == "info" and not e.get("ignorar") and not _fixo(e) and e.get("caixa")
                     and _cobre(nucleo, e["caixa"]) > 0.6 and e["caixa"][2] >= 2.5 * e["caixa"][3] * ctx["H"] / float(ctx["W"])
                     and e["caixa"][3] * ctx["H"] < 3.5 * a["s"] and e["caixa"][2] < 0.6]
            if faixa:
                e = faixa[0]
                e["tipo"] = "botao"
                e["texto"] = (e.get("texto") or "").strip() or "botão"
                e["revisao"] = "faixa pintada com seta na ponta (→): é um botão (a seta é o desenho dele)"
                continue
        setas.append(novo("botao_icone", cn, "próximo" if a["direita"] else "anterior", seta=1 if a["direita"] else -1,
                          revisao="seta achada pela forma (%s): botão de %s" % ("dentro de uma bolinha" if a["disco"] else "com haste" if a["haste"] else "par esquerda/direita",
                                                                                "próximo" if a["direita"] else "anterior")))
    return setas


def fotos_em_fileira(ctx):
    """retângulos cheios de desenho (fotos ou cartões com moldura) do MESMO tamanho, 2 ou mais na mesma linha ou
    coluna. Devolve grupos [[caixa px, ...], ...]."""
    import cv2
    import numpy as np
    W, H = ctx["W"], ctx["H"]
    g = np.zeros((H, W), np.float32)
    for k in range(3):
        c_ = ctx["lab"][:, :, k].astype(np.float32)
        g = np.maximum(g, np.abs(cv2.Sobel(c_, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(c_, cv2.CV_32F, 0, 1)))
    m = cv2.morphologyEx((g > 40).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    ret = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        if w < 0.07 * W or h < 0.07 * W or w > 0.62 * W or not (0.4 < w / float(h) < 2.6):
            continue
        if cv2.contourArea(c) < 0.8 * w * h:
            continue
        ret.append([x, y, w, h])
    grupos, usados = [], set()
    for i, a in enumerate(ret):
        if i in usados:
            continue
        iguais = [j for j, b in enumerate(ret) if j not in usados and abs(b[2] - a[2]) < 0.15 * a[2] and abs(b[3] - a[3]) < 0.15 * a[3]]
        grade = {i}
        mudou = True
        while mudou:                              # grade: mesma linha OU mesma coluna de alguma do grupo
            mudou = False
            for j in iguais:
                if j not in grade and any(abs(ret[j][1] - ret[q][1]) < 0.12 * a[3] or abs(ret[j][0] - ret[q][0]) < 0.12 * a[2] for q in grade):
                    grade.add(j); mudou = True
        if len(grade) >= 2:
            cel = [ret[j] for j in grade]
            if FORMA_23NOV.get("grade_completa") and len(cel) >= 3:
                cel += _celulas_que_faltam(cel, m, W, H)
            grupos.append(sorted(cel, key=lambda b: (b[1] // max(1, a[3] // 2), b[0])))
            usados.update(grade)
    if FORMA_23NOV.get("quadros_claros"):
        qs = [q for q in _quadros_claros(ctx) if not any(_iou_(_nm(ctx, q), _nm(ctx, b)) > 0.3 for g_ in grupos for b in g_)]
        while qs:
            a = qs.pop(0)
            g_ = [a] + [b for b in qs if abs(b[2] - a[2]) < 0.15 * a[2] and abs(b[3] - a[3]) < 0.15 * a[3]
                        and (abs(b[0] - a[0]) < 0.12 * a[2] or abs(b[1] - a[1]) < 0.12 * a[3])]
            qs = [b for b in qs if b not in g_]
            if len(g_) >= 2:
                grupos.append(sorted(g_, key=lambda b: (b[1], b[0])))
    return grupos


def _quadros_claros(ctx):
    """(25/11, item 13: as 3 miniaturas da galeria ficam em cima da foto de fundo, sem contorno fechado) foto com
    MOLDURA CLARA em volta (anel branco nas 4 bordas, miolo com desenho), em px da imagem de trabalho."""
    import cv2
    import numpy as np
    W, H = ctx["W"], ctx["H"]
    hsv = cv2.cvtColor(ctx["p"], cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 2] > 215) & (hsv[..., 1] < 45)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = [int(v) for v in st[i]]
        if w < 0.07 * W or h < 0.07 * W or w > 0.5 * W or not (0.4 < w / float(h) < 2.6) or a > 0.3 * w * h:
            continue
        sub = lab[y:y + h, x:x + w] == i
        lados = [sub[:4].any(axis=0).mean(), sub[-4:].any(axis=0).mean(), sub[:, :4].any(axis=1).mean(), sub[:, -4:].any(axis=1).mean()]
        if min(lados) < 0.85:
            continue
        mi = ctx["p"][y + h // 6:y + h - h // 6, x + w // 6:x + w - w // 6]
        if float(mi.std()) < 25:
            continue                              # miolo liso: é um quadro vazio/painel, não foto
        out.append([x, y, w, h])
    return out


def _celulas_que_faltam(cel, borda, W, H):
    """(25/11, item 6: a foto da floresta escura não fecha contorno) numa GRADE de fotos do mesmo tamanho (2 ou mais
    linhas e 2 ou mais colunas), a casa vazia no cruzamento de uma linha com uma coluna é mais uma foto quando tem
    desenho dentro (tanta borda quanto as outras fotos da grade)."""
    import numpy as np
    w_ = int(np.median([b[2] for b in cel])); h_ = int(np.median([b[3] for b in cel]))
    def agrupa(vals, tol):
        out = []
        for v in sorted(vals):
            if out and v - out[-1][-1] < tol:
                out[-1].append(v)
            else:
                out.append([v])
        return [int(np.median(g)) for g in out]
    ys, xs = agrupa([b[1] for b in cel], 0.12 * h_), agrupa([b[0] for b in cel], 0.12 * w_)
    if len(ys) < 2 or len(xs) < 2 or len(ys) * len(xs) > 12:
        return []
    dens = lambda b: float(borda[b[1]:b[1] + b[3], b[0]:b[0] + b[2]].mean())
    ref = float(np.median([dens(b) for b in cel]))
    novas = []
    for y in ys:
        for x in xs:
            if any(abs(b[0] - x) < 0.12 * w_ and abs(b[1] - y) < 0.12 * h_ for b in cel):
                continue
            b = [x, y, w_, h_]
            if x < 0 or y < 0 or x + w_ > W or y + h_ > H:
                continue
            if dens(b) >= 0.5 * ref and dens(b) > 0.05:
                novas.append(b)
    return novas


def cartoes_e_fotos(ctx, elementos, novo, setas=()):
    """(23/11, doug) foto de produto/joia é link; o CARTÃO inteiro (foto + nome + preço) é um link só, com o coração
    separado; foto de galeria amplia; fileira de fotos com setas é CARROSSEL (a seta troca a foto)."""
    import numpy as np
    W, H = ctx["W"], ctx["H"]
    textos = [t for t in elementos if t.get("tipo") in ("texto", "botao") and t.get("caixa") and (t.get("texto") or "").strip()
              and (not t.get("ignorar") or t.get("aprendido")) and not t.get("origem_ui") and t["caixa"][2] * t["caixa"][3] < 0.05]
    n, cartoes = 0, []
    k_car = [sum(1 for e in elementos if str(e.get("grupo") or "").startswith("car"))]

    def cartao(cn, nome, acao, motivo, **kw):
        cn = [round(float(v), 5) for v in cn]
        for e in elementos:
            if e.get("tipo") == "cartao" and e.get("caixa") and not e.get("ignorar") and _iou_(e["caixa"], cn) > 0.5:
                if not _fixo(e) and not e.get("acao"):
                    e["acao"] = acao; e["revisao"] = motivo; e.update(kw)
                    if nome and len(str(e.get("texto") or "").strip()) < 3:
                        e["texto"] = nome
                return e
        # botão/ícone sem texto que o detector antigo pôs em cima da foto: o cartão fica no lugar dele
        for e in elementos:
            if e.get("tipo") in ("botao", "botao_icone") and e.get("caixa") and not e.get("ignorar") and not _fixo(e) and not e.get("origem_ui") \
                    and not (e.get("texto") or "").strip() and _cobre(e["caixa"], cn) > 0.6 and e["caixa"][2] * e["caixa"][3] > 0.25 * cn[2] * cn[3]:
                e["ignorar"] = True
                e["revisao"] = "era a foto de um cartão (sem texto): o cartão inteiro virou o clique"
        return novo("cartao", cn, nome, acao=acao, revisao=motivo, **kw)

    if FORMA_23NOV.get("fotos"):
        for grupo in fotos_em_fileira(ctx):
            cs = [_nm(ctx, b) for b in grupo]
            if any(e.get("tipo") in ("campo", "deslizante", "chave") and _clicavel(e) and _cobre(e["caixa"], c) > 0.5 for c in cs for e in elementos):
                continue
            info = []
            for c in cs:
                dentro = [t for t in textos if _dentro(t["caixa"][0] + t["caixa"][2] / 2, t["caixa"][1] + t["caixa"][3] / 2, c)]
                abaixo = [t for t in textos if c[0] - 0.02 <= t["caixa"][0] + t["caixa"][2] / 2 <= c[0] + c[2] + 0.02
                          and 0 <= t["caixa"][1] - (c[1] + c[3]) < 0.45 * c[3] and t["caixa"][2] <= 1.25 * c[2] and len(str(t["texto"]).split()) <= 4]
                info.append((dentro, abaixo))
            com_texto = sum(1 for d_, a_ in info if d_ or a_)
            if max([sum(len(str(t["texto"]).split()) for t in d_) for d_, a_ in info] or [0]) > 14:
                continue                          # quadro de texto (parágrafo dentro), não cartão de produto
            linha_unica = max(c[1] for c in cs) - min(c[1] for c in cs) < 0.5 * cs[0][3]
            lado = [s for s in setas if s.get("caixa") and not s.get("grupo")
                    and min(c[1] for c in cs) - 0.02 <= s["caixa"][1] + s["caixa"][3] / 2 <= max(c[1] + c[3] for c in cs) + 0.02]
            carro = bool(FORMA_23NOV.get("carrossel") and linha_unica and lado and len(cs) >= 2)
            gid = None
            if carro:
                k_car[0] += 1; gid = "car%d" % k_car[0]
                for s in lado:
                    s["acao"], s["grupo"] = "carrossel", gid
                    s["revisao"] = (s.get("revisao") or "") + "; seta do carrossel %s (troca a foto)" % gid
            kw = dict(grupo=gid) if gid else {}
            if com_texto >= max(2, len(cs) - 1) and not carro:
                for c, (d_, a_) in zip(cs, info):
                    if not (d_ or a_):
                        continue
                    tt = d_ + a_
                    nome = max(tt, key=lambda q: (not _preco(q["texto"]), len(q["texto"])))["texto"]
                    y1 = max([c[1] + c[3]] + [t["caixa"][1] + t["caixa"][3] for t in a_])
                    cartoes.append(cartao([c[0], c[1], c[2], y1 - c[1]], nome, "link",
                                          "cartão repetido (%d iguais lado a lado: foto e nome): o cartão inteiro é um link" % len(cs)))
                    n += 1
            elif len(cs) >= 3 or carro:
                for j, c in enumerate(cs):
                    cartoes.append(cartao(c, "foto %d" % (j + 1), "ampliar", ("foto de um carrossel (%d fotos com seta): amplia ao clicar, a seta troca a foto" if gid else
                                                                              "foto de uma galeria (%d do mesmo tamanho): amplia ao clicar") % len(cs), **kw))
                    n += 1
    if FORMA_23NOV.get("quadros_claros"):
        # (25/11, item 13) desenho sem texto que o detector antigo pôs DENTRO da foto da galeria: o clique é a foto
        for e in elementos:
            if e.get("tipo") in ("botao", "botao_icone") and e.get("caixa") and not e.get("ignorar") and not _fixo(e) and not e.get("origem_ui")                     and not (e.get("texto") or "").strip() and any(c_.get("acao") == "ampliar" and _cobre(e["caixa"], c_["caixa"]) > 0.9 for c_ in cartoes):
                e["ignorar"] = True
                e["revisao"] = "desenho sem texto dentro da foto da galeria: o clique é a foto (amplia)"
    if FORMA_23NOV.get("precos"):
        precos = [t for t in textos if _preco(t["texto"])]
        usados = set()
        for t in precos:
            if id(t) in usados:
                continue
            fila = sorted([q for q in precos if id(q) not in usados and abs((q["caixa"][1] + q["caixa"][3] / 2) - (t["caixa"][1] + t["caixa"][3] / 2)) < 0.6 * max(t["caixa"][3], q["caixa"][3])],
                          key=lambda q: q["caixa"][0])
            if len(fila) < 2:
                continue
            cen = [q["caixa"][0] + q["caixa"][2] / 2 for q in fila]
            passo = float(np.median(np.diff(cen)))
            if passo < 0.12 or any(abs(d - passo) > 0.3 * passo for d in np.diff(cen)):
                continue
            usados.update(id(q) for q in fila)
            for q in fila:
                cxq = q["caixa"][0] + q["caixa"][2] / 2
                # o centro do cartão é o do NOME em cima do preço (o preço pode estar alinhado à esquerda)
                nomes = [u for u in textos if u is not q and not _preco(u["texto"]) and 0 < q["caixa"][1] - u["caixa"][1] < 4 * q["caixa"][3] + 0.03
                         and abs((u["caixa"][0] + u["caixa"][2] / 2) - cxq) < 0.45 * passo and u["caixa"][2] < 0.95 * passo]
                nome = max(nomes, key=lambda u: u["caixa"][1]) if nomes else None
                if any(e.get("tipo") == "cartao" and not e.get("ignorar") and e.get("acao") and _dentro(cxq, q["caixa"][1] + q["caixa"][3] / 2, e["caixa"]) for e in elementos):
                    continue
                x0, x1 = max(0.0, cxq - 0.47 * passo), min(1.0, cxq + 0.47 * passo)
                if nome:
                    cn_ = nome["caixa"][0] + nome["caixa"][2] / 2
                    x0, x1 = max(0.0, cn_ - 0.47 * passo), min(1.0, cn_ + 0.47 * passo)
                y_base = (nome or q)["caixa"][1]
                teto = y_base - (1.35 if nome else 1.7) * passo * W / float(H)
                acima = [u["caixa"][1] + u["caixa"][3] for u in elementos if u.get("caixa") and not u.get("ignorar") and u.get("tipo") in ("texto", "botao", "campo")
                         and (u.get("texto") or "").strip() and u["caixa"][1] + u["caixa"][3] < y_base - 0.2 * passo * W / float(H)
                         and u["caixa"][0] < x1 and u["caixa"][0] + u["caixa"][2] > x0 and len(str(u.get("texto"))) >= 3 and u["caixa"][2] * u["caixa"][3] < 0.05]
                y0 = max([teto, 0.0] + acima)
                y1 = q["caixa"][1] + q["caixa"][3] * 1.3
                if y1 - y0 < 0.3 * passo * W / float(H):
                    continue
                cartoes.append(cartao([x0, y0 + 0.004, x1 - x0, y1 - y0 - 0.004], (nome or q)["texto"], "link",
                                      "cartão de produto (foto + nome + preço, %d lado a lado): o cartão inteiro é um link" % len(fila)))
                n += 1
    # dentro de cartão: o nome/preço que tinha virado botão solto volta a ser texto (o clique é o cartão)
    for e in cartoes:
        for q in elementos:
            if q is e or q.get("tipo") != "botao" or q.get("ignorar") or _fixo(q) or not q.get("caixa") or q.get("acao") == "topo":
                continue
            rv = str(q.get("revisao") or "")
            if _cobre(q["caixa"], e["caixa"]) > 0.7 and ("fileira" in rv or "opção do grupo" in rv or "botão irmão" in rv or _preco(q.get("texto"))
                                                         or (FORMA_23NOV.get("rotulo_no_cartao") and rv.startswith("achado pela identificação") and len(str(q.get("texto") or "").split()) <= 3)) \
                    and not any(_norm(q.get("texto")).startswith(c_) for c_ in CHAMADA):
                if q.get("origem_ui") and str(q.get("id", "")).startswith("ob"):
                    q["ignorar"] = True
                else:
                    q["tipo"] = "texto"
                for k_ in ("acao", "grupo", "escolhido", "link_menu"):
                    q.pop(k_, None)
                q["revisao"] = "nome/preço dentro de um cartão: o clique é o cartão inteiro"
    # coração (ou outro ícone) no canto de cima do cartão: botão separado, quando se repete em 2 ou mais cartões
    if FORMA_23NOV.get("coracao") and len(cartoes) >= 2:
        achados = []
        for e in cartoes:
            x, y, w, h = _px(ctx, e["caixa"])
            for lado_ in ("d", "e"):
                rx0 = int(max(0, x + (0.6 * w if lado_ == "d" else 0))); rx1 = int(min(W, x + (w if lado_ == "d" else 0.4 * w)))
                ry0, ry1 = int(max(0, y - 0.03 * w)), int(min(H, y + min(0.4 * h, 0.5 * w)))
                reg = ctx["tinta"][ry0:ry1, rx0:rx1]
                if reg.size == 0:
                    continue
                for b in _blobs(reg, kx=5, ky=5):
                    s = max(b[2], b[3])
                    if not (0.05 * w <= s <= 0.3 * w and s >= 10 and min(b[2], b[3]) >= 0.55 * s):
                        continue
                    if b[0] <= 1 or b[1] <= 1 or b[0] + b[2] >= reg.shape[1] - 1 or b[1] + b[3] >= reg.shape[0] - 1:
                        continue                  # encosta na borda da região: é pedaço da foto
                    bx, by = rx0 + b[0], ry0 + b[1]
                    if min(bx - x, x + w - (bx + b[2])) < 0.03 * w:
                        continue
                    e2_ = int(0.5 * s)
                    viz = ctx["tinta"][max(0, by - e2_):min(H, by + b[3] + e2_), max(0, bx - e2_):min(W, bx + b[2] + e2_)]
                    if viz.sum() - ctx["tinta"][by:by + b[3], bx:bx + b[2]].sum() > 0.03 * viz.size:
                        continue                  # tem desenho colado: é pedaço da foto, não um ícone solto
                    achados.append((e, lado_, (bx + b[2] / 2 - x) / w, (by + b[3] / 2 - y) / w, [bx, by, b[2], b[3]], s / w))
        feitos = []
        for a in achados:
            iguais = [b for b in achados if b[0] is not a[0] and b[1] == a[1] and abs(b[2] - a[2]) < 0.07 and abs(b[3] - a[3]) < 0.07 and 0.6 < b[5] / a[5] < 1.6]
            if not iguais:
                continue
            bx, by, bw, bh = a[4]
            m_ = 0.35 * max(bw, bh)
            cn = _nm(ctx, [bx - m_, by - m_, bw + 2 * m_, bh + 2 * m_])
            if any(q is not a[0] and _clicavel(q) and q.get("tipo") != "cartao" and (_cobre(cn, q["caixa"]) > 0.4 or _cobre(q["caixa"], cn) > 0.5) for q in elementos):
                continue
            if any(_iou_(cn, f_) > 0.2 for f_ in feitos):
                continue
            feitos.append(cn)
            novo("botao_icone", cn, "favoritar", revisao="ícone no canto de cima do cartão, repetido nos cartões iguais (coração): botão separado do cartão")
            n += 1
    return n


def carrossel_pelas_setas(ctx, elementos, novo, setas):
    """(24/11, item 16: pratos com seta dos dois lados) PAR de setas (← na esquerda, → na direita, mesma altura) com
    FOTOS entre elas: é um carrossel. Cada foto (faixa de colunas cheias de desenho entre as setas) vira um cartão que
    amplia, e as setas trocam as fotos do mesmo grupo (ação "carrossel" do gerador). Só quando há 2 ou mais fotos (uma
    foto só, do tamanho da tela, é o banner com setas: as setas já são botão)."""
    import cv2
    import numpy as np
    W, H = ctx["W"], ctx["H"]
    sts = [s for s in setas if s.get("caixa") and not s.get("ignorar") and s.get("seta") and not s.get("grupo")]
    if len(sts) < 2:
        return 0
    g = np.zeros((H, W), np.float32)
    for k in range(3):
        c_ = ctx["lab"][:, :, k].astype(np.float32)
        g = np.maximum(g, np.abs(cv2.Sobel(c_, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(c_, cv2.CV_32F, 0, 1)))
    borda = (g > 40).astype(np.float32)
    n = 0
    k_car = sum(1 for e in elementos if str(e.get("grupo") or "").startswith("car"))
    usadas = set()
    for a in sts:
        for b in sts:
            if id(a) in usadas or id(b) in usadas or a.get("seta") != -1 or b.get("seta") != 1:
                continue
            ca, cb = _px(ctx, a["caixa"]), _px(ctx, b["caixa"])
            cya, cyb = ca[1] + ca[3] / 2, cb[1] + cb[3] / 2
            s = max(ca[3], cb[3])
            if abs(cya - cyb) > 0.5 * s or cb[0] - ca[0] < 0.4 * W:
                continue
            xa, xb = int(ca[0] + ca[2] / 2), int(cb[0] + cb[2] / 2)
            cy = int((cya + cyb) / 2)
            # altura das fotos: sobe e desce enquanto a linha (entre as setas) tem desenho
            dens = lambda yy: float(borda[yy, xa:xb].mean())
            if dens(cy) < 0.15:
                continue
            y0 = cy
            while y0 > 0 and dens(y0 - 1) >= 0.12:
                y0 -= 1
            y1 = cy
            while y1 < H - 1 and dens(y1 + 1) >= 0.12:
                y1 += 1
            if y1 - y0 < 2.5 * s:
                continue
            # vão entre as fotos: coluna LISA de cima a baixo (o desvio da luz na coluna quase zero)
            sd = ctx["lab"][y0:y1 + 1, xa:xb, 0].astype(np.float32).std(axis=0)
            col = sd > 0.3 * float(np.median(sd))
            runs, ini = [], None
            for i, v in enumerate(list(col) + [False]):
                if v and ini is None:
                    ini = i
                elif not v and ini is not None:
                    runs.append([ini, i]); ini = None
            fotos = []
            for r0, r1 in runs:
                if fotos and r0 - fotos[-1][1] < 0.004 * W:
                    fotos[-1][1] = r1
                else:
                    fotos.append([r0, r1])
            fotos = [f for f in fotos if f[1] - f[0] >= 0.12 * W]
            if len(fotos) < 2 or any(f[1] - f[0] > 0.6 * W for f in fotos):
                continue
            k_car += 1
            gid = "car%d" % k_car
            usadas.update((id(a), id(b)))
            for s_ in (a, b):
                s_["acao"], s_["grupo"] = "carrossel", gid
                s_["revisao"] = (s_.get("revisao") or "") + "; seta do carrossel %s (troca a foto)" % gid
            for j, (f0, f1) in enumerate(fotos):
                cn = [round(v, 5) for v in _nm(ctx, [xa + f0, y0, f1 - f0, y1 - y0])]
                ja = [e for e in elementos if e.get("tipo") == "cartao" and _clicavel(e) and _iou_(e["caixa"], cn) > 0.5]
                if ja:
                    if not _fixo(ja[0]):
                        ja[0]["grupo"] = gid
                    continue
                novo("cartao", cn, "foto %d" % (j + 1), acao="ampliar", grupo=gid,
                     revisao="foto de um carrossel (%d fotos entre as setas ← →): amplia ao clicar, a seta troca a foto" % len(fotos))
                n += 1
    return n


def chamada_depois_da_pergunta(elementos, novo):
    """(24/11, item 2: "Already have an account? Sign In") a chamada depois da pergunta é um link (Entrar/Cadastre-se);
    o leitor lê tudo junto como texto. Só a parte da chamada vira botão (caixa proporcional às letras)."""
    n = 0
    for e in list(elementos):
        if e.get("tipo") != "texto" or e.get("ignorar") or _fixo(e) or not e.get("caixa"):
            continue
        t = str(e.get("texto") or "")
        if "?" not in t:
            continue
        i = t.rfind("?") + 1
        resto = t[i:].strip()
        r = _norm(resto)
        if not r or len(r.split()) > 3 or not any(r == c or r.startswith(c + " ") or _parecido(r, c) for c in CHAMADA):
            continue
        ini = t.index(resto, i)
        x, y, w, h = e["caixa"]
        L = float(max(1, len(t)))
        novo("botao", [x + w * ini / L, y, w * len(resto) / L, h], resto, estilo_link=True, texto_conf=100,
             revisao="chamada depois da pergunta (\"...conta? %s\"): link" % resto)
        n += 1
    return n


def pilulas_na_fileira(ctx, elementos):
    """(24/11, item 13: "Todas" e "Foto Anterior" ficaram sem clique) faixa pintada (pílula, o leitor chama de "info") na
    MESMA linha de uma fileira de 2 ou mais botões (filtros/categorias) é mais um botão da fileira."""
    n = 0
    W, H = ctx["W"], ctx["H"]
    bot = [q for q in elementos if q.get("tipo") == "botao" and not q.get("ignorar") and q.get("caixa")
           and (q.get("link_menu") or q.get("acao") == "opcao" or "fileira" in str(q.get("revisao") or ""))]
    for e in elementos:
        if e.get("tipo") != "info" or e.get("ignorar") or _fixo(e) or not e.get("caixa"):
            continue
        x, y, w, h = e["caixa"]
        if w * W < 1.8 * h * H or h > 0.1 or w > 0.35:
            continue
        cy = y + h / 2
        viz = [q for q in bot if abs(q["caixa"][1] + q["caixa"][3] / 2 - cy) < 0.5 * h and 0.5 < q["caixa"][3] / h < 2.0
               and _cobre(q["caixa"], e["caixa"]) < 0.3]
        if len(viz) < 2 or len(str(e.get("texto") or "").split()) > 3:
            continue
        e["tipo"] = "botao"
        e["texto"] = (e.get("texto") or "").strip() or "botão"
        e["revisao"] = "faixa pintada na mesma linha de uma fileira de %d botões (filtros/categorias): mais um botão" % len(viz)
        n += 1
    return n


def _molduras(ctx):
    """(25/11) retângulos de moldura desenhada (botão em pílula ou de canto redondo, cheio ou só com contorno), em px
    da imagem de trabalho: [[x, y, w, h], ...]. Borda contínua nos 4 lados."""
    import cv2
    import numpy as np
    if "molduras" in ctx:
        return ctx["molduras"]
    W, H = ctx["W"], ctx["H"]
    g = cv2.cvtColor(ctx["p"], cv2.COLOR_BGR2GRAY)
    ed = cv2.dilate(cv2.Canny(g, 25, 80), np.ones((2, 2), np.uint8))
    cs, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        if w < 40 or not (16 <= h <= (150 if FORMA_23NOV.get("enviar_campos") else 110)) or not (1.6 <= w / float(h) <= 9) or w > (0.8 if FORMA_23NOV.get("enviar_campos") else 0.6) * W:
            continue
        if x < 2 or y < 2 or x + w > W - 2 or y + h > H - 2:
            continue
        if cv2.contourArea(cv2.convexHull(c)) < 0.8 * w * h:
            continue
        r_ = max(2, int(h * 0.3))
        lados = [ed[y:y + 3, x + r_:x + w - r_].max(axis=0), ed[y + h - 3:y + h, x + r_:x + w - r_].max(axis=0),
                 ed[y + r_ // 2:y + h - r_ // 2, x:x + 3].max(axis=1), ed[y + r_ // 2:y + h - r_ // 2, x + w - 3:x + w].max(axis=1)]
        cob = [float((l_ > 0).mean()) if l_.size else 0.0 for l_ in lados]
        curva = False
        if min(cob) < 0.75 and FORMA_23NOV.get("enviar_campos"):
            # (25/11, item 2) pílula de ponta redonda: o lado é a curva (faixa mais larga, no meio da altura)
            fx_ = max(3, h // 5)
            lados[2:] = [ed[y + h // 3:y + h - h // 3, x:x + fx_].max(axis=1), ed[y + h // 3:y + h - h // 3, x + w - fx_:x + w].max(axis=1)]
            cob = [float((l_ > 0).mean()) if l_.size else 0.0 for l_ in lados]
            curva = True
        if min(cob) < 0.75:
            continue
        if any(abs(x - o[0]) <= 3 and abs(y - o[1]) <= 3 and abs(w - o[2]) <= 6 and abs(h - o[3]) <= 6 for o in out):
            continue
        out.append([x, y, w, h])
        if curva:
            ctx.setdefault("molduras_curvas", []).append([x, y, w, h])
    ctx["molduras"] = out
    return out


def botoes_irmaos(ctx, img, elementos, novo):
    """(25/11, doug, tela Configurações: "Abrir Catálogo" embaixo do "Alterar Pasta" não era achado; itens 1, 7 e 11:
    "Watch Demo", "Reserve a Table", "Saiba Mais") um botão já achado serve de MODELO: a moldura desenhada (pílula ou
    caixa de canto redondo, cheia ou só com contorno) na MESMA LINHA ou na MESMA COLUNA dele, com palavra curta dentro,
    é o botão irmão. Moldura com cara de campo (nome, e-mail...) ou com frase dentro não vira botão."""
    import numpy as np
    W, H = ctx["W"], ctx["H"]
    textos = [t for t in elementos if t.get("tipo") in ("texto", "info") and t.get("caixa") and not t.get("ignorar") and (t.get("texto") or "").strip()]
    modelos = [b for b in elementos if b.get("tipo") == "botao" and _clicavel(b)
               and ((b.get("texto") or "").strip() or b["caixa"][2] * W >= 1.8 * b["caixa"][3] * H)
               and not b.get("link_menu") and b.get("acao") not in ("topo",) and not b.get("estilo_link") and b["caixa"][2] < 0.6]
    if FORMA_23NOV.get("enviar_campos"):
        # (25/11, item 2: "Create Account" pintado embaixo dos campos) o campo do formulário também serve de modelo,
        # mas só para a faixa PINTADA de cor logo abaixo dele (o botão de enviar)
        modelos += [c_ for c_ in elementos if c_.get("tipo") == "campo" and _clicavel(c_)]
    if not modelos:
        return 0
    import cv2
    hsv_ = cv2.cvtColor(ctx["p"], cv2.COLOR_BGR2HSV)
    n = 0
    for M in sorted(_molduras(ctx), key=lambda q: (q[1], q[0])):
        cn = _nm(ctx, M)
        mx, my, mw, mh = M
        if any(_clicavel(q) and (_iou_(cn, q["caixa"]) > 0.3 or _dentro(q["caixa"][0] + q["caixa"][2] / 2, q["caixa"][1] + q["caixa"][3] / 2, cn)
                                 or _cobre(cn, q["caixa"]) > 0.5) for q in elementos):
            continue
        dentro = _textos_dentro(cn, textos)
        if sum(len(str(q.get("texto")).split()) for q in dentro) > 4:
            continue                              # frase dentro: quadro de aviso, não botão
        miolo = ctx["tinta"][my + mh // 5:my + mh - mh // 5, mx + mh // 3:mx + mw - mh // 3]
        if miolo.size == 0 or miolo.mean() < 0.03 or miolo.mean() > 0.7:
            continue                              # sem palavra dentro (ou cheio de desenho)
        mod = None
        pint = hsv_[my + mh // 4:my + mh - mh // 4, mx + mw // 8:mx + mw - mw // 8]
        pintada = pint.size and float(np.median(pint[..., 1])) > 90 and float(np.median(pint[..., 2])) > 90
        grande = mh > 110 or mw > 0.6 * W              # só o botão de enviar (pintado, debaixo do campo) passa desse tamanho
        for b in modelos:
            if (b.get("tipo") == "campo" and not pintada) or (grande and b.get("tipo") != "campo"):
                continue
            bx, by, bw, bh = _px(ctx, b["caixa"])
            if b.get("tipo") == "campo":          # o campo lido pela letra: a caixa vai de lado a lado do formulário
                bw = max(bw, 0.6 * mw); bh = min(bh, mh)
            if bh > 1.15 * mh or bh < 0.15 * mh or not (0.5 * bw <= mw <= 2.6 * bw):
                continue                          # o irmão tem o tamanho do modelo
            linha = abs((by + bh / 2) - (my + mh / 2)) < 0.35 * mh and min(abs(bx - (mx + mw)), abs(mx - (bx + bw))) < 1.2 * mw
            coluna = (abs((bx + bw / 2) - (mx + mw / 2)) < 0.25 * mw or abs(bx - mx) < 0.06 * mw) and bw < 1.3 * mw                 and min(abs(by - (my + mh)), abs(my - (by + bh))) < 2.2 * mh
            if linha or coluna:
                mod = b; break
        if mod is None:
            continue
        nome = " ".join(str(q.get("texto")) for q in sorted(dentro, key=lambda q: q["caixa"][0])).strip()
        if len(re.findall(r"[A-Za-zÀ-ú]", nome)) < 4:
            nome = (_ler_nome(img, cn) or "").strip()
        if _parece_campo(_norm(nome)):
            continue                              # caixa de campo (Your email...): não é botão
        if M in ctx.get("molduras_curvas", []) and len(re.findall(r"[A-Za-zÀ-ú]", nome)) < 3:
            continue                              # moldura de ponta curva sem palavra que se leia dentro: quadro/foto
        novo("botao", [round(v, 5) for v in cn], nome[:30] or "botão",
             revisao="moldura igual de botão na mesma %s do botão %s (%s): botão irmão" % ("linha" if abs((_px(ctx, mod["caixa"])[1] + _px(ctx, mod["caixa"])[3] / 2) - (my + mh / 2)) < 0.35 * mh else "coluna",
                                                                                      mod.get("id"), str(mod.get("texto"))[:20]))
        n += 1
    return n


def cartoes_de_paineis(ctx, elementos, novo):
    """(25/11, item 12: os 4 cartões de categoria "Jogos Digitais · Consoles · Acessórios · Ofertas") o detector antigo
    achou cada cartão como um PAINEL (caixa), mas o leitor não leu o nome. 3 ou mais painéis do MESMO tamanho lado a
    lado, colados (vão menor que meio cartão), cada um com desenho dentro (ícone e nome) e sem nada clicável dentro:
    é uma fileira de cartões de categoria; cada painel vira um cartão que é link."""
    import numpy as np
    W, H = ctx["W"], ctx["H"]
    textos = [t for t in elementos if t.get("tipo") == "texto" and t.get("caixa") and not t.get("ignorar")]
    ps = [e for e in elementos if e.get("tipo") in ("painel", "info", "botao", "cartao") and e.get("caixa") and not _fixo(e)
          and (not e.get("ignorar") or not e.get("revisao")) and not e.get("origem_ui") and not (e.get("tipo") == "botao" and _clicavel(e))
          and 0.08 <= e["caixa"][2] <= 0.4 and 0.04 <= e["caixa"][3] <= 0.35]
    n, usados = 0, set()
    for a in sorted(ps, key=lambda e: e["caixa"][0]):
        if id(a) in usados:
            continue
        ax, ay, aw, ah = a["caixa"]
        fila = [a]
        for b in sorted(ps, key=lambda e: e["caixa"][0]):
            if b is a or id(b) in usados:
                continue
            bx, by, bw, bh = b["caixa"]
            u = fila[-1]["caixa"]
            if abs(by - ay) < 0.15 * ah and 0.85 < bh / ah < 1.18 and 0.7 < bw / aw < 1.45 and 0 <= bx - (u[0] + u[2]) < 0.5 * aw:
                fila.append(b)
        if len(fila) < 3:
            continue
        ok = True
        for e in fila:
            c = e["caixa"]
            x, y, w, h = _px(ctx, c)
            mi = ctx["tinta"][int(y + 0.15 * h):int(y + 0.85 * h), int(x + 0.08 * w):int(x + 0.92 * w)]
            if mi.size == 0 or mi.mean() < 0.04:
                ok = False; break
            if sum(len(str(t.get("texto") or "").split()) for t in _textos_dentro(c, textos)) > 10:
                ok = False; break             # parágrafo dentro: quadro de texto
            if any(q is not e and _clicavel(q) and (_cobre(q["caixa"], c) > 0.5 or _cobre(c, q["caixa"]) > 0.5) for q in elementos):
                ok = False; break             # já tem clique dentro (botão, campo): é um quadro, não um cartão
        if not ok:
            continue
        for e in fila:
            usados.add(id(e))
            nome = max(_textos_dentro(e["caixa"], textos), key=lambda t: len(str(t.get("texto") or "")), default={}).get("texto") or "categoria"
            novo("cartao", [round(v, 5) for v in e["caixa"]], nome, acao="link",
                 revisao="painel de uma fileira de %d painéis iguais e colados (cartões de categoria): o cartão inteiro é um link" % len(fila))
            n += 1
    return n


def clique_pela_forma_23nov(img, elementos, novo, avisos=None):
    """tudo o que é clique achado pela FORMA (ver o cabeçalho desta parte). Devolve quantos itens mudaram/entraram."""
    avisos = avisos if avisos is not None else []
    ctx = _ctx_forma(img)
    n = 0
    if FORMA_23NOV.get("conferir_menu"):
        try:
            n += conferir_menu_dividido(ctx, elementos)
        except Exception as ex:
            avisos.append("Conferência do menu dividido não feita: %s" % ex)
    passos = (("barra", lambda: barra_de_navegacao(ctx, elementos, novo, avisos)),
              ("topo", lambda: menu_do_topo(ctx, elementos, novo, avisos)),
              ("hamburguer", lambda: menu_tres_barras(ctx, elementos, novo)))
    for nome, f in passos:
        if FORMA_23NOV.get(nome):
            try:
                n += f()
            except Exception as ex:
                avisos.append("Clique pela forma (%s) não aplicado: %s" % (nome, ex))
    if FORMA_23NOV.get("pergunta"):
        try:
            n += chamada_depois_da_pergunta(elementos, novo)
        except Exception as ex:
            avisos.append("Chamada depois da pergunta não conferida: %s" % ex)
    if FORMA_23NOV.get("pilulas"):
        try:
            n += pilulas_na_fileira(ctx, elementos)
        except Exception as ex:
            avisos.append("Pílulas da fileira não conferidas: %s" % ex)
    if FORMA_23NOV.get("paineis"):
        try:
            n += cartoes_de_paineis(ctx, elementos, novo)
        except Exception as ex:
            avisos.append("Cartões de painéis não conferidos: %s" % ex)
    if FORMA_23NOV.get("irmaos"):
        try:
            n += botoes_irmaos(ctx, img, elementos, novo)
        except Exception as ex:
            avisos.append("Botões irmãos não conferidos: %s" % ex)
    setas = []
    if FORMA_23NOV.get("setas"):
        try:
            setas = setas_pela_forma(ctx, elementos, novo)
            n += len(setas)
        except Exception as ex:
            avisos.append("Setas pela forma não aplicadas: %s" % ex)
    # setas que já eram botão pelo texto lido (> < → ←) também servem ao carrossel
    for e in elementos:
        t = str(e.get("texto") or "").strip()
        if e.get("tipo") in ("botao", "botao_icone") and not e.get("ignorar") and "seta sozinha" in str(e.get("revisao") or "") and e not in setas:
            e.setdefault("seta", 1 if any(ch in ">›»→❯⟩〉▶►" for ch in t) else -1)
            setas.append(e)
    try:
        n += cartoes_e_fotos(ctx, elementos, novo, setas)
    except Exception as ex:
        avisos.append("Cartões e fotos pela forma não aplicados: %s" % ex)
    if FORMA_23NOV.get("carrossel2"):
        try:
            n += carrossel_pelas_setas(ctx, elementos, novo, setas)
        except Exception as ex:
            avisos.append("Carrossel pelas setas não conferido: %s" % ex)
    if FORMA_23NOV.get("esferas"):
        try:
            n += esferas_falsas(img, elementos)
        except Exception as ex:
            avisos.append("Esferas falsas não conferidas: %s" % ex)
    return n


def _gradientes(img):
    """gradiente da imagem (x, y) e a régua de borda forte (85% dos pixels têm gradiente menor)."""
    import cv2
    import numpy as np
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32), (3, 3), 0)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    return gx, gy, float(np.percentile(np.hypot(gx, gy), 85)) + 1e-3


def _borda_circulo(img, cx, cy, r, grad=None):
    """fração da volta do círculo (cx, cy, r em 0..1 da largura) com borda forte apontando para o centro ou para fora."""
    import numpy as np
    H, W = img.shape[:2]
    x, y, rp = cx * W, cy * H, r * W
    gx, gy, ref = grad or _gradientes(img)
    n, ok = 72, 0
    for k in range(n):
        a = 2 * np.pi * k / n
        ux, uy = np.cos(a), np.sin(a)
        best = 0.0
        for dr in (-0.1, -0.05, 0, 0.05, 0.1):
            px_, py_ = int(round(x + rp * (1 + dr) * ux)), int(round(y + rp * (1 + dr) * uy))
            if 0 <= px_ < W and 0 <= py_ < H:
                best = max(best, abs(float(gx[py_, px_] * ux + gy[py_, px_] * uy)))
        ok += best > ref
    return ok / float(n)


def _desvio_em_volta(L, cx, cy, r):
    """(25/11) desvio da luz no anel logo FORA do círculo (de 1,15 a 1,45 do raio): fundo liso dá pouco; foto dá muito."""
    import numpy as np
    H, W = L.shape[:2]
    x, y, rp = cx * W, cy * H, r * W
    x0, x1 = int(max(0, x - 1.5 * rp)), int(min(W, x + 1.5 * rp + 1))
    y0, y1 = int(max(0, y - 1.5 * rp)), int(min(H, y + 1.5 * rp + 1))
    if x1 <= x0 or y1 <= y0:
        return 0.0
    yy, xx = np.ogrid[y0:y1, x0:x1]
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    anel = (d2 >= (1.15 * rp) ** 2) & (d2 < (1.45 * rp) ** 2)
    v = L[y0:y1, x0:x1][anel]
    return float(v.std()) if v.size else 0.0


def esferas_falsas(img, elementos):
    """(24/11, aval do doug: "esferas falsas sobre fotos e ícones") esfera achada sozinha (não marcada) que não é esfera:
      - é letra/número lido pelo leitor de texto que o aprendido trocou por esfera ("A", "e", "15") → volta a ser texto;
      - é um pontinho (raio menor que 5 px na imagem: bolinha de enfeite, botão da janela);
      - não tem contorno redondo (menos de 45% da volta com borda: pedaço de foto, céu, desenho);
      - está dentro da foto de um cartão clicável (o clique é o cartão).
    A esfera de verdade (o disco colorido com borda em volta, P/D/T da tela do Nerael) tem 90% ou mais da volta com borda."""
    n = 0
    W = img.shape[1]
    cartoes = [q for q in elementos if q.get("tipo") == "cartao" and _clicavel(q)]
    grad, lab_ = [], []
    for e in elementos:
        if e.get("tipo") != "esfera" or _fixo(e) or e.get("ignorar") or not e.get("caixa") or e.get("cx") is None:
            continue
        r = float(e.get("r") or 0)
        x, y, w, h = e["caixa"]
        motivo = None
        if e.get("tipo_detectado") == "texto" and re.search(r"[A-Za-zÀ-ú0-9]", str(e.get("texto") or "")):
            e["tipo"] = "texto"
            e["revisao"] = "era letra/número lido pelo leitor (%s), não esfera: voltou a ser texto" % e.get("texto")
            n += 1
            continue
        if r * W < 5:
            motivo = "é um pontinho (raio de %.0f px): enfeite, não esfera" % (r * W)
        elif any(_dentro(x + w / 2, y + h / 2, q["caixa"]) and w * h < 0.5 * q["caixa"][2] * q["caixa"][3] for q in cartoes):
            motivo = "está dentro da foto de um cartão (o clique é o cartão)"
        else:
            if not grad:
                grad.extend(_gradientes(img))
            b = _borda_circulo(img, float(e["cx"]), float(e["cy"]), r, tuple(grad))
            if b < 0.45:
                motivo = "não tem contorno redondo (só %.0f%% da volta com borda): pedaço de foto/desenho" % (100 * b)
            elif FORMA_23NOV.get("esferas2") and b < 0.85:
                # (25/11) contorno parcial (45% a 85% da volta) E entorno cheio de desenho: é um arco achado dentro de
                # foto, letra ou selo. A esfera de verdade tem a volta quase inteira com borda (90% ou mais) ou fica num
                # fundo liso (a bolinha da fileira de nós do jogo: entorno com desvio baixo)
                if not lab_:
                    import cv2
                    lab_.append(cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[:, :, 0].astype("float32"))
                dv = _desvio_em_volta(lab_[0], float(e["cx"]), float(e["cy"]), r)
                if dv > 35:
                    motivo = "contorno só em parte da volta (%.0f%%) e entorno cheio de desenho (desvio %.0f): arco de foto/selo, não esfera" % (100 * b, dv)
        if motivo:
            e["ignorar"] = True
            e["revisao"] = "esfera descartada: " + motivo
            n += 1
    return n


def cartoes_irmaos(cartao, textos, ocupados):
    """o mesmo cartão de post repetido (lista de posts): mesma largura/altura, o título na mesma posição relativa."""
    c = cartao["caixa"]
    dentro = sorted(_textos_dentro(c, textos), key=lambda t: (t["caixa"][1], t["caixa"][0]))
    if not dentro:
        return []
    t0 = dentro[0]
    rx, ry = t0["caixa"][0] - c[0], t0["caixa"][1] - c[1]
    out = []
    for t in textos:
        if t in dentro or abs(t["caixa"][0] - t0["caixa"][0]) > 0.012:
            continue
        cand = [t["caixa"][0] - rx, t["caixa"][1] - ry, c[2], c[3]]
        if cand[1] < 0 or cand[1] + cand[3] > 1.01:
            continue

        def _sobra(a_, b_):
            ix = max(0.0, min(a_[0] + a_[2], b_[0] + b_[2]) - max(a_[0], b_[0]))
            iy = max(0.0, min(a_[1] + a_[3], b_[1] + b_[3]) - max(a_[1], b_[1]))
            return ix * iy / max(1e-9, a_[2] * a_[3])
        if any(_sobra(cand, o) > 0.08 for o in ocupados + out + [c]):
            continue
        n_ = len(_textos_dentro(cand, textos))
        if n_ >= max(2, int(0.6 * len(dentro))) and n_ <= 1.6 * len(dentro) + 1:
            out.append(cand)
    return out


def formas_de_formulario(img):
    """(17/11, doug: "deveria ser um formulário de login") retângulos de canto redondo largos (campos e botões de
    formulário) e botões redondos iguais em fileira (entrar com Google/Apple...). Devolve (campos, botoes, redondos)."""
    import cv2
    import numpy as np
    H, W = img.shape[:2]
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    ed = cv2.dilate(cv2.Canny(g, 25, 80), np.ones((2, 2), np.uint8))
    cs, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    retas, circ = [], []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        if w < 8 or h < 8:
            continue
        hull = cv2.convexHull(c)
        cheio = cv2.contourArea(hull) / float(w * h)
        if w >= 0.12 * W and 0.025 * W <= h <= 0.17 * W and w / float(h) >= 2.6 and cheio > 0.82 and y > 0.03 * H and y + h < 0.97 * H:
            # borda contínua: as 4 laterais (faixa de 3 px para dentro) têm borda em boa parte do comprimento
            r_ = max(2, int(h * 0.25))
            lados = [ed[y:y + 3, x + r_:x + w - r_].max(axis=0), ed[y + h - 3:y + h, x + r_:x + w - r_].max(axis=0),
                     ed[y + r_:y + h - r_, x:x + 3].max(axis=1), ed[y + r_:y + h - r_, x + w - 3:x + w].max(axis=1)]
            cob = [float((l_ > 0).mean()) if l_.size else 0.0 for l_ in lados]
            if min(cob[0], cob[1]) >= 0.6 and max(cob[2], cob[3]) >= 0.5:
                retas.append((x, y, w, h))
        elif 0.05 * W <= w <= 0.17 * W and 0.8 < w / float(h) < 1.25 and 0.7 < cheio < 0.86:
            circ.append((x, y, w, h))

    def unicos(L):
        L = sorted(L, key=lambda b: -b[2] * b[3])
        out = []
        for b in L:
            if not any(abs(b[0] - o[0]) < 0.02 * W and abs(b[1] - o[1]) < 0.02 * W and abs(b[2] - o[2]) < 0.04 * W for o in out):
                out.append(b)
        return out
    retas, circ = unicos(retas), unicos(circ)
    campos, botoes = [], []
    for (x, y, w, h) in retas:
        m = max(2, int(h * 0.18))
        dentro = hsv[y + m:y + h - m, x + m:x + w - m]
        if dentro.size == 0:
            continue
        sat, val = float(np.median(dentro[:, :, 1])), float(np.median(dentro[:, :, 2]))
        caixa = [x / W, y / H, w / float(W), h / float(H)]
        if sat > 70 and val > 90:
            botoes.append(caixa)                     # preenchido com cor: botão de enviar
        elif w < 0.35 * W:
            if w <= 0.25 * W:
                botoes.append(caixa)                 # (17/11) caixa de borda (Suave/Intensa): botão se tiver 1–3 palavras dentro
            continue
        else:
            # campo: tem irmão do mesmo tamanho empilhado, ou é claro/escuro liso com texto pequeno
            irmao = any(o != (x, y, w, h) and abs(o[0] - x) < 0.03 * W and abs(o[2] - w) < 0.04 * W and abs(o[3] - h) < 0.3 * h for o in retas)
            if irmao:
                campos.append(caixa)
    # redondos: 3 ou mais do mesmo tamanho numa linha
    redondos = []
    for b in circ:
        fila = [o for o in circ if abs((o[1] + o[3] / 2) - (b[1] + b[3] / 2)) < 0.3 * b[3] and abs(o[2] - b[2]) < 0.25 * b[2]]
        if len(fila) >= 3:
            for o in fila:
                cx = [o[0] / W, o[1] / H, o[2] / float(W), o[3] / float(H)]
                if cx not in redondos:
                    redondos.append(cx)
    return campos, botoes, redondos


def revisar_copia(elementos, W=1000, H=1000):
    """(17/11) para o triângulo (VIGIA/FORJA): mesma revisão, sem mexer na lista recebida; devolve a lista revisada."""
    import copy
    els = copy.deepcopy(elementos)
    revisar(els, W, H, [])
    return els


def esferas_pela_forma(img, elementos, avisos=None):
    """(17/11, doug: "a esfera do centro é colorida com linhas neon por dentro; a pequena é a mesma, só manter a
    imagem") esferas grandes e coloridas que o detector antigo não pegou: círculo com borda contínua em volta e o
    miolo colorido e claro. Entram como CÓPIA FIEL da imagem (o desenho de dentro fica igual), paradas."""
    import cv2
    import numpy as np
    avisos = avisos if avisos is not None else []
    H, W = img.shape[:2]
    # (18/11, conferência v5: imagem pequena ampliada inventava "esfera" em foto de montanha e em título) só reduz,
    # nunca amplia
    f = min(1.0, 800.0 / W)
    p = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img.copy()
    g = cv2.medianBlur(cv2.cvtColor(p, cv2.COLOR_BGR2GRAY), 5)
    hsv = cv2.cvtColor(p, cv2.COLOR_BGR2HSV)
    gx, gy = cv2.Sobel(g.astype(np.float32), cv2.CV_32F, 1, 0), cv2.Sobel(g.astype(np.float32), cv2.CV_32F, 0, 1)
    ph, pw = g.shape
    cands = []
    for rmin, rmax in ((0.05, 0.22), (0.02, 0.05)):
        c = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, dp=1.5, minDist=int(pw * 0.04), param1=120, param2=40,
                             minRadius=int(rmin * pw), maxRadius=int(rmax * pw))
        if c is not None:
            cands += [tuple(map(float, q)) for q in c[0][:25]]
    textos = [t for t in elementos if t.get("tipo") == "texto" and t.get("caixa") and not t.get("ignorar")]
    achadas = []
    for x, y, r in cands:
        if x - r < -0.3 * r or y - r < -0.3 * r or x + r > pw + 0.3 * r or y + r > ph + 0.3 * r:
            continue
        # borda: fração de pontos da volta com gradiente forte apontando para o centro (ou para fora)
        n, ok = 90, 0
        ref = float(np.percentile(np.hypot(gx, gy), 85)) + 1e-3
        sinais, seq, maior_buraco = [], 0, 0
        for k in range(n):
            a = 2 * np.pi * k / n
            ux, uy = np.cos(a), np.sin(a)
            best, sg = 0.0, 0.0
            for dr in (-0.06, -0.03, 0, 0.03, 0.06):
                px_, py_ = int(round(x + r * (1 + dr) * ux)), int(round(y + r * (1 + dr) * uy))
                if 0 <= px_ < pw and 0 <= py_ < ph:
                    v_ = gx[py_, px_] * ux + gy[py_, px_] * uy
                    if abs(v_) > best:
                        best, sg = abs(v_), v_
            if best > ref:
                ok += 1
                sinais.append(1 if sg > 0 else -1)
                seq = 0
            else:
                seq += 1
                maior_buraco = max(maior_buraco, seq)
        borda = ok / float(n)
        # esfera de verdade: a borda acende ou escurece do MESMO jeito em volta toda (sempre de dentro para fora) e
        # não tem um buraco grande na volta; foto e letra dão borda de sinais misturados
        mesmo_sinal = abs(sum(sinais)) / float(max(1, len(sinais)))
        # (anel de neon fino dá sinal trocado dos dois lados da linha: borda quase completa também vale)
        if borda < 0.92 and (mesmo_sinal < 0.7 or maior_buraco > 0.25 * n):
            continue
        yy, xx = np.ogrid[:ph, :pw]
        dentro = (xx - x) ** 2 + (yy - y) ** 2 < (0.8 * r) ** 2
        sat, val = float(np.median(hsv[..., 1][dentro])), float(np.median(hsv[..., 2][dentro]))
        if borda < (0.5 if r >= 0.05 * pw else 0.85) or sat < 90 or val < 110:
            continue
        cxn, cyn = x / pw, y / ph
        if any(q.get("tipo") in ("botao", "botao_icone", "campo") and not q.get("ignorar") and q.get("caixa")
               and _dentro(cxn, cyn, q["caixa"]) for q in elementos):
            continue                      # ícone redondo dentro de botão não é esfera
        cx, cy, rr = x / pw, y / ph, r / pw
        caixa = [cx - rr, cy - rr * W / float(H), 2 * rr, 2 * rr * W / float(H)]
        if sum(1 for t in textos if _dentro(t["caixa"][0] + t["caixa"][2] / 2, t["caixa"][1] + t["caixa"][3] / 2, caixa)) >= 3:
            continue
        if any(abs(cx - a[0]) < 0.6 * max(rr, a[2]) and abs(cy - a[1]) * H / W < 0.6 * max(rr, a[2]) for a in achadas):
            continue
        achadas.append((cx, cy, rr, borda, caixa))
    n_ = 0
    for cx, cy, rr, borda, caixa in achadas:
        if any(e.get("tipo") in ("esfera", "planeta") and not e.get("ignorar") and e.get("cx") is not None
               and abs(e["cx"] - cx) < 0.5 * rr and abs(e["cy"] - cy) * H / W < 0.5 * rr and 0.6 < float(e.get("r") or 0) / rr < 1.6 for e in elementos):
            continue
        n_ += 1
        elementos.append(dict(id="f%d" % n_, tipo="esfera", cx=round(cx, 5), cy=round(cy, 5), r=round(rr, 5), caixa=[round(v, 5) for v in caixa],
                              aparencia="copia", movimento="auto", origem_ui=True,
                              revisao="esfera achada pela forma redonda (borda %.0f%%): cópia fiel da imagem, o desenho de dentro fica igual" % (100 * borda)))
    if n_:
        avisos.append("Esferas pela forma: %d esfera(s) colorida(s) achada(s) e copiada(s) fiel." % n_)
    return n_


def barras_de_nivel(img, elementos, avisos=None):
    """(17/11, doug: "a barrinha de nível: usar o nome do numeral que tem lá; não precisa pulsar; um item para a gente
    colocar na programação do jogo") barra de nível/XP: acha a parte cheia (cor viva) e o trilho, lê "Nível 12" e
    "850 / 1.200 XP" e cria um item barra_jogo. No site ela fica igual à imagem e o jogo pode mudar nível e XP:
    CIS_JOGO.barra('bn1').definir({nivel: 13, xp: 100, xp_max: 1500})."""
    import re as _re
    import cv2
    import numpy as np
    try:
        import analisador as _A
    except Exception:
        return 0
    avisos = avisos if avisos is not None else []
    H, W = img.shape[:2]
    cand = [e for e in elementos if e.get("tipo") in ("info", "texto", "painel") and e.get("caixa") and not e.get("ignorar")
            and _re.search(r"n[ií]vel|level|xp\b|lvl", str(e.get("texto") or ""), _re.I) and e["caixa"][2] >= 0.15]
    n = 0
    for e in cand:
        x, y, w, h = e["caixa"]
        x0, y0, x1, y1 = int(x * W), int(y * H), int((x + w) * W), int((y + h) * H)
        reg = img[y0:y1, x0:x1]
        if reg.size == 0:
            continue
        hsv = cv2.cvtColor(reg, cv2.COLOR_BGR2HSV)
        cheio = ((hsv[..., 1] > 80) & (hsv[..., 2] > 150)).astype(np.uint8)
        cheio = cv2.morphologyEx(cheio, cv2.MORPH_CLOSE, np.ones((3, 9), np.uint8))
        k, _, st, _ = cv2.connectedComponentsWithStats(cheio)
        barras = [s for s in st[1:] if s[2] >= 5 * s[3] and s[2] >= 0.1 * (x1 - x0) and s[3] >= 3]
        if not barras:
            continue
        tx_, by, tw_, bh, _ = max(barras, key=lambda s: s[2] * s[3])      # trilho inteiro (a borda clara junta tudo)
        cy_ = by + bh // 2
        vv = hsv[cy_, tx_:tx_ + tw_, 2].astype(int)
        ss = hsv[cy_, tx_:tx_ + tw_, 1].astype(int)
        viva = (vv > 170) & (ss > 50)
        ini = int(np.argmax(viva)) if viva.any() else 0
        fim_c, buraco = ini, 0
        for c in range(ini, len(viva)):
            if viva[c]:
                fim_c, buraco = c, 0
            else:
                buraco += 1
                if buraco > 4:
                    break
        bx, bw = tx_ + ini, max(1, fim_c - ini + 1)                          # parte cheia
        trilho_w = max(bw, tx_ + tw_ - bx)
        frac = round(min(1.0, bw / float(max(1, trilho_w))), 3)
        f = 4
        g = 255 - cv2.cvtColor(reg, cv2.COLOR_BGR2GRAY)

        def _ler(a, b):
            if b - a < 8:
                return []
            pp = _A._tesseract(cv2.resize(g[:, a:b], None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC), 7)
            return [dict(q, x=a + q["x"] / f, y=q["y"] / f, w=q["w"] / f, h=q["h"] / f) for q in pp]
        pal = _ler(0, tx_) + _ler(tx_ + tw_, reg.shape[1])
        txt = " ".join(q["t"] for q in pal)
        mn = _re.search(r"(?:n[ií]+vel|level|lvl)\D{0,3}(\d+)", txt, _re.I)
        mx = _re.search(r"(\d[\d.,]*)\s*/\s*(\d[\d.,]*)\s*x", txt, _re.I)
        num = lambda s_: int(_re.sub(r"[^\d]", "", s_) or 0)
        m_ = max(6, int(bw * 0.06))
        c0 = reg[max(0, cy_ - 1):cy_ + 2, bx + m_].mean(axis=0).astype(int).tolist()
        c1 = reg[max(0, cy_ - 1):cy_ + 2, max(bx, bx + bw - m_)].mean(axis=0).astype(int).tolist()
        vaz = reg[cy_, min(reg.shape[1] - 1, bx + bw + max(3, (trilho_w - bw) // 2))].tolist()
        nv = mn and int(mn.group(1))
        xp, xpm = (num(mx.group(1)), num(mx.group(2))) if mx else (None, None)
        caixa = [(x0 + bx) / W, (y0 + by) / H, trilho_w / W, bh / H]
        tn = next((p for p in pal if mn and p["t"].isdigit() and int(p["t"]) == nv), None)
        tx = [p for p in pal if mx and p["x"] > tx_ + tw_]
        n += 1
        elementos.append(dict(id="bn%d" % n, tipo="barra_jogo", caixa=[round(v, 5) for v in caixa], texto=txt[:60], origem_ui=True,
                              barra=dict(fracao=frac, nivel=nv, xp=xp, xp_max=xpm, cor_cheia=[c0[::-1], c1[::-1]], cor_vazia=vaz[::-1],
                                         caixa_nivel=[round((x0 + tn["x"]) / W, 5), round((y0 + tn["y"]) / H, 5), round(tn["w"] / W, 5), round(tn["h"] / H, 5)] if tn else None,
                                         caixa_xp=[round((x0 + min(p["x"] for p in tx)) / W, 5), round((y0 + min(p["y"] for p in tx)) / H, 5),
                                                   round((max(p["x"] + p["w"] for p in tx) - min(p["x"] for p in tx)) / W, 5),
                                                   round((max(p["y"] + p["h"] for p in tx) - min(p["y"] for p in tx)) / H, 5)] if tx else None),
                              revisao="barra de nível do jogo: nível %s, %s/%s XP, %.0f%% cheia (programável, não pulsa)" % (nv, xp, xpm, 100 * frac)))
        e["texto"] = txt[:80] or e.get("texto")
    if n:
        avisos.append("Barra de nível: %d barra(s) do jogo achada(s) (programáveis pelo jogo)." % n)
    return n


def controles(img, elementos, avisos=None):
    """(17/11, doug, tela Configurações: "os controles de volume são botões de arrastar com estilo próprio; as chaves")
    DESLIZANTE = faixa fina de cor viva (parte cheia) com uma bolinha mais alta na ponta e o resto do trilho à direita;
    CHAVE = pílula de cor viva (~2x mais larga que alta) com uma bolinha branca numa ponta. Viram itens que funcionam no
    site com o MESMO desenho da imagem (a bolinha anda / a chave liga e desliga)."""
    import cv2
    import numpy as np
    avisos = avisos if avisos is not None else []
    H, W = img.shape[:2]
    f = 1000.0 / W
    p = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    ph, pw = p.shape[:2]
    hsv = cv2.cvtColor(p, cv2.COLOR_BGR2HSV)
    S, V = hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY).astype(int)
    textos = [t for t in elementos if t.get("tipo") == "texto" and t.get("caixa") and not t.get("ignorar")]
    branco = ((V > 225) & (S < 90)).astype(np.uint8)
    viva = ((S > 70) & (V > 150)).astype(np.uint8)
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(viva)
    novos, k = [], {"d": 0, "c": 0}
    for i, (x, y, w, h, a) in enumerate(st_[1:], 1):
        if h < 6 or h > 0.045 * pw:
            continue
        # ---------------- chave
        if 1.1 * h <= w <= 3.2 * h and h >= 0.014 * pw:
            lados = []
            for (xa, xb) in ((max(0, x - int(1.6 * h)), x + int(0.5 * h)), (x + w - int(0.5 * h), min(pw, x + w + int(1.6 * h)))):
                reg = branco[y:y + h, xa:xb]
                if reg.size:
                    lados.append((float(reg.mean()), xa, xb))
            if not lados:
                continue
            m_, xa, xb = max(lados)
            if m_ < 0.1:
                continue
            reg = branco[y:y + h, xa:xb]
            m3, l3, s3, c3 = cv2.connectedComponentsWithStats(reg)
            if m3 < 2:
                continue
            jj = 1 + int(np.argmax(s3[1:, 4]))
            bw3, bh3 = s3[jj, 2], s3[jj, 3]
            if not (0.45 * h <= bh3 <= 1.05 * h and 0.6 <= bw3 / max(1.0, bh3) <= 1.5 and s3[jj, 4] >= 0.45 * bw3 * bh3):
                continue                                 # a bolinha da chave é redonda e grande
            kx, ky = xa + float(c3[jj][0]), y + float(c3[jj][1])
            x0, x1 = min(x, xa + s3[jj, 0]), max(x + w, xa + s3[jj, 0] + bw3)
            fr = np.concatenate([V[max(0, y - 4):y - 1, x0:x1].ravel(), V[y + h + 1:y + h + 4, x0:x1].ravel()])
            if fr.size and float(np.median(fr)) > 150:
                continue                                 # em cima de área clara (letra, foto): não é chave
            pil_w = x1 - x0
            if not (1.5 <= pil_w / float(h) <= 2.9):
                continue
            lig = kx > x0 + pil_w / 2
            k["c"] += 1
            novos.append(dict(id="ch%d" % k["c"], tipo="chave", origem_ui=True,
                              caixa=[round(x0 / pw, 5), round(y / ph, 5), round(pil_w / pw, 5), round(h / ph, 5)],
                              controle=dict(ligado=bool(lig), bolinha=[round(kx / pw, 5), round(ky / ph, 5), round(0.42 * h / pw, 5)]),
                              revisao="chave liga/desliga (%s): clique troca, mesmo desenho" % ("ligada" if lig else "desligada")))
            continue
        # ---------------- deslizante
        if w < 0.05 * pw or w < 4 * h:
            continue
        col = (lab_[y:y + h, x:x + w] == i).sum(axis=0)
        th = float(np.median(col[:max(2, int(0.5 * w))]))
        if th < 2 or th > 0.7 * h:
            continue
        # a bolinha: coluna mais alta da máscara viva+branca na metade da direita (o anel branco e o miolo de cor)
        by0, by1 = max(0, y - h // 2), min(ph, y + h + h // 2)
        mk = ((lab_[by0:by1, x:min(pw, x + w + h)] == i) | (branco[by0:by1, x:min(pw, x + w + h)] > 0))
        col2 = mk.sum(axis=0).astype(float)
        meio = int(0.3 * w)
        if len(col2) <= meio + 2 or col2[meio:].max() < 1.4 * th:
            continue                                     # sem bolinha: é barra (nível/progresso), não controle
        alt = np.nonzero(col2[meio:] >= 0.85 * col2[meio:].max())[0] + meio
        kx = x + float(alt.mean())
        r = max(th, (alt.max() - alt.min() + 1) / 2.0, col2[meio:].max() / 2.0)
        ys_ = np.nonzero(mk[:, int(alt.mean())])[0]
        cy = by0 + float(ys_.mean()) if len(ys_) else y + h / 2.0
        # fim do trilho: a borda do trilho continua com espaços pequenos; um vão maior que meia altura = acabou
        gx = np.abs(np.diff(g[max(0, int(cy) - 1):int(cy) + 2], axis=1)).max(axis=0)
        ult = int(kx + r)
        textos_dir = [t["caixa"][0] * pw for t in textos if abs((t["caixa"][1] + t["caixa"][3] / 2) * ph - cy) < 2 * h and t["caixa"][0] * pw > kx]
        lim = min(textos_dir) - 2 if textos_dir else pw - 1
        for xx in range(int(kx + r) + 2, min(int(lim), int(kx + 14 * h))):
            if gx[xx] > 25:
                ult = xx
            elif xx - ult > max(3, 0.6 * th):
                break
        fim = max(int(kx + r), ult)
        if fim - x < 4 * h:
            continue
        val = round(float(min(1, max(0, (kx - x) / max(1.0, fim - x)))), 3)
        perc = [t for t in textos if abs((t["caixa"][1] + t["caixa"][3] / 2) * ph - cy) < 2 * h and -2 < t["caixa"][0] * pw - fim < 8 * h
                and "%" in str(t.get("texto") or "")]
        k["d"] += 1
        yc = int(cy)
        novos.append(dict(id="sl%d" % k["d"], tipo="deslizante", origem_ui=True,
                          caixa=[round(x / pw, 5), round(y / ph, 5), round((fim - x) / pw, 5), round(h / ph, 5)],
                          controle=dict(valor=val, bolinha=[round(kx / pw, 5), round(cy / ph, 5), round(r / pw, 5)], altura_trilho=round(th / ph, 5),
                                        rotulo=perc[0]["caixa"] if perc else None, rotulo_texto=perc[0].get("texto") if perc else None,
                                        cor_cheia=[int(v) for v in p[yc, x + 2][::-1]], cor_cheia2=[int(v) for v in p[yc, max(x, int(kx - r - 2))][::-1]],
                                        cor_vazia=[int(v) for v in p[yc, min(pw - 1, int((kx + r + fim) / 2))][::-1]]),
                          revisao="controle de arrastar (deslizante) em %d%%: a bolinha anda e o valor muda, mesmo desenho" % round(100 * val)))
    for e in novos:
        for q in elementos:
            if q.get("tipo") in ("campo", "botao_icone") and not q.get("manual") and q.get("caixa") and not q.get("ignorar"):
                c = q["caixa"]
                if c[0] <= e["caixa"][0] + e["caixa"][2] / 2 <= c[0] + c[2] and c[1] <= e["caixa"][1] + e["caixa"][3] / 2 <= c[1] + c[3]:
                    q["ignorar"] = True
                    q["revisao"] = "era a linha de um controle (%s %s), não %s" % (e["tipo"], e["id"], q["tipo"])
        elementos.append(e)
    if novos:
        avisos.append("Controles: %d deslizante(s) e %d chave(s) que funcionam no site com o desenho da imagem." % (k["d"], k["c"]))
    return len(novos)


def grupos_de_opcao(img, elementos, avisos=None):
    """caixas de borda clara do mesmo tamanho lado a lado, cada uma com 1 ou 2 palavras (Suave · Normal · Intensa,
    Escuro · Claro): viram botões de um GRUPO (só uma fica marcada); a marcada é a mais acesa na imagem."""
    import cv2
    import numpy as np
    avisos = avisos if avisos is not None else []
    H, W = img.shape[:2]
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ed = cv2.dilate(cv2.Canny(g, 30, 90), np.ones((2, 2), np.uint8))
    cs, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    textos = [t for t in elementos if t.get("tipo") == "texto" and t.get("caixa") and not t.get("ignorar")]
    caixas = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        if not (0.05 * W <= w <= 0.25 * W and 0.03 * W <= h <= 0.08 * W and 1.8 <= w / float(h) <= 6):
            continue
        if cv2.contourArea(cv2.convexHull(c)) < 0.8 * w * h:
            continue
        cx = [x / W, y / H, w / float(W), h / float(H)]
        dentro = _textos_dentro(cx, textos)
        palavras = sum(len(str(t.get("texto") or "").split()) for t in dentro)
        if not (1 <= palavras <= 3):
            continue
        if any(abs(cx[0] - o[0]) < 0.01 and abs(cx[1] - o[1]) < 0.01 for o, _ in caixas):
            continue
        caixas.append((cx, dentro))
    grupos, usados = [], set()
    for i, (a, da) in enumerate(caixas):
        if i in usados:
            continue
        fila = [j for j, (b, db) in enumerate(caixas) if j not in usados and abs((b[1] + b[3] / 2) - (a[1] + a[3] / 2)) < 0.3 * a[3]
                and 0.7 < b[2] / a[2] < 1.4 and 0.7 < b[3] / a[3] < 1.4]
        if len(fila) >= 2:
            grupos.append(sorted(fila, key=lambda j: caixas[j][0][0]))
            usados.update(fila)
    n = 0
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    ocupados = [q["caixa"] for q in elementos if q.get("caixa") and not q.get("ignorar") and q.get("tipo") in ("botao", "botao_icone")]
    for gi, fila in enumerate(grupos, 1):
        acesa = []
        for j in fila:
            x, y, w, h = caixas[j][0]
            r = hsv[int(y * H):int((y + h) * H), int(x * W):int((x + w) * W)]
            acesa.append(float((r[..., 1].astype(int) * r[..., 2].astype(int)).mean()) if r.size else 0)
        esc = int(np.argmax(acesa))
        for pos, j in enumerate(fila):
            cx, dentro = caixas[j]
            for q in elementos:              # botão achado antes no mesmo lugar vira parte do grupo
                if q.get("caixa") and not q.get("ignorar") and q.get("tipo") in ("botao", "botao_icone", "campo") and _iou_(q["caixa"], cx) > 0.3:
                    q["ignorar"] = True
                    q["revisao"] = "faz parte do grupo de opção og%d" % gi
            n += 1
            nome = " ".join(str(t.get("texto") or "") for t in sorted(dentro, key=lambda t: t["caixa"][0])).strip()
            elementos.append(dict(id="og%d_%d" % (gi, pos + 1), tipo="botao", caixa=[round(v, 5) for v in cx], texto=nome, origem_ui=True,
                                  acao="opcao", grupo="og%d" % gi, escolhido=(pos == esc),
                                  revisao="opção do grupo og%d (%d opções; %s)" % (gi, len(fila), "marcada" if pos == esc else "não marcada")))
    if n:
        avisos.append("Grupos de opção: %d grupo(s), %d opções (só uma fica marcada)." % (len(grupos), n))
    return n


def _agrupar_opcoes(img, elementos):
    """(17/11, doug: Suave · Normal · Intensa, Escuro · Claro) botões do mesmo tamanho lado a lado, cada um com 1 ou 2
    palavras, viram um GRUPO de escolha única; o marcado é o mais aceso na imagem."""
    import cv2
    import numpy as np
    H, W = img.shape[:2]
    bs = [e for e in elementos if e.get("tipo") == "botao" and e.get("caixa") and not e.get("ignorar") and not e.get("grupo")
          and 1 <= len(str(e.get("texto") or "").split()) <= 2 and not e.get("acao")]
    # caixa do detector antigo (info/painel) do MESMO tamanho, na mesma linha e colada num botão curto = outro botão igual
    for e in list(bs):
        x, y, w, h = e["caixa"]
        for q in elementos:
            if q.get("tipo") not in ("info", "painel", "cartao") or q.get("ignorar") or not q.get("caixa") or q.get("manual"):
                continue
            qx, qy, qw, qh = q["caixa"]
            if abs((qy + qh / 2) - (y + h / 2)) < 0.3 * h and 0.8 < qw / w < 1.25 and 0.8 < qh / h < 1.25 and abs(qx - x) < 2.4 * w:
                if FORMA_23NOV.get("irmao_unico") and any(b_ is not q and _iou_(q["caixa"], b_["caixa"]) > 0.5 for b_ in bs):
                    continue                  # (25/11, tela 447: "Como Jogar" 2 vezes) já há botão neste lugar
                nome = _ler_nome(img, q["caixa"])
                q["tipo"] = "botao"
                q["texto"] = (nome or "opção").strip()[:30]
                q["revisao"] = "mesmo tamanho e linha do botão %s: botão irmão" % e["id"]
                bs.append(q)
    # (17/11, Configurações: Escuro · Claro) chave de 2 lados: um lado achado como botão-ícone, o outro como "info",
    # colados e da mesma altura → os dois viram botões do mesmo grupo
    soltos = [q for q in elementos if q.get("tipo") in ("botao_icone", "info") and q.get("caixa") and not q.get("ignorar") and not q.get("manual")
              and not q.get("grupo") and 0.04 <= q["caixa"][2] <= 0.25 and 1.1 <= q["caixa"][2] * W / max(1.0, q["caixa"][3] * H) <= 6
              and len(str(q.get("texto") or "").split()) <= 2]
    for a_ in soltos:
        for b_ in soltos:
            if a_ is b_ or a_.get("tipo") == b_.get("tipo") == "info" or b_["caixa"][0] <= a_["caixa"][0]:
                continue
            ax, ay, aw, ah = a_["caixa"]
            bx, by, bw, bh = b_["caixa"]
            if abs((ay + ah / 2) - (by + bh / 2)) < 0.3 * ah and 0.7 < bh / ah < 1.4 and 0 <= bx - (ax + aw) < 0.6 * aw:
                for q in (a_, b_):
                    if q.get("tipo") != "botao":
                        q["tipo"] = "botao"
                        q["texto"] = (q.get("texto") or _ler_nome(img, q["caixa"]) or "opção").strip()[:30]
                        q["revisao"] = "lado de uma chave de 2 opções (colado em %s)" % (b_ if q is a_ else a_)["id"]
                # o grupo já sai daqui (as duas metades têm larguras diferentes); marcado = o lado mais aceso
                if not a_.get("grupo") and not b_.get("grupo"):
                    hsv_ = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
                    def _acesa(c):
                        r_ = hsv_[int(c[1] * H):int((c[1] + c[3]) * H), int(c[0] * W):int((c[0] + c[2]) * W)]
                        return float((r_[..., 1].astype(int) * r_[..., 2].astype(int)).mean()) if r_.size else 0.0
                    gid = "oc%d" % (1 + sum(1 for q in elementos if str(q.get("grupo") or "").startswith("oc")) // 2)
                    esc = a_ if _acesa(a_["caixa"]) >= _acesa(b_["caixa"]) else b_
                    for q in (a_, b_):
                        q.update(acao="opcao", grupo=gid, escolhido=q is esc)
                        if q in bs:
                            bs.remove(q)
    # irmãos pelo desenho: palavra curta na mesma linha, no mesmo lugar relativo de um botão já achado = outro botão igual
    textos = [t for t in elementos if t.get("tipo") == "texto" and t.get("caixa") and not t.get("ignorar")]
    k_ = 0
    for e in list(bs):
        x, y, w, h = e["caixa"]
        dentro = _textos_dentro(e["caixa"], textos)
        if not dentro:
            continue
        t0 = max(dentro, key=lambda t: t["caixa"][2])
        rx = (t0["caixa"][0] + t0["caixa"][2] / 2) - x
        for t in textos:
            if t is t0 or not (1 <= len(str(t.get("texto") or "").split()) <= 2):
                continue
            if abs((t["caixa"][1] + t["caixa"][3] / 2) - (t0["caixa"][1] + t0["caixa"][3] / 2)) > 0.4 * h:
                continue
            cx = [t["caixa"][0] + t["caixa"][2] / 2 - rx, y, w, h]
            if cx[0] < 0 or cx[0] + w > 1 or abs(cx[0] - x) > 3.2 * w:
                continue
            if any(_iou_(cx, q["caixa"]) > 0.25 for q in elementos if q.get("tipo") in ("botao", "botao_icone", "campo", "deslizante", "chave") and q.get("caixa") and not q.get("ignorar")):
                continue
            k_ += 1
            novo = dict(id="ob%d" % k_, tipo="botao", caixa=[round(v, 5) for v in cx], texto=t.get("texto"), origem_ui=True,
                        revisao="mesmo desenho do botão %s na mesma linha (botão irmão)" % e["id"])
            elementos.append(novo)
            bs.append(novo)
    usados, n = set(), 0
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    for e in bs:
        if e["id"] in usados:
            continue
        x, y, w, h = e["caixa"]
        fila = [q for q in bs if q["id"] not in usados and abs((q["caixa"][1] + q["caixa"][3] / 2) - (y + h / 2)) < 0.35 * h
                and 0.7 < q["caixa"][2] / w < 1.4 and 0.7 < q["caixa"][3] / h < 1.4]
        fila.sort(key=lambda q: q["caixa"][0])
        # vizinhos de verdade: vão entre um e outro menor que a largura do botão
        seq = [fila[0]] if fila else []
        for q in fila[1:]:
            if q["caixa"][0] - (seq[-1]["caixa"][0] + seq[-1]["caixa"][2]) < 0.6 * w:
                seq.append(q)
        if len(seq) < 2 or not any(q is e for q in seq):
            continue
        n += 1
        acesa = []
        for q in seq:
            qx, qy, qw, qh = q["caixa"]
            r = hsv[int(qy * H):int((qy + qh) * H), int(qx * W):int((qx + qw) * W)]
            acesa.append(float((r[..., 1].astype(int) * r[..., 2].astype(int)).mean()) if r.size else 0.0)
        esc = int(np.argmax(acesa))
        for k, q in enumerate(seq):
            q["acao"], q["grupo"], q["escolhido"] = "opcao", "og%d" % n, k == esc
            q["revisao"] = (q.get("revisao") or "") + "; opção do grupo og%d (%d opções, escolha única)" % (n, len(seq))
            usados.add(q["id"])
    return n


def _ler_nome(img, caixa):
    """(17/11) nome curto escrito num botão (letra clara em fundo escuro OU escura em fundo claro): tenta os dois."""
    try:
        import cv2 as _cv
        import analisador as _A
        H_, W_ = img.shape[:2]
        x, y, w, h = caixa
        g = _cv.cvtColor(img[int(y * H_):int((y + h) * H_), int(x * W_):int((x + w) * W_)], _cv.COLOR_BGR2GRAY)
        if g.size == 0:
            return ""
        g = _cv.resize(g, None, fx=3, fy=3, interpolation=_cv.INTER_CUBIC)
        melhor = ""
        # o ícone do lado atrapalha a leitura: tenta também sem o pedaço da esquerda
        g2 = g[:, int(g.shape[1] * 0.3):]
        for cr in (255 - g, g, 255 - _cv.threshold(g, 0, 255, _cv.THRESH_BINARY + _cv.THRESH_OTSU)[1], 255 - g2, g2):
            nome = " ".join(t_["t"] for t_ in _A._tesseract(cr, 7) if re.search(r"[A-Za-zÀ-ú]{3}", t_["t"]))
            if len(nome) > len(melhor):
                melhor = nome
        return melhor
    except Exception:
        return ""
