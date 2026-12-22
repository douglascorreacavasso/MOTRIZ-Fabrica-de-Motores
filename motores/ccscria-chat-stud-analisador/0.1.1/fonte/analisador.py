# -*- coding: utf-8 -*-
"""CRIA CHAT · analisador do texto colado (Claude, 02/12/2026, para o doug).

Recebe um texto inteiro (dados da empresa + cardápio/serviços + horários + contatos) e separa em:
empresa, produtos (nome, categoria, preço, tamanhos, descrição), categorias, horários, contatos, extras e perguntas frequentes.
Só regras (expressões regulares); nada de modelo externo. O que não entendeu volta em `nao_entendido` para conferência.
"""
import re
import unicodedata

PRECO = r'(?:R\$\s*)?(\d{1,4}(?:\.\d{3})*,\d{2}|\d{1,4}\.\d{2}(?!\d)|R\$\s*\d{1,4})'
RE_PRECO = re.compile(PRECO)
RE_TAM = re.compile(r'\b(broto|pequena|m[eé]dia|grande|gigante|fam[ií]lia|individual|[PMG]|GG|\d{2,4}\s?(?:ml|g|cm|l|kg))\b\s*[:\-–=]?\s*' + PRECO, re.I)
DIAS = r'(seg(?:unda)?|ter(?:[cç]a)?|qua(?:rta)?|qui(?:nta)?|sex(?:ta)?|s[aá]b(?:ado)?|dom(?:ingo)?|feriados?|todos os dias|diariamente|fins? de semana)'
RE_DIA = re.compile(r'\b' + DIAS + r'\b', re.I)
RE_HORA = re.compile(r'\b([01]?\d|2[0-3])\s?(?:h|:)\s?([0-5]\d)?\b', re.I)
RE_TEL = re.compile(r'(?:\+?55\s?)?\(?\b\d{2}\)?\s?9?\s?\d{4}[\s\-.]?\d{4}\b')
RE_EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')
RE_SITE = re.compile(r'\b(?:https?://|www\.)[^\s,;]+', re.I)
RE_INSTA = re.compile(r'(?:instagram(?:\.com/)?\s*[:/]?\s*@?|(?<![\w.])@)([a-z0-9_.]{3,30})', re.I)
RE_CEP = re.compile(r'\b\d{5}-?\d{3}\b')
RE_END = re.compile(r'^\s*(?:endere[cç]o\s*[:\-]?\s*)?((?:rua|r\.|av\.?|avenida|alameda|al\.|travessa|tv\.|rodovia|estrada|pra[cç]a|largo)\s.+)$', re.I)
RE_ANO = re.compile(r'\b(?:desde|fundad[ao] em|criad[ao] em|aberta em|inaugurad[ao] em|nasceu em|em)\s+(\d{4})\b', re.I)
SECOES_INFO = ('horario', 'horarios', 'funcionamento', 'endereco', 'contato', 'contatos', 'sobre', 'quem somos', 'historia',
               'formas de pagamento', 'pagamento', 'entrega', 'delivery', 'informacoes', 'redes sociais', 'atendimento', 'perguntas frequentes', 'duvidas')


def sem_acento(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s or '') if unicodedata.category(c) != 'Mn').lower()


def para_numero(txt):
    t = txt.replace('R$', '').strip()
    if ',' in t:
        t = t.replace('.', '').replace(',', '.')
    try:
        return round(float(t), 2)
    except ValueError:
        return None


def limpar_nome(s):
    s = re.sub(r'[.\u2026]{2,}', ' ', s)          # pontilhado do cardápio
    s = re.sub(r'\s*[-–—:|=]+\s*$', '', s.strip())
    s = re.sub(r'^\s*(?:\d{1,3}\s*[-.)]\s+|[•*\-–·]\s*)', '', s)  # número ou marcador na frente
    return re.sub(r'\s{2,}', ' ', s).strip(' -–:')


def e_titulo(linha):
    """Linha curta, sem preço, que parece cabeçalho de seção (PIZZAS, Bebidas:, ## Doces...)."""
    l = linha.strip().strip('#*=_ ').strip()
    if not l or len(l) > 40 or RE_PRECO.search(l):
        return None
    if l.endswith(':') or l.isupper() or linha.strip().startswith('#') or re.match(r'^[=*_\-]{2,}.*[=*_\-]{2,}$', linha.strip()):
        t = l.rstrip(':').strip()
        if len(t.split()) <= 5:
            return t[:1].upper() + t[1:].lower() if t.isupper() else t
    return None


def analisar(texto):
    linhas = [l.rstrip() for l in (texto or '').replace('\r', '').split('\n')]
    out = {
        'empresa': {'nome': '', 'fundacao': '', 'descricao': '', 'cidade': '', 'endereco': ''},
        'produtos': [], 'categorias': [], 'horarios': [], 'contatos': {'telefone': '', 'whatsapp': '', 'email': '', 'instagram': '', 'site': '', 'endereco': ''},
        'extras': {'taxa_entrega': '', 'pagamento': '', 'pedido_minimo': '', 'tempo_entrega': ''}, 'faq': [], 'nao_entendido': [],
    }
    emp, ctt, ext = out['empresa'], out['contatos'], out['extras']
    categoria = ''
    secao_info = None
    ultimo = None
    descricao_partes = []
    pergunta = None
    nid = 0

    for i, bruta in enumerate(linhas):
        linha = bruta.strip()
        if not linha:
            ultimo = None
            continue
        sl = sem_acento(linha)

        # ---- campos rotulados "Nome: ..." etc.
        m = re.match(r'^(nome|empresa|raz[aã]o social|nome fantasia)\s*[:\-]\s*(.+)$', linha, re.I)
        if m and not emp['nome']:
            emp['nome'] = m.group(2).strip(); continue
        m = re.match(r'^(cidade)\s*[:\-]\s*(.+)$', linha, re.I)
        if m:
            emp['cidade'] = m.group(2).strip(); continue

        # ---- perguntas frequentes (P:/R: ou linha terminando com ?)
        m = re.match(r'^(?:p|pergunta)\s*[:\-]\s*(.+)$', linha, re.I)
        if m or (linha.endswith('?') and len(linha) < 140 and not RE_PRECO.search(linha)):
            pergunta = (m.group(1) if m else linha).strip(); continue
        m = re.match(r'^(?:r|resposta)\s*[:\-]\s*(.+)$', linha, re.I)
        if pergunta:
            out['faq'].append({'pergunta': pergunta, 'resposta': (m.group(1) if m else linha).strip()}); pergunta = None; continue

        # ---- contatos e endereço (valem em qualquer lugar)
        achou_info = False
        for em in RE_EMAIL.findall(linha):
            ctt['email'] = ctt['email'] or em; achou_info = True
        for st in RE_SITE.findall(linha):
            if 'instagram' in st.lower():
                ctt['instagram'] = ctt['instagram'] or '@' + st.rstrip('/').split('/')[-1]
            else:
                ctt['site'] = ctt['site'] or st
            achou_info = True
        if re.search(r'instagram|insta\b|@[a-z0-9_.]{3,}', sl) and not RE_EMAIL.search(linha):
            mi = RE_INSTA.search(linha)
            if mi and not ctt['instagram']:
                ctt['instagram'] = '@' + mi.group(1).strip('.'); achou_info = True
        tels = [t for t in RE_TEL.findall(linha) if len(re.sub(r'\D', '', t)) >= 10]
        if tels and not RE_PRECO.search(linha.replace(tels[0], '')):
            if 'whats' in sl or 'zap' in sl:
                ctt['whatsapp'] = ctt['whatsapp'] or tels[0].strip()
                if len(tels) > 1:
                    ctt['telefone'] = ctt['telefone'] or tels[1].strip()
            else:
                ctt['telefone'] = ctt['telefone'] or tels[0].strip()
                if len(tels) > 1:
                    ctt['whatsapp'] = ctt['whatsapp'] or tels[1].strip()
            achou_info = True
        me = RE_END.match(linha)
        if me or (sl.startswith('endereco') and ':' in linha):
            end = me.group(1) if me else linha.split(':', 1)[1]
            ctt['endereco'] = ctt['endereco'] or end.strip(); emp['endereco'] = emp['endereco'] or end.strip(); achou_info = True
        elif RE_CEP.search(linha) and not ctt['endereco']:
            ctt['endereco'] = linha; emp['endereco'] = linha; achou_info = True
        if achou_info:
            continue

        # ---- fundação
        ma = RE_ANO.search(linha)
        if ma and not emp['fundacao'] and not RE_PRECO.search(linha):
            emp['fundacao'] = ma.group(1)
            descricao_partes.append(linha); continue

        # ---- extras
        if re.search(r'taxa de entrega|entrega\s*[:\-]?\s*r\$|frete', sl):
            mp = RE_PRECO.search(linha)
            ext['taxa_entrega'] = para_numero(mp.group(1)) if mp else ('0' if 'gratis' in sl or 'gratuita' in sl else linha)
            continue
        if re.search(r'pedido m[ií]nimo', linha, re.I):
            mp = RE_PRECO.search(linha); ext['pedido_minimo'] = para_numero(mp.group(1)) if mp else linha; continue
        if re.search(r'pagamento|aceitamos|\bpix\b|cart[aã]o', linha, re.I) and not RE_PRECO.search(linha):
            ext['pagamento'] = re.sub(r'^.*?(?:pagamento|aceitamos)\s*[:\-]?\s*', '', linha, flags=re.I).strip() or linha; continue
        if re.search(r'tempo (?:de|m[eé]dio de) entrega|entregamos em|chega em', linha, re.I):
            ext['tempo_entrega'] = re.sub(r'^.*?(?:entrega|entregamos em|chega em)\s*[:\-]?\s*', '', linha, flags=re.I).strip(); continue

        # ---- horários
        if RE_DIA.search(linha) and RE_HORA.search(linha):
            hs = RE_HORA.findall(linha)
            fmt = lambda h: f"{int(h[0]):02d}:{h[1] or '00'}"
            dias = re.split(r'\s*[:\-–]\s*(?=\d)|\s+(?:das|de)\s+(?=\d)', linha, maxsplit=1)[0]
            out['horarios'].append({'dias': limpar_nome(re.sub(r'^(hor[aá]rios?|funcionamento)\s*[:\-]?\s*', '', dias, flags=re.I)),
                                    'abre': fmt(hs[0]), 'fecha': fmt(hs[1]) if len(hs) > 1 else '', 'texto': linha})
            continue
        if re.search(r'fechad[oa]|n[aã]o abrimos', sl) and RE_DIA.search(linha):
            out['horarios'].append({'dias': linha, 'abre': '', 'fecha': '', 'texto': linha}); continue

        # ---- cabeçalho de seção
        t = e_titulo(linha)
        if t:
            if any(sem_acento(t).startswith(s) for s in SECOES_INFO):
                secao_info = sem_acento(t); categoria = ''
            else:
                secao_info = None; categoria = t
                if t not in out['categorias']:
                    out['categorias'].append(t)
            ultimo = None
            continue

        # ---- produto com preço
        precos = RE_PRECO.findall(linha)
        if precos:
            tams = RE_TAM.findall(linha)
            corpo = re.sub(r'(?:\s*[/|;,]\s*)+$|\s*[-–—:]\s*$', '', RE_TAM.sub('', linha).strip()).strip() if len(tams) >= 2 else linha
            corpo = re.sub(r'(?:\s*[/|;]\s*)+$', '', corpo).strip()
            corpo = re.sub(r'\s*[-–—:]\s*$', '', corpo).strip()
            primeiro = RE_PRECO.search(corpo)
            nome_txt = corpo[:primeiro.start()] if primeiro else corpo
            nome_txt = re.sub(r'R\$\s*$', '', nome_txt)
            depois = corpo[primeiro.end():] if primeiro else ''
            desc = ''
            md = re.match(r'^(.*?)\s*[(\[](.+?)[)\]]\s*$', limpar_nome(nome_txt))
            nome = limpar_nome(nome_txt)
            if md:
                nome, desc = md.group(1).strip(), md.group(2).strip()
            elif re.search(r'\s[-–—:]\s', nome):
                partes = re.split(r'\s[-–—:]\s', nome, maxsplit=1)
                if len(partes[0]) >= 3:
                    nome, desc = partes[0].strip(), partes[1].strip()
            if len(depois.strip(' -–.')) > 3:
                desc = (desc + ' ' + depois.strip(' -–.:')).strip()
            if not nome or len(nome) < 2:
                if ultimo is not None and len(tams) >= 1:    # linha só de preços por tamanho, abaixo do nome
                    ultimo['tamanhos'] = [{'nome': a.upper() if len(a) <= 2 else a.capitalize(), 'preco': para_numero(b)} for a, b in tams]
                    ultimo['preco'] = ultimo['tamanhos'][0]['preco']
                    continue
                out['nao_entendido'].append(linha); continue
            nid += 1
            p = {'id': f'p{nid}', 'nome': nome, 'categoria': categoria or 'Geral', 'preco': para_numero(precos[0]), 'descricao': desc}
            if len(tams) >= 2:
                p['tamanhos'] = [{'nome': a.upper() if len(a) <= 2 else a.capitalize(), 'preco': para_numero(b)} for a, b in tams]
                p['preco'] = p['tamanhos'][0]['preco']
            out['produtos'].append(p)
            if p['categoria'] not in out['categorias']:
                out['categorias'].append(p['categoria'])
            ultimo = p
            continue

        # ---- linha sem preço: nome do produto em cima e preço na próxima? descrição do anterior? texto da empresa?
        prox = next((linhas[j].strip() for j in range(i + 1, min(i + 3, len(linhas))) if linhas[j].strip()), '')
        if categoria and prox and RE_TAM.search(prox) and not RE_PRECO.search(linha) and len(linha) < 60:
            nid += 1
            p = {'id': f'p{nid}', 'nome': limpar_nome(linha), 'categoria': categoria, 'preco': None, 'descricao': ''}
            out['produtos'].append(p); ultimo = p; continue
        if ultimo is not None and categoria and len(linha) < 200:
            ultimo['descricao'] = (ultimo['descricao'] + ' ' + linha).strip(); continue
        if not emp['nome'] and i < 4 and len(linha) < 70:
            emp['nome'] = limpar_nome(linha); continue
        if secao_info or not categoria:
            descricao_partes.append(linha); continue
        out['nao_entendido'].append(linha)

    emp['descricao'] = ' '.join(descricao_partes)[:1200]
    if not emp['endereco']:
        emp['endereco'] = ctt['endereco']
    m = re.search(r'[-–,]\s*([A-ZÀ-Ú][\wÀ-ú ]+?)\s*[/-]\s*([A-Z]{2})\b', ctt['endereco'] or '')
    if m and not emp['cidade']:
        emp['cidade'] = f'{m.group(1).strip()}/{m.group(2)}'
    if not ext['pagamento']:
        ext['pagamento'] = ''
    return out


if __name__ == '__main__':
    import json, sys
    print(json.dumps(analisar(open(sys.argv[1], encoding='utf-8').read()), ensure_ascii=False, indent=2))
