# -*- coding: utf-8 -*-
"""CRIA CHAT · grafo de aprendizado (Claude, 02/12/2026).

Cada conversa (do simulador, do site, do WhatsApp, do Instagram ou do Windows) vira nós e ligações:
  termo  --fala_por-->   intenção (fala)      = jeitos de falar das pessoas
  frase  --quis_dizer--> intenção             = frase inteira ensinada ou que funcionou
  produto --junto_com--> produto              = o que se pede junto
  cliente_final --gosta--> produto            = gosto de quem conversa (quando dá para identificar)
  intenção --levou_a-->  resultado            = o que funcionou (pedido fechado, agendado, protocolo, contato)
  frase  --nao_entendida--> resultado:nao_entendeu = o que o bot ainda não sabe
Há um grafo por chat (guardado no próprio chat) e um geral (entre chats) em dados/grafo_geral.json.
Infraestrutura escrita pelo Claude; o aprendizado é dos dados das conversas, não de modelo externo.
"""
import re
import unicodedata
from collections import Counter

PARADAS = set(('a o as os de da do das dos e em no na nos nas um uma uns umas para pra pro por com sem que qual quais quero queria gostaria '
               'me eu voce vc tem ai la isso esse essa este esta ola oi bom boa dia tarde noite favor pode poderia mais ta sim nao ok').split())


def norm(s):
    s = ''.join(c for c in unicodedata.normalize('NFD', str(s or '')) if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9#:@ ]+', ' ', s)).strip()


def termos(s):
    return [w for w in norm(s).split() if len(w) > 2 and w not in PARADAS and not w.startswith('#')]


def vazio():
    return {'nos': {}, 'arestas': {}, 'conversas': 0, 'resultados': {}}


def _no(g, id, tipo, rotulo, peso=1):
    n = g['nos'].setdefault(id, {'tipo': tipo, 'rotulo': rotulo, 'peso': 0})
    n['peso'] += peso


def _ar(g, de, para, rel, peso=1):
    k = f'{de}|{rel}|{para}'
    a = g['arestas'].setdefault(k, {'de': de, 'para': para, 'rel': rel, 'peso': 0})
    a['peso'] += peso


def registrar(g, log, chat=None, cliente_final=None, geral=False):
    """Soma uma conversa (lista de turnos {de, texto, fala, acao, resultado}) no grafo g."""
    g.setdefault('nos', {}); g.setdefault('arestas', {}); g.setdefault('resultados', {})
    g['conversas'] = g.get('conversas', 0) + 1
    prods_conv = []
    falas_conv = []
    nomes = {p['id']: p['nome'] for p in ((chat or {}).get('dados') or {}).get('produtos') or []}
    cats = {p['nome']: p.get('categoria') for p in ((chat or {}).get('dados') or {}).get('produtos') or []}
    resultado = None
    for i, t in enumerate(log or []):
        if t.get('de') != 'cliente':
            continue
        texto = t.get('texto') or ''
        resp = next((x for x in log[i + 1:] if x.get('de') == 'bot'), None)
        if texto.startswith('#add:'):
            pid = texto[5:]
            if pid in nomes:
                prods_conv.append(nomes[pid])
            continue
        if texto.startswith('#'):
            continue
        if not resp:
            continue
        fala = resp.get('fala') or resp.get('acao') or '?'
        if resp.get('acao') == 'mostrar_menu' and fala == 'nao_entendi':
            _no(g, 'frase:' + norm(texto), 'frase', texto)
            _no(g, 'resultado:nao_entendeu', 'resultado', 'não entendeu')
            _ar(g, 'frase:' + norm(texto), 'resultado:nao_entendeu', 'nao_entendida')
            continue
        _no(g, 'intencao:' + fala, 'intencao', fala)
        falas_conv.append(fala)
        for w in termos(texto):
            _no(g, 'termo:' + w, 'termo', w)
            _ar(g, 'termo:' + w, 'intencao:' + fala, 'fala_por')
        if len(texto) < 80:
            _no(g, 'frase:' + norm(texto), 'frase', texto)
            _ar(g, 'frase:' + norm(texto), 'intencao:' + fala, 'quis_dizer')
        if resp.get('acao') == 'adicionar_item':
            m = re.search(r'\d+x (.+?)(?: \(|\. |$)', resp.get('texto') or '')
            if m:
                prods_conv.append(m.group(1).strip())
    for t in log or []:
        if t.get('de') == 'bot' and t.get('resultado'):
            resultado = t['resultado']
    prods = sorted(set(prods_conv))
    for p in prods:
        pid = 'produto:' + norm(p)
        _no(g, pid, 'produto', p)
        if geral and cats.get(p):
            _no(g, 'categoria:' + norm(cats[p]), 'categoria', cats[p])
            _ar(g, pid, 'categoria:' + norm(cats[p]), 'e_de')
        if cliente_final:
            _no(g, 'cliente:' + cliente_final, 'cliente_final', cliente_final)
            _ar(g, 'cliente:' + cliente_final, pid, 'gosta')
    for a in range(len(prods)):
        for b in range(a + 1, len(prods)):
            _ar(g, 'produto:' + norm(prods[a]), 'produto:' + norm(prods[b]), 'junto_com')
    if resultado:
        g['resultados'][resultado] = g['resultados'].get(resultado, 0) + 1
        _no(g, 'resultado:' + resultado, 'resultado', resultado.replace('_', ' '))
        for f in set(falas_conv):
            _ar(g, 'intencao:' + f, 'resultado:' + resultado, 'levou_a')
    if geral and chat:
        cid = 'chat:' + chat.get('id', '?')
        _no(g, cid, 'chat', f"{chat.get('id')} · {chat.get('nome', '')}", 0)
        _no(g, 'tipo:' + chat.get('tipo', ''), 'tipo', chat.get('tipo', ''), 0)
        _ar(g, cid, 'tipo:' + chat.get('tipo', ''), 'e_do_tipo', 0)
        if resultado:
            _ar(g, cid, 'resultado:' + resultado, 'levou_a')
    return g


def ensinar(g, frase, fala_id):
    """O doug corrigiu: esta frase quer dizer esta fala. Peso alto (vale como 3 conversas)."""
    _no(g, 'frase:' + norm(frase), 'frase', frase)
    _no(g, 'intencao:' + fala_id, 'intencao', fala_id)
    _ar(g, 'frase:' + norm(frase), 'intencao:' + fala_id, 'quis_dizer', 3)
    for w in termos(frase):
        _no(g, 'termo:' + w, 'termo', w)
        _ar(g, 'termo:' + w, 'intencao:' + fala_id, 'fala_por', 2)
    k = f"frase:{norm(frase)}|nao_entendida|resultado:nao_entendeu"
    g['arestas'].pop(k, None)
    return g


def resumo(g, limite=8):
    nos, ar = g.get('nos', {}), g.get('arestas', {}).values()
    rot = lambda i: nos.get(i, {}).get('rotulo', i.split(':', 1)[-1])
    pedidos = Counter({rot(k): v['peso'] for k, v in nos.items() if v['tipo'] == 'produto'})
    juntos = sorted((a for a in ar if a['rel'] == 'junto_com'), key=lambda a: -a['peso'])[:limite]
    jeitos = {}
    for a in ar:
        if a['rel'] == 'quis_dizer':
            jeitos.setdefault(rot(a['para']), []).append((rot(a['de']), a['peso']))
    for k in jeitos:
        jeitos[k] = [f for f, _ in sorted(jeitos[k], key=lambda x: -x[1])[:5]]
    funcionou = Counter()
    for a in ar:
        if a['rel'] == 'levou_a' and a['de'].startswith('intencao:'):
            funcionou[rot(a['de'])] += a['peso']
    nao = [rot(a['de']) for a in ar if a['rel'] == 'nao_entendida']
    gostos = {}
    for a in ar:
        if a['rel'] == 'gosta':
            gostos.setdefault(rot(a['de']), []).append(rot(a['para']))
    return {
        'conversas': g.get('conversas', 0), 'resultados': g.get('resultados', {}),
        'mais_pedidos': pedidos.most_common(limite),
        'pedidos_juntos': [(rot(a['de']), rot(a['para']), a['peso']) for a in juntos],
        'jeitos_de_falar': jeitos, 'o_que_funcionou': funcionou.most_common(limite),
        'nao_entendidas': nao[-limite * 2:], 'gostos': gostos,
        'total_nos': len(nos), 'total_ligacoes': len(g.get('arestas', {})),
    }


def frases_aprendidas(g, minimo=2):
    """frase normalizada -> fala, só as que têm peso suficiente (ensinadas ou repetidas)."""
    out = {}
    melhor = {}
    for a in g.get('arestas', {}).values():
        if a['rel'] == 'quis_dizer' and a['peso'] >= minimo:
            f = a['de'].split(':', 1)[1]
            if a['peso'] > melhor.get(f, 0):
                melhor[f] = a['peso']; out[f] = a['para'].split(':', 1)[1]
    return out


def para_desenho(g, limite=40):
    """Nós e ligações mais fortes, para a tela desenhar."""
    nos = sorted(g.get('nos', {}).items(), key=lambda kv: -kv[1]['peso'])
    escolhidos = {k for k, v in nos if v['tipo'] in ('intencao', 'produto', 'resultado', 'chat', 'tipo', 'categoria')}
    escolhidos |= {k for k, v in nos[:limite] if v['tipo'] == 'termo'}
    escolhidos = set(list(escolhidos)[:limite + 30])
    ars = [a for a in g.get('arestas', {}).values() if a['de'] in escolhidos and a['para'] in escolhidos]
    ars.sort(key=lambda a: -a['peso'])
    return {'nos': [dict(v, id=k) for k, v in g.get('nos', {}).items() if k in escolhidos], 'arestas': ars[:160]}
