"""OLHEIRO: Lê a página de um produto, acha nome, preço e estoque, e avisa o que mudou."""
import html, re, unicodedata
from difflib import SequenceMatcher
from html.parser import HTMLParser
from p_util import num
VAZIO = {"br", "img", "input", "meta", "link", "hr", "source", "area", "base", "col", "embed", "track", "wbr"}
FORA = {"script", "style", "noscript", "template", "svg", "head"}
class Arvore(HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.raiz = dict(t="", a={}, f=[], p=None); s.at = s.raiz; s.ld = []; s.meta = {}; s.js = None; s.muda = 0; s.tit = ""; s.emt = False
    def handle_starttag(s, t, at):
        a = {k: v or "" for k, v in at}
        if t == "meta": s.meta[(a.get("property") or a.get("name") or a.get("itemprop") or "").lower()] = a.get("content", "")
        if t == "title": s.emt = True
        if t == "script" and "ld+json" in a.get("type", ""): s.js = ""
        n = dict(t=t, a=a, f=[], p=s.at); s.at["f"].append(n)
        if t not in VAZIO: s.at = n
        if t in FORA: s.muda += 1
    def handle_startendtag(s, t, at): s.handle_starttag(t, at); (s.handle_endtag(t) if t not in VAZIO else None)
    def handle_endtag(s, t):
        if t == "script" and s.js is not None: s.ld.append(s.js); s.js = None
        if t == "title": s.emt = False
        n = s.at
        while n["p"] is not None and n["t"] != t: n = n["p"]
        if n["p"] is not None:
            m = s.at
            while m is not n: s.muda -= m["t"] in FORA; m = m["p"]
            s.muda -= t in FORA; s.at = n["p"]
    def handle_data(s, d):
        if s.js is not None: s.js += d
        elif s.emt: s.tit += d
        elif not s.muda and d.strip(): s.at["f"].append(" ".join(d.split()))
PRE = re.compile(r"(?:(R\$|US\$|BRL|USD|EUR|€|\$)\s*)(\d{1,3}(?:[.\s]\d{3})+(?:,\d{1,2})?|\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?!\d)")
def valor(t):
    """1.299,90 e 1,299.90 dão o mesmo número."""
    t = re.sub(r"\s", "", str(t)); t = re.sub(r"[^\d.,]", "", t)
    if not re.search(r"\d", t): return None
    v, q = t.rfind(","), t.rfind("."); m = max(v, q)
    if m >= 0 and len(t) - m - 1 in (1, 2): return float(re.sub(r"[.,]", "", t[:m]) + "." + t[m + 1:])
    return float(re.sub(r"[.,]", "", t))
sem = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
NAO = re.compile(r"esgotad|indisponivel|sem estoque|fora de estoque|out of stock|sold out|avise-?me|unavailable|em falta"); SIM = re.compile(r"em estoque|comprar|adicionar ao carrinho|disponivel|in stock|add to cart|pronta entrega|unidades? restantes?")
def texto(n):
    o = []; p = [n]
    while p:
        q = p.pop()
        if isinstance(q, str): o.append(q)
        else: p += q["f"][::-1]
    return " ".join(o)
def blocos(r):
    o = []; p = [r]
    while p:
        q = p.pop(); d = [x for x in q["f"] if isinstance(x, str)]
        if d: o.append((q, texto(q) if len(q["f"]) < 12 else " ".join(d)))
        p += [x for x in q["f"][::-1] if not isinstance(x, str)]
    return o
def _ld(v, o):
    if isinstance(v, list): [_ld(x, o) for x in v]
    elif isinstance(v, dict):
        t = v.get("@type", ""); t = t if isinstance(t, list) else [t]
        if "Product" in t or "ProductGroup" in t: o.append(v)
        else: [_ld(x, o) for x in v.values()]
def ler(pag):
    import json
    if not isinstance(pag, str) or not pag.strip(): raise ValueError("a página precisa ser um texto em HTML")
    if len(pag) > 6_000_000: raise ValueError("página grande demais")
    A = Arvore(); A.feed(pag); A.close(); P = []
    for j in A.ld:
        try: _ld(json.loads(j), P)
        except ValueError: pass
    r = dict(nome=None, preco=None, moeda=None, tem=None, de_onde=None)
    if P:
        o = P[0].get("offers") or {}; o = o[0] if isinstance(o, list) and o else o; o = o if isinstance(o, dict) else {}; pr = o.get("price", o.get("lowPrice")); d = str(o.get("availability", "")); r.update(nome=P[0].get("name"), preco=None if pr in (None, "") else valor(pr), moeda=o.get("priceCurrency"), tem=None if not d else bool(re.search(r"InStock|LimitedAvailability|PreOrder", d)), de_onde="ficha do produto")
    if r["preco"] is None:
        for k in ("product:price:amount", "og:price:amount", "price"):
            if A.meta.get(k) and valor(A.meta[k]) is not None: r.update(preco=valor(A.meta[k]), moeda=A.meta.get(k.replace("amount", "currency")) or r["moeda"], de_onde="etiqueta da página"); break
    B = blocos(A.raiz)
    if r["preco"] is None:
        c = []
        for i, (n, t) in enumerate(B):
            m = PRE.search(t)
            if not m: continue
            u = n; cl = ""; tags = set()
            for _ in range(4):
                if u is None: break
                cl += " " + (u["a"].get("class", "") + " " + u["a"].get("id", "") + " " + u["a"].get("itemprop", "")).lower(); tags.add(u["t"]); u = u["p"]
            ts = sem(t); s = 3 * bool(re.search(r"price|preco|valor", cl)) + 2 * bool(re.search(r"sale|final|current|best|atual|avista|promo", cl)) - 6 * (bool(tags & {"del", "s", "strike"}) or bool(re.search(r"old|antig|list-?price|was|riscad|from-?price", cl))) - 5 * bool(re.search(r"\d+\s*x\b|\bde:? r\$|parcel|frete|economi|cupom|acima de", ts)) + 1.5 * bool(re.search(r"a vista|pix|\bpor:? r\$", ts)) - 4 * bool(re.search(r"related|relacionad|recomend|similar|carousel|shipping|frete|install|parcel", cl)) - .01 * i
            c.append((s, -i, valor(m[2]), m[1]))
        if c: s, _, v, mo = max(c); r.update(preco=v, moeda={"R$": "BRL", "$": "USD", "US$": "USD", "€": "EUR"}.get(mo, mo), de_onde="texto da página")
    if r["tem"] is None: T = sem(" ".join(t for n, t in B)); r["tem"] = False if NAO.search(T) else True if SIM.search(T) else None
    if not r["nome"]: h = [t for n, t in B if n["t"] == "h1"]; r["nome"] = (h or [A.meta.get("og:title") or A.tit.strip() or None])[0]
    r["nome"] = html.unescape(str(r["nome"])).strip() if r["nome"] else None; return r, [t for n, t in B]
def barulho(t): return re.sub(r"\b\d{1,2}[:h]\d{2}(:\d{2})?\b|\b\d{1,2}/\d{1,2}(/\d{2,4})?\b|\b\d+ (pessoas?|visualizacoes|minutos?|horas?|segundos?|views)\b", "#", sem(t))
def comparar(a, b, ta, tb, ignora):
    A, B = ([x for x in map(barulho, t) if not any(sem(i) in x for i in ignora)] for t in (ta, tb)); m = SequenceMatcher(None, A, B, autojunk=False); sai, ent = [], []
    for o, i, j, k, l in m.get_opcodes():
        if o != "equal": sai += A[i:j]; ent += B[k:l]
    r = {"preco_antes": a["preco"], "variacao_pct": None, "voltou_ao_estoque": a["tem"] is False and b["tem"] is True, "acabou": a["tem"] is True and b["tem"] is False, "textos_que_sairam": sai[:50], "textos_que_entraram": ent[:50]}
    if a["preco"] and b["preco"] is not None and a["moeda"] == b["moeda"]: r["variacao_pct"] = round(100 * (b["preco"] / a["preco"] - 1), 2)
    return r
def calcular(e, p):
    b, tb = ler(e.get("pagina")); r = dict(b)
    if e.get("pagina_antes") is not None:
        a, ta = ler(e["pagina_antes"]); ig = e.get("ignorar", [])
        if not isinstance(ig, list): raise ValueError("'ignorar' precisa ser uma lista de textos")
        r.update(comparar(a, b, ta, tb, ig)); mv = num(p, "aviso_pct", 0, 1000, 1.); v = r["variacao_pct"]
        r["avisar"] = bool(r["voltou_ao_estoque"] or r["acabou"] or v is not None and abs(v) >= mv or (a["preco"] is None) != (b["preco"] is None)); r["resumo"] = "; ".join(x for x in [v and abs(v) >= mv and f"preço {'caiu' if v < 0 else 'subiu'} {abs(v):.1f}%".replace(".", ","), r["voltou_ao_estoque"] and "voltou ao estoque", r["acabou"] and "acabou o estoque"] if x) or "nada importante mudou"
    return r

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
