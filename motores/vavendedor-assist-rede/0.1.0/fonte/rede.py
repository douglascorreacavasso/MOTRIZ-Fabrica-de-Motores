# -*- coding: utf-8 -*-
"""Leitura de páginas da internet para o VA (pesquisa online, vigia de promoção, Compras Paraguai).
Escrito pelo Claude em 02/12/2026. Só LÊ páginas públicas; nunca faz login nem compra.
Tudo que vem daqui é tratado como dado a conferir: vira "pendente" até o doug aprovar."""
import gzip
import html
import json
import re
import ssl
import urllib.parse
import urllib.request

AGENTE = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
LIMITE = 4 * 1024 * 1024


PESQUISADOR = r'E:\PROJETOS\Pesquisador\V3_AMPLIACAO'
_buscador = None


def _pelo_pesquisador(url):
    """pedido do doug (02/12): as pesquisas passam pelo programa de Pesquisa online. Usa a camada de rede dele
    (rotas, robots, quarentena); se ela não estiver disponível, cai na leitura simples daqui."""
    global _buscador
    import os
    import sys
    if not os.path.isdir(PESQUISADOR):
        return None
    try:
        if _buscador is None:
            if PESQUISADOR not in sys.path:
                sys.path.insert(0, PESQUISADOR)
            from camada_busca import Buscador
            _buscador = Buscador()
        reg = _buscador.buscar_pagina(url)
    except Exception:
        return None
    if reg.get('decisao') in ('lido', 'lido_truncado') and reg.get('corpo'):
        corpo = reg['corpo']
        if corpo[:2] == b'\x1f\x8b':
            corpo = gzip.decompress(corpo)
        return corpo.decode('utf-8', errors='replace'), reg.get('url_final') or url
    if reg.get('decisao') in ('sem_permissao', 'bloqueado_robots', 'limite_de_taxa', 'termo_recusado', 'bloqueado'):
        raise ValueError(f"o Pesquisador não entrou: {reg.get('decisao')} {reg.get('detalhe', '')}".strip())
    return None


def baixar(url, timeout=20):
    p = urllib.parse.urlparse(url)
    if p.scheme not in ('http', 'https') or not p.netloc:
        raise ValueError('link inválido (precisa começar com http:// ou https://)')
    r = _pelo_pesquisador(url)
    if r:
        return r
    req = urllib.request.Request(url, headers={'User-Agent': AGENTE, 'Accept-Language': 'pt-BR,pt;q=0.9,es;q=0.6,en;q=0.5',
                                               'Accept': 'text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8',
                                               'Accept-Encoding': 'gzip'})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        bruto = r.read(LIMITE + 1)[:LIMITE]
        if r.headers.get('Content-Encoding') == 'gzip':
            bruto = gzip.decompress(bruto)
        cod = r.headers.get_content_charset() or 'utf-8'
        return bruto.decode(cod, errors='replace'), r.geturl()


def texto_da_pagina(h):
    h = re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', h)
    h = re.sub(r'(?i)<br\s*/?>|</p>|</li>|</h\d>|</div>|</tr>', '\n', h)
    h = re.sub(r'(?s)<[^>]+>', ' ', h)
    h = html.unescape(h)
    linhas = [re.sub(r'[ \t\r\f\v]+', ' ', l).strip() for l in h.split('\n')]
    return '\n'.join(l for l in linhas if len(l) > 2)


def titulo_da_pagina(h):
    for pad in (r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', r'<title[^>]*>(.*?)</title>'):
        m = re.search(pad, h, re.I | re.S)
        if m:
            return html.unescape(m.group(1)).strip()[:200]
    return ''


def _para_num(s):
    s = s.strip().replace(' ', '')
    if re.search(r'\d\.\d{3},\d{2}$', s) or re.search(r'^\d+,\d{2}$', s):
        s = s.replace('.', '').replace(',', '.')
    elif re.search(r'\d,\d{3}\.\d{2}$', s):
        s = s.replace(',', '')
    else:
        s = s.replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None


def precos_da_pagina(h):
    """procura o preço pelos jeitos mais confiáveis primeiro: dados estruturados > meta > texto com R$/US$."""
    achados = []
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', h, re.S | re.I):
        try:
            dados = json.loads(m.group(1).strip())
        except Exception:
            continue
        pilha = [dados]
        while pilha:
            d = pilha.pop()
            if isinstance(d, list):
                pilha.extend(d)
            elif isinstance(d, dict):
                for k in ('price', 'lowPrice'):
                    if k in d:
                        v = _para_num(str(d[k]))
                        if v:
                            achados.append(('estruturado', v, str(d.get('priceCurrency', ''))))
                pilha.extend(v for v in d.values() if isinstance(v, (dict, list)))
    for pad in (r'<meta[^>]+(?:property|itemprop)=["\'](?:product:price:amount|og:price:amount|price)["\'][^>]+content=["\']([\d.,]+)',
                r'"(?:salePrice|minPrice|price|formattedPrice|discountPrice)"\s*:\s*"?(?:R\$|US\$|\$)?\s*([\d.,]+)'):
        for m in re.finditer(pad, h, re.I):
            v = _para_num(m.group(1))
            if v:
                achados.append(('meta', v, ''))
    txt = texto_da_pagina(h)[:200000]
    for m in re.finditer(r'(R\$|US\$|U\$|G\$)\s?([\d]{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)', txt):
        v = _para_num(m.group(2))
        if v:
            achados.append(('texto', v, m.group(1)))
    return achados


def melhor_preco(h):
    a = precos_da_pagina(h)
    for fonte in ('estruturado', 'meta', 'texto'):
        vs = [x for x in a if x[0] == fonte and 0.5 <= x[1] <= 500000]
        if vs:
            v = sorted(vs, key=lambda x: x[1])
            return {'preco': v[0][1], 'moeda': v[0][2], 'fonte': fonte, 'todos': [round(x[1], 2) for x in v[:12]]}
    return None


def ler_produto(url):
    h, final = baixar(url)
    return {'url': final, 'titulo': titulo_da_pagina(h), 'preco': melhor_preco(h), 'texto': texto_da_pagina(h)[:60000]}


def links_de_busca(termo):
    q = urllib.parse.quote_plus(termo)
    return {
        'Shopee · mais vendidos': f'https://shopee.com.br/search?keyword={q}&sortBy=sales',
        'Shopee · menor preço': f'https://shopee.com.br/search?keyword={q}&sortBy=price&order=asc',
        'Mercado Livre': f'https://lista.mercadolivre.com.br/{q}',
        'AliExpress · mais vendidos': f'https://pt.aliexpress.com/w/wholesale-{q}.html?SortType=total_tranpro_desc',
        'Compras Paraguai': f'https://www.comprasparaguai.com.br/busca/?q={q}',
        'Anatel (consulta pública)': 'https://sistemas.anatel.gov.br/mosaico/sch/publicView/consultarProdutoHomologado.xhtml',
        'Google': f'https://www.google.com/search?q={q}',
    }


def compras_paraguai(termo):
    """lê a busca pública do Compras Paraguai e devolve os preços em US$ que aparecerem (melhor esforço)."""
    url = links_de_busca(termo)['Compras Paraguai']
    h, final = baixar(url)
    txt = texto_da_pagina(h)
    valores = []
    for m in re.finditer(r'(?:US\$|U\$)\s?([\d]{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)', txt):
        v = _para_num(m.group(1))
        if v and 0.5 < v < 20000:
            valores.append(v)
    valores.sort()
    return {'url': final, 'precos_usd': valores[:40], 'menor': valores[0] if valores else None,
            'mediana': valores[len(valores) // 2] if valores else None, 'quantos': len(valores)}
