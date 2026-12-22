"""Documento técnico (Word .docx) de um motor — só biblioteca padrão do Python.
Gera: identificação, objetivo, funcionalidades, contrato (entradas/saídas/parâmetros/limites), referência de cada função
lida do código-fonte, exemplo de caso de uso (executado de verdade quando é seguro), como usar, qualidade (provas, treinos,
suíte do autor), versões, ligações no grafo, dependências, limites/riscos e o código do motor.py."""
import ast, base64, json, os, re, time, warnings, zipfile
from xml.sax.saxutils import escape
from . import contrato as C

# ----------------------------------------------------------------------------- escritor .docx mínimo
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
LIMPA = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
def _t(s): return escape(LIMPA.sub("", str(s if s is not None else "")))
class Doc:
    def __init__(self): self.c = []; self.imgs = []
    def _run(self, txt, b=False, i=False, mono=False, cor=None, tam=None):
        pr = ("<w:b/>" if b else "") + ("<w:i/>" if i else "") + ('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>' if mono else "") + \
             (f'<w:color w:val="{cor}"/>' if cor else "") + (f'<w:sz w:val="{tam}"/><w:szCs w:val="{tam}"/>' if tam else "")
        partes = str(txt).split("\n"); out = []
        for k, p in enumerate(partes):
            if k: out.append("<w:r><w:br/></w:r>")
            out.append(f'<w:r>{"<w:rPr>" + pr + "</w:rPr>" if pr else ""}<w:t xml:space="preserve">{_t(p)}</w:t></w:r>')
        return "".join(out)
    def p(self, *runs, estilo=None, alinha=None, antes=None, depois=None):
        ppr = (f'<w:pStyle w:val="{estilo}"/>' if estilo else "") + (f'<w:spacing w:before="{antes or 0}" w:after="{depois if depois is not None else 120}"/>' if (antes or depois is not None) else "") + (f'<w:jc w:val="{alinha}"/>' if alinha else "")
        corpo = "".join(r if isinstance(r, str) and r.startswith("<w:r") else self._run(r) for r in runs)
        self.c.append(f'<w:p>{"<w:pPr>" + ppr + "</w:pPr>" if ppr else ""}{corpo}</w:p>')
    def h(self, txt, n=1): self.p(txt, estilo=f"Titulo{n}")
    def b(self, txt, rotulo=None):
        corpo = (self._run(rotulo + " ", b=True) if rotulo else "") + self._run(txt)
        self.c.append(f'<w:p><w:pPr><w:pStyle w:val="Lista"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>{corpo}</w:p>')
    def codigo(self, txt, max_linhas=120):
        ls = str(txt).splitlines() or [""]
        if len(ls) > max_linhas: ls = ls[:max_linhas] + [f"… ({len(ls) - max_linhas} linhas omitidas)"]
        for l in ls: self.c.append(f'<w:p><w:pPr><w:pStyle w:val="Codigo"/></w:pPr>{self._run(l[:200] or " ", mono=True, tam=17)}</w:p>')
        self.c.append('<w:p><w:pPr><w:spacing w:after="60"/></w:pPr></w:p>')
    def tabela(self, linhas, cab=None, larguras=None):
        n = len(cab or linhas[0]); total = 9360; larguras = larguras or [total // n] * n
        grid = "".join(f'<w:gridCol w:w="{x}"/>' for x in larguras)
        def cel(v, i, h=False):
            sh = '<w:shd w:val="clear" w:color="auto" w:fill="1F2A3A"/>' if h else ""
            return f'<w:tc><w:tcPr><w:tcW w:w="{larguras[i]}" w:type="dxa"/>{sh}</w:tcPr><w:p><w:pPr><w:spacing w:after="0"/></w:pPr>{self._run(v, b=h, cor="FFFFFF" if h else None, tam=18)}</w:p></w:tc>'
        rows = ([f'<w:tr><w:trPr><w:tblHeader/></w:trPr>{"".join(cel(v, i, True) for i, v in enumerate(cab))}</w:tr>'] if cab else []) + \
               [f'<w:tr>{"".join(cel(v, i) for i, v in enumerate(r))}</w:tr>' for r in linhas]
        self.c.append(f'<w:tbl><w:tblPr><w:tblStyle w:val="Grade"/><w:tblW w:w="{total}" w:type="dxa"/><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(rows)}</w:tbl>')
        self.c.append('<w:p><w:pPr><w:spacing w:after="80"/></w:pPr></w:p>')
    def imagem_png(self, dados, cm=3.0):
        self.imgs.append(dados); rid = f"rIdImg{len(self.imgs)}"; e = int(cm * 360000)
        self.c.append(f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline><wp:extent cx="{e}" cy="{e}"/><wp:docPr id="{len(self.imgs)}" name="icone"/>'
                      f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{len(self.imgs)}" name="icone.png"/><pic:cNvPicPr/></pic:nvPicPr>'
                      f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{e}" cy="{e}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
    def quebra(self): self.c.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    def salvar(self, arq, titulo, rodape):
        estilos = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}>
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="pt-BR"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Titulo"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="0" w:after="120"/><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:color w:val="E8590C"/><w:sz w:val="52"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Titulo1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="2" w:color="E8590C"/></w:pBdr><w:spacing w:before="320" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="1F2A3A"/><w:sz w:val="32"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Titulo2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:color w:val="E8590C"/><w:sz w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Titulo3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="160" w:after="60"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:color w:val="1F2A3A"/><w:sz w:val="22"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Lista"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="40"/><w:ind w:left="720"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Codigo"><w:name w:val="Codigo"/><w:basedOn w:val="Normal"/><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="F2F4F7"/><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="120" w:right="120"/></w:pPr><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="17"/></w:rPr></w:style>
<w:style w:type="table" w:styleId="Grade"><w:name w:val="Grade"/><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4" w:color="C9CFD8"/><w:left w:val="single" w:sz="4" w:color="C9CFD8"/><w:bottom w:val="single" w:sz="4" w:color="C9CFD8"/><w:right w:val="single" w:sz="4" w:color="C9CFD8"/><w:insideH w:val="single" w:sz="4" w:color="C9CFD8"/><w:insideV w:val="single" w:sz="4" w:color="C9CFD8"/></w:tblBorders><w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>
</w:styles>'''
        numeracao = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'''
        rod = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {W}><w:p><w:pPr><w:jc w:val="center"/></w:pPr>{self._run(rodape + "  ·  página ", cor="808080", tam=16)}<w:r><w:rPr><w:color w:val="808080"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:rPr><w:color w:val="808080"/><w:sz w:val="16"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:rPr><w:color w:val="808080"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'''
        corpo = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{"".join(self.c)}<w:sectPr><w:footerReference w:type="default" r:id="rIdRod"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1270" w:right="1270" w:bottom="1270" w:left="1270" w:header="709" w:footer="560" w:gutter="0"/></w:sectPr></w:body></w:document>'''
        rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + \
               '<Relationship Id="rIdEst" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' + \
               '<Relationship Id="rIdNum" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>' + \
               '<Relationship Id="rIdRod" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>' + \
               "".join(f'<Relationship Id="rIdImg{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/img{i + 1}.png"/>' for i in range(len(self.imgs))) + "</Relationships>"
        tipos = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'''
        raiz = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>'
        agora = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        core = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>{_t(titulo)}</dc:title><dc:creator>MOTRIZ — Fábrica de Motores</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">{agora}</dcterms:created></cp:coreProperties>'
        os.makedirs(os.path.dirname(arq) or ".", exist_ok=True); tmp = arq + ".tmp"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", tipos); z.writestr("_rels/.rels", raiz); z.writestr("docProps/core.xml", core)
            z.writestr("word/document.xml", corpo); z.writestr("word/styles.xml", estilos); z.writestr("word/numbering.xml", numeracao)
            z.writestr("word/footer1.xml", rod); z.writestr("word/_rels/document.xml.rels", rels)
            for i, d in enumerate(self.imgs): z.writestr(f"word/media/img{i + 1}.png", d)
        os.replace(tmp, arq)

# ----------------------------------------------------------------------------- leitura do código
def _assinatura(f):
    a = f.args; nomes = [x.arg for x in a.args]; nd = len(a.defaults); out = []
    for k, n in enumerate(nomes):
        if k >= len(nomes) - nd:
            try: out.append(f"{n}={ast.unparse(a.defaults[k - (len(nomes) - nd)])}")
            except Exception: out.append(f"{n}=…")
        else: out.append(n)
    if a.vararg: out.append("*" + a.vararg.arg)
    if a.kwarg: out.append("**" + a.kwarg.arg)
    ret = ""
    if getattr(f, "returns", None) is not None:
        try: ret = " -> " + ast.unparse(f.returns)
        except Exception: pass
    return f"{f.name}({', '.join(out)}){ret}"
def ler_funcoes(arq):
    try:
        src = open(arq, encoding="utf-8", errors="ignore").read()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); t = ast.parse(src)
    except Exception: return None
    itens = []
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("_"):
            itens.append({"tipo": "função", "assinatura": _assinatura(n), "doc": ast.get_docstring(n) or "", "linha": n.lineno})
        elif isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
            ms = [{"assinatura": _assinatura(m), "doc": (ast.get_docstring(m) or "").split("\n")[0]} for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and (not m.name.startswith("_") or m.name == "__init__")]
            itens.append({"tipo": "classe", "assinatura": n.name, "doc": ast.get_docstring(n) or "", "linha": n.lineno, "metodos": ms})
    return {"doc": ast.get_docstring(t) or "", "linhas": src.count("\n") + 1, "itens": itens}
def ler_js(arq):
    src = open(arq, encoding="utf-8", errors="ignore").read()
    fs = [{"tipo": "função", "assinatura": f"{m.group(1)}({m.group(2).strip()})", "doc": "", "linha": src[:m.start()].count("\n") + 1}
          for m in re.finditer(r"(?:export\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)", src)]
    cs = [{"tipo": "classe", "assinatura": m.group(1), "doc": "", "linha": src[:m.start()].count("\n") + 1, "metodos": []} for m in re.finditer(r"class\s+([A-Za-z_$][\w$]*)", src)]
    return {"doc": "", "linhas": src.count("\n") + 1, "itens": (cs + fs)[:80]}

def _json(o):
    """JSON indentado, mas listas curtas de números/textos ficam numa linha só."""
    t = json.dumps(o, ensure_ascii=False, indent=2, default=str)
    return re.sub(r"\[\s*\n((?:\s*(?:-?[\d.eE+-]+|\"[^\"\n]{0,40}\"|true|false|null),?\s*\n)+)\s*\]", lambda m: "[" + ", ".join(x.strip().rstrip(",") for x in m.group(1).strip().splitlines()) + "]", t)
# ----------------------------------------------------------------------------- exemplo de caso de uso
CENARIOS = {
 "padroes": "achar um padrão que se repete numa série de dados (vendas por dia, sorteios, leituras de sensor) e dizer se é real ou acaso",
 "series": "analisar uma série no tempo (preço, temperatura, acessos) para suavizar, medir tendência e preparar previsão",
 "previsao": "prever o próximo valor de uma série a partir do histórico, para planejar estoque, agenda ou alerta",
 "risco": "medir o risco de uma decisão (investimento, compra, liberação) antes de executar",
 "validacao": "conferir se uma entrega (arquivo, release, relatório) passa nas regras antes de seguir para produção",
 "texto": "ler um texto (comentário, e-mail, avaliação) e extrair palavras, frequência e sentimento",
 "percepcao": "olhar uma imagem ou quadro de vídeo e separar o que interessa (objeto, região, rosto)",
 "fisica": "simular o comportamento físico de um objeto (queda, colisão, força) dentro de um jogo ou projeto 3D",
 "movimento": "planejar ou animar o movimento de um personagem, braço robótico ou câmera",
 "robotica": "planejar a ação de um robô (alcançar, pegar, desviar) e conferir se é possível",
 "evolucao": "gerar várias variações de uma solução e deixar a melhor evoluir por gerações",
 "otimizacao": "escolher a melhor combinação dentro de restrições (custo, tempo, espaço)",
 "memoria": "guardar o que foi aprendido em uma sessão e recuperar depois com confiança",
 "conhecimento": "organizar conhecimento em grafo e responder o que está ligado a quê",
 "design": "propor cores, ícones e composição coerentes para uma tela ou marca",
 "classificacao": "colocar cada item numa categoria (aprovado/reprovado, tipo de produto, tipo de evento)",
 "comercio": "apoiar uma venda: preço, oferta, comparação de anúncios e argumentos",
 "audio": "analisar ou gerar som (voz, música, efeito) para um programa",
 "emocao": "estimar o estado emocional de um texto, voz ou personagem",
 "material": "calcular propriedades de um material ou peça antes de imprimir ou fabricar",
 "ciencia": "testar uma hipótese com dados e dizer o que se sustenta",
 "vida": "simular vida artificial (agentes, crescimento, ecossistema)",
 "energia": "estimar consumo ou balanço de energia de um sistema",
 "tempo": "organizar eventos no tempo (agenda, rodadas, prazos)"}
def _exemplo_valor(nome, tipo):
    n = (nome or "").lower(); t = (tipo or "").lower()
    if "numero" in t and "lista" in t or re.search(r"valor|serie|lista|dados|numeros|values|series", n): return [12, 15, 14, 18, 30, 17, 16, 19]
    if t in ("texto", "str", "string") or re.search(r"texto|text|frase|mensagem|nome|prompt|query", n): return "O produto chegou rápido e funciona muito bem, recomendo."
    if t in ("numero", "float", "int", "inteiro") or re.search(r"^(n|k|x|y|limiar|fator|taxa|passos|quantidade|valor)$", n): return 3
    if "bool" in t: return True
    if "objeto" in t or "dict" in t: return {}
    if re.search(r"^(p|a|b|ponto|origem|destino)$", n): return [0.0, 1.0]
    return None
def exemplo_entrada(c):
    ex = c.get("exemplos") or []
    if ex and isinstance(ex[0], dict) and "entrada" in ex[0]: return ex[0]["entrada"], ex[0].get("esperado", ex[0].get("saida")), True
    e = {}
    for x in c.get("entradas", []):
        v = _exemplo_valor(x.get("nome"), x.get("tipo"))
        if v is None and x.get("obrigatorio", True): v = f"<preencher: {x.get('tipo') or 'valor'}>"
        if v is not None: e[x["nome"]] = v
    return e, None, False

# ----------------------------------------------------------------------------- o documento
def gerar(fab, sl, versao=None, destino=None, executar_exemplo=True):
    d = fab.detalhe(sl); m = d["motor"]
    if versao is None:  # versão em uso sem código (só ficha)? documenta a versão mais nova que tem código de verdade
        _, pa = fab.versao_pasta(sl)
        if not (C.arquivo_motor(pa) or os.path.isdir(os.path.join(pa, "fonte"))):
            for v in reversed(d["versoes"]):
                _, pv_ = fab.versao_pasta(sl, v["versao"])
                if C.arquivo_motor(pv_) or os.path.isdir(os.path.join(pv_, "fonte")): versao = v["versao"]; break
    versao, pasta = fab.versao_pasta(sl, versao); c = C.ler(pasta)
    imp = [k for k in d.get("codigo_importado", []) if k["versao"] == versao]
    doc = Doc(); hoje = time.strftime("%d/%m/%Y %H:%M")
    # capa
    png = None
    ic = m.get("icone") or ""; mm = re.search(r"data:image/png;base64,([A-Za-z0-9+/=]+)", ic)
    if mm:
        try: png = base64.b64decode(mm.group(1))
        except Exception: png = None
    doc.p("MOTRIZ · Fábrica de Motores", estilo=None, alinha="center")
    if png: doc.imagem_png(png, 3.2)
    doc.p(m["nome"], estilo="Titulo")
    doc.p(doc._run("Documento técnico do motor", i=True, cor="555555"), alinha="center")
    doc.p(doc._run(f"Versão documentada {versao}  ·  versão em uso {m.get('versao_ativa') or '—'}  ·  gerado em {hoje}", cor="555555", tam=18), alinha="center")
    # 1 identificação
    doc.h("1. Identificação")
    ident = [("Nome", m["nome"]), ("Identificador (slug)", sl), ("Versão documentada", versao), ("Versão em uso", m.get("versao_ativa") or "nenhuma ativa"),
             ("Categoria / conceito", m.get("categoria")), ("Origem", {"extraido": "extraído de um programa", "codigo_importado": "código real importado", "registrado": "registro (ficha)", "automatico": "criado no modo automático", "fundido": "fusão de motores"}.get(c.get("origem"), c.get("origem") or m.get("origem"))),
             ("Programa de origem", c.get("programa") or m.get("programa") or "—"), ("Fonte", c.get("fonte") or c.get("arquivo_original") or "—"), ("Linguagem", c.get("linguagem") or ("Python" if d["codigo"] else "—")),
             ("Executável na fábrica", f"sim (tem {os.path.basename(C.arquivo_motor(pasta))})" if C.arquivo_motor(pasta) else "não (só fonte/registro)"),
             ("Impressão digital do arquivo (SHA-1)", c.get("hash_fonte") or "—"), ("Licença", c.get("licenca") or "própria do autor"), ("Pasta na fábrica", os.path.relpath(pasta, fab.raiz).replace("\\", "/"))]
    doc.tabela([[a, b] for a, b in ident], ["Campo", "Valor"], [3000, 6360])
    # 2 objetivo
    doc.h("2. Objetivo e descrição")
    doc.p(c.get("objetivo") or m.get("descricao") or c.get("descricao") or "Sem descrição registrada.")
    if c.get("descricao") and c.get("descricao") != (c.get("objetivo") or m.get("descricao")): doc.p(c["descricao"])
    if c.get("nota"): doc.p(doc._run("Observação: ", b=True), doc._run(c["nota"]))
    if c.get("como_funciona"): doc.h("Como funciona", 2); doc.p(c["como_funciona"])
    if c.get("como_ligar"): doc.h("Como ligar num programa", 2); doc.p(c["como_ligar"])
    if c.get("serve_pra"): doc.p(doc._run("Serve para: ", b=True), doc._run(", ".join(c["serve_pra"]) + "."))
    # 3 funcionalidades
    doc.h("3. Funcionalidades")
    caps = c.get("capacidades") or []
    if caps:
        doc.p("O motor oferece estas peças (funções ou blocos):")
        for k in caps[:40]: doc.b(str(k))
    else: doc.p("Nenhuma capacidade declarada no contrato.")
    if c.get("funcao_principal"): doc.p(doc._run("Função principal (chamada pelo adaptador): ", b=True), doc._run(f"{c['funcao_principal']}() em {c.get('arquivo_original')}", mono=True))
    if c.get("fluxo") or c.get("plano"):
        fl = c.get("fluxo") or c.get("plano"); doc.h("Fluxo interno", 2); doc.codigo(json.dumps(fl, ensure_ascii=False, indent=1), 40)
    if c.get("modulos"):
        doc.h("Módulos do código real", 2)
        doc.tabela([[x["arquivo"], str(x.get("linhas", "")), ", ".join(x.get("funcoes", [])[:8]) or "—"] for x in c["modulos"][:20]], ["Arquivo", "Linhas", "Funções principais"], [3400, 900, 5060])
    # 4 contrato
    doc.h("4. Interface (contrato)")
    doc.h("Entradas", 2)
    ent = c.get("entradas") or []
    doc.tabela([[e.get("nome"), e.get("tipo", ""), "sim" if e.get("obrigatorio", True) else "não", e.get("descricao", "")] for e in ent] or [["—", "", "", "o contrato não declara entradas"]], ["Nome", "Tipo", "Obrigatória", "Descrição"], [2200, 1800, 1300, 4060])
    doc.h("Saídas", 2)
    doc.tabela([[e.get("nome"), e.get("tipo", ""), e.get("descricao", "")] for e in (c.get("saidas") or [])] or [["—", "", "não declaradas"]], ["Nome", "Tipo", "Descrição"], [2600, 2000, 4760])
    doc.h("Parâmetros ajustáveis (treináveis)", 2)
    pars = c.get("parametros") or []
    doc.tabela([[p.get("nome"), str(p.get("padrao")), "–".join(map(str, p["faixa"])) if p.get("faixa") else ", ".join(map(str, p.get("opcoes", []))), p.get("efeito", "")] for p in pars] or [["—", "", "", "sem parâmetros: o treino não se aplica"]], ["Nome", "Padrão", "Faixa", "Efeito"], [2000, 1200, 1700, 4460])
    lim = c.get("limites") or {}
    doc.h("Limites de execução", 2)
    doc.b(f"{lim.get('ms_por_chamada', '—')} ms por chamada", "Tempo:"); doc.b(f"{lim.get('memoria_mb', '—')} MB", "Memória:"); doc.b("permitida" if lim.get("rede") else "bloqueada (roda isolado, sem internet)", "Rede:")
    prob = C.validar(c)
    if prob: doc.p(doc._run("Problemas no contrato: ", b=True, cor="C92A2A"), doc._run("; ".join(prob)))
    # 5 referência das funções
    doc.h("5. Referência técnica das funções")
    arqs = []
    fonte = os.path.join(pasta, "fonte")
    if C.arquivo_motor(pasta): arqs.append(C.arquivo_motor(pasta))
    for r, ds, fs in os.walk(fonte):
        ds[:] = sorted(x for x in ds if x not in ("tests", "test", "testes", "__pycache__", "node_modules"))
        for f in sorted(fs):
            if f.endswith((".py", ".js", ".mjs")) and not f.startswith("test_"): arqs.append(os.path.join(r, f))
    total = 0
    if not arqs: doc.p("Não há código-fonte dentro da fábrica para este motor (só a ficha de registro).")
    for a in arqs[:25]:
        info = ler_funcoes(a) if a.endswith(".py") else ler_js(a)
        if not info or not info["itens"]: continue
        doc.h(os.path.relpath(a, pasta).replace("\\", "/") + f"  ({info['linhas']} linhas)", 2)
        if info["doc"]: doc.p(doc._run(info["doc"][:600], i=True))
        for it in info["itens"]:
            if total >= 120: break
            total += 1
            pre = ("class " if it["tipo"] == "classe" else ("def " if a.endswith(".py") else "function "))
            doc.p(doc._run(pre + it["assinatura"], mono=True, b=True, tam=18), doc._run(f"   linha {it['linha']}", cor="808080", tam=16), depois=40)
            if it["doc"]: doc.p(it["doc"][:500], depois=60)
            for mt in it.get("metodos", [])[:15]: doc.b((" — " + mt["doc"][:140]) if mt["doc"] else "", mt["assinatura"])
    if total >= 120: doc.p(doc._run("(Lista cortada em 120 itens; o restante está na pasta fonte/.)", i=True))
    # 6 caso de uso
    doc.h("6. Exemplo de caso de uso")
    cat = (m.get("categoria") or "").lower(); cons = [x["programa"] for x in d["consumidores"]]
    proprio = (c.get("objetivo") or "").strip() or next((t for t in [(c.get("descricao") or "").strip()] if t and not t.startswith(("Módulo ", "Motor registrado"))), "")
    cen = CENARIOS.get(cat, "usar esta função isolada dentro de outro programa, sem copiar o código do programa de origem")
    alvo = (cons[0] if cons else "um programa")
    if proprio:
        doc.p(doc._run("Cenário: ", b=True), doc._run(f"{alvo} precisa do que este motor faz: {proprio.rstrip('.')}. Em vez de reescrever essa lógica, ele chama o motor {m['nome']} pela fábrica, que valida a entrada, roda o motor isolado e devolve a saída no formato do contrato."))
    else:
        doc.p(doc._run("Cenário: ", b=True), doc._run(f"{alvo} precisa {cen}. Em vez de reescrever essa lógica, ele chama o motor {m['nome']} pela fábrica, que valida a entrada, roda o motor isolado e devolve a saída no formato do contrato."))
        doc.p(doc._run("Atenção: o código não traz documentação própria; este cenário vem da categoria do motor (" + (cat or "geral") + ") e deve ser confirmado lendo a referência das funções acima.", i=True, cor="8A5A00"))
    if cons: doc.p(doc._run("Quem já usa: ", b=True), doc._run(", ".join(cons[:12])))
    ent_ex, saida_ex, autoral = exemplo_entrada(c)
    doc.h("Entrada de exemplo", 2); doc.codigo(_json(ent_ex), 40)
    executou = None
    pode = bool(C.arquivo_motor(pasta)) and (autoral or c.get("origem") not in ("extraido", "codigo_importado"))
    if executar_exemplo and pode:
        r = C.rodar(pasta, [{"entrada": ent_ex, "parametros": C.parametros_padrao(c)}], limite_s=20)
        if r.get("resultados"): executou = r["resultados"][0]
        else: executou = {"ok": False, "saida": r}
    doc.h("Saída", 2)
    if executou is not None:
        doc.p(doc._run(f"Saída real, executada pela fábrica em {hoje} ({round(executou.get('ms', 0), 1)} ms):", i=True))
        doc.codigo(_json(executou.get("saida")), 60)
    elif saida_ex is not None:
        doc.p(doc._run("Saída esperada (exemplo do contrato):", i=True)); doc.codigo(_json(saida_ex), 60)
    else:
        doc.p("Este motor não foi executado na geração do documento: " + ("ele não tem motor.py dentro da fábrica." if not C.arquivo_motor(pasta) else "é código extraído/importado e a fábrica só roda com exemplos de verdade, para não executar código de terceiros com dados inventados.") +
              " Para ativar: Bancada → Gerar adaptador → preencher um exemplo real → Provar.")
    doc.h("Passo a passo no Studio", 2)
    for i, s in enumerate(["Abra o MOTRIZ (ABRIR-MOTRIZ.bat) e procure o motor no Galpão.", "Na Bancada confira o contrato e os parâmetros.", "Rode o Banco de Provas; só versão aprovada pode ser ativada.",
                           "Em Conexões, ligue o motor ao programa que vai usar.", "Exporte o pacote .motor se quiser levar o motor para outro PC."], 1): doc.p(doc._run(f"{i}. ", b=True), doc._run(s), depois=40)
    # 7 como usar em código
    doc.h("7. Como chamar pelo código")
    doc.codigo(f'''# dentro da pasta do MOTRIZ
from motriz import contrato as C
pasta = r"{os.path.relpath(pasta, fab.raiz)}"
resultado = C.rodar(pasta, [{{"entrada": {json.dumps(ent_ex, ensure_ascii=False)[:300]}, "parametros": {{}}}}])
print(resultado["resultados"][0]["saida"])''')
    doc.p("Cada chamada roda num processo Python isolado (python -I), com tempo limite; se o motor falhar, o programa que chamou não cai.")
    # 8 qualidade
    doc.h("8. Qualidade: provas, treinos e testes")
    pv = d["provas"]
    if pv:
        ult = pv[0]; doc.p(doc._run(f"Última prova: {time.strftime('%d/%m/%Y %H:%M', time.localtime(ult['quando']))}, versão {ult['versao']} — ", b=True), doc._run("APROVADA" if ult["aprovado"] else "REPROVADA", b=True, cor="2B8A3E" if ult["aprovado"] else "C92A2A"))
        doc.tabela([[x.get("prova", ""), "ok" if x.get("ok") else ("—" if x.get("ok") is None else "falhou"), str(x.get("volume", "")), str(x.get("detalhe", ""))[:220]] for x in ult["resultado"].get("provas", [])],
                   ["Prova", "Resultado", "Volume", "Detalhe"], [2600, 1000, 1500, 4260])
        if len(pv) > 1:
            doc.h("Provas anteriores", 3)
            doc.tabela([[time.strftime("%d/%m/%Y %H:%M", time.localtime(p["quando"])), p["versao"], "aprovado" if p["aprovado"] else "reprovado"] for p in pv[1:]], ["Quando", "Versão", "Resultado"], [3000, 2000, 4360])
    else: doc.p("Nenhuma prova registrada ainda. Sem prova aprovada, nenhuma versão pode virar a versão em uso.")
    if d["treinos"]:
        doc.h("Treinos", 2)
        doc.tabela([[time.strftime("%d/%m/%Y %H:%M", time.localtime(t["quando"])), t["versao"], str(t["resultado"].get("teste_antes", "")), str(t["resultado"].get("teste_depois", "")), json.dumps(t["resultado"].get("parametros", {}), ensure_ascii=False)[:120]] for t in d["treinos"]],
                   ["Quando", "Versão", "Acerto antes", "Acerto depois", "Parâmetros achados"], [1700, 1000, 1300, 1300, 4060])
    for k in d.get("codigo_importado", []):
        if k.get("suite"): doc.p(doc._run(f"Suíte de testes do autor (v{k['versao']}): ", b=True), doc._run(k["suite"].get("resumo", "")))
    # 9 versões
    doc.h("9. Versões e histórico")
    doc.tabela([[v["versao"], v["estado"], time.strftime("%d/%m/%Y", time.localtime(v["criado"])), (v["nota"] or "")[:160]] for v in d["versoes"]], ["Versão", "Estado", "Data", "Nota"], [1500, 1400, 1400, 5060])
    if d["diario"]:
        doc.h("Diário", 2)
        for x in d["diario"][:12]: doc.b(x["texto"][:200], time.strftime("%d/%m %H:%M", time.localtime(x["quando"])))
    # 10 grafo
    doc.h("10. Ligações no grafo de conhecimento")
    no = fab.b.q("SELECT id FROM nos WHERE tipo='motor' AND nome=?", (m["nome"],))
    if no:
        lig = fab.b.q("""SELECT a.tipo rel, n.tipo, n.nome, a.peso FROM arestas a JOIN nos n ON n.id=a.destino WHERE a.origem=?
                         UNION ALL SELECT a.tipo, n.tipo, n.nome, a.peso FROM arestas a JOIN nos n ON n.id=a.origem WHERE a.destino=? ORDER BY 4 DESC LIMIT 40""", (no[0]["id"], no[0]["id"]))
        doc.tabela([[x["rel"], x["tipo"], x["nome"][:60], f"{x['peso']:.2f}"] for x in lig] or [["—", "", "sem ligações", ""]], ["Relação", "Tipo", "Com", "Peso"], [2300, 1600, 4260, 1200])
    else: doc.p("O motor ainda não tem nó no grafo.")
    # 11 dependências
    doc.h("11. Dependências")
    deps = c.get("dependencias") or []
    doc.p(", ".join(deps) if deps else "Nenhuma além da biblioteca padrão do Python.")
    # 12 limites
    doc.h("12. Limites e riscos conhecidos")
    riscos = []
    if c.get("origem") in ("extraido", "codigo_importado"): riscos.append("O contrato foi deduzido do código (nome e argumentos da função principal). Revise na Bancada antes de usar em produção.")
    riscos += c.get("limites_honestos", [])
    if not C.arquivo_motor(pasta): riscos.append("Não tem motor.py: a fábrica guarda o código, mas ainda não executa este motor.")
    if "alto" in str(c.get("acoplamento", "")): riscos.append("Acoplamento alto: o módulo depende de interface gráfica e pode não rodar isolado.")
    if c.get("linguagem") == "JavaScript": riscos.append("Módulo JavaScript: roda no navegador ou Node, não pelo executor Python da fábrica.")
    if not pv or not any(p["aprovado"] for p in pv): riscos.append("Ainda sem prova aprovada.")
    if not c.get("exemplos"): riscos.append("Sem exemplos com resposta certa: o treino não tem como medir acerto.")
    if c.get("observacao_importacao"): riscos.append(c["observacao_importacao"])
    for x in riscos or ["Nenhum risco extra além dos limites do contrato."]: doc.b(x)
    # 13 código
    if d["codigo"] and len(d["codigo"].splitlines()) <= 220:
        doc.h(f"13. Código do motor ({os.path.basename(C.arquivo_motor(pasta) or 'motor.py')})"); doc.codigo(d["codigo"], 220)
    destino = destino or os.path.join(fab.dir_dados, "exportados", "documentos", f"{sl}-{versao}.docx")
    doc.salvar(destino, f"{m['nome']} — documento técnico", f"MOTRIZ · {m['nome']} v{versao}")
    fab.b.log(sl, f"documento técnico Word gerado (v{versao})")
    return {"arquivo": destino, "executou_exemplo": executou is not None, "funcoes_documentadas": total}
