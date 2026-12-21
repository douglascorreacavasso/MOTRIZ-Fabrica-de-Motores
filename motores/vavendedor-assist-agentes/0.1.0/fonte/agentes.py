# -*- coding: utf-8 -*-
"""Os agentes do VA: cada um é uma função que lê o banco e devolve um resultado de verdade (nada de exemplo fixo).
Escrito pelo Claude em 02/12/2026 a pedido do doug (feedback de 02/12).

Gerente · Atendente · Clientes e brindes · Sentinela de golpe · Guardião do estoque · Reposição · Precificador ·
Pesquisa de mercado · Vigia de promoções · Fiscal Anatel · Sentinela de banimento · Financeiro · Marketing · Calendário.
"""
import datetime as dt
import math
import os
import re
import time

from . import anatel as AN
from .banco import agora, hoje
from .catalogo import SITES, lucro, norm, preco_para_margem


def _d(s):
    try:
        return dt.datetime.strptime(str(s)[:16], '%Y-%m-%d %H:%M')
    except ValueError:
        try:
            return dt.datetime.strptime(str(s)[:10], '%Y-%m-%d')
        except ValueError:
            return None


def sites_cfg(banco):
    s = {k: dict(v) for k, v in SITES.items()}
    for k, v in (banco.cfg('sites', {}) or {}).items():
        if k in s and isinstance(v, dict):
            s[k].update(v)
    return s


# ====================================================================== clientes e brindes
def ficha_cliente(banco, c, pedidos=None, brindes=None):
    pedidos = pedidos if pedidos is not None else banco.q('SELECT * FROM pedidos WHERE cliente_id=? ORDER BY data', (c['id'],))
    pedidos = [p for p in pedidos if 'cancel' not in norm(p.get('status', ''))]
    brindes = brindes if brindes is not None else banco.q('SELECT * FROM brindes WHERE cliente_id=? ORDER BY data', (c['id'],))
    datas = [d for d in (_d(p['data']) for p in pedidos) if d]
    datas.sort()
    n = len(pedidos)
    intervalo = None
    if len(datas) >= 2:
        intervalo = round(sum((datas[i + 1] - datas[i]).days for i in range(len(datas) - 1)) / (len(datas) - 1), 1)
    ultima = pedidos[-1] if pedidos else None
    proxima = (datas[-1] + dt.timedelta(days=intervalo)).strftime('%Y-%m-%d') if intervalo else None
    gasto = round(sum(float(p['total'] or 0) for p in pedidos), 2)
    if n >= 4:
        nivel, sug = 3, 'Cliente fiel: brinde especial (algo de valor percebido alto + bilhete escrito à mão).'
    elif n >= 2:
        nivel, sug = 2, 'Comprou de novo: brinde melhor que o da primeira compra.'
    else:
        nivel, sug = 1, 'Primeira compra: brinde simples (adesivo, chaveiro, bala) e bilhete de agradecimento.'
    ult_brinde = brindes[-1] if brindes else None
    pend_brinde = bool(ultima and n >= 2 and not any(b.get('pedido_id') == ultima['id'] for b in brindes))
    ocorr = banco.q('SELECT COUNT(*) n FROM ocorrencias WHERE cliente_id=?', (c['id'],))[0]['n']
    return {**c, 'pedidos_n': n, 'primeira': str(datas[0])[:10] if datas else None, 'ultima': ultima['data'][:10] if ultima else None,
            'ultimo_pedido': (', '.join(f"{i.get('qtd', 1)}× {i.get('titulo', '')}" for i in (ultima.get('itens') or []))[:200]) if ultima else '',
            'intervalo_dias': intervalo, 'proxima_prevista': proxima, 'gasto_total': gasto, 'recompra': n >= 2,
            'brindes_n': len(brindes), 'ultimo_brinde': (ult_brinde or {}).get('descricao', ''), 'nivel_brinde': nivel,
            'sugestao_brinde': sug, 'brinde_pendente': pend_brinde, 'ocorrencias_n': ocorr}


def lista_clientes(banco, busca='', filtro=''):
    cs = banco.q('SELECT * FROM clientes ORDER BY atualizado DESC LIMIT 2000')
    peds, brs = {}, {}
    for p in banco.q('SELECT * FROM pedidos ORDER BY data'):
        peds.setdefault(p['cliente_id'], []).append(p)
    for b in banco.q('SELECT * FROM brindes ORDER BY data'):
        brs.setdefault(b['cliente_id'], []).append(b)
    out = []
    b = norm(busca)
    for c in cs:
        pedidos_cliente = peds.get(c['id'], [])
        partes_pedidos = []
        for p in pedidos_cliente:
            partes_pedidos.append(str(p.get('numero') or ''))
            partes_pedidos.extend(str(i.get('titulo') or '') for i in (p.get('itens') or []))
        texto_pedidos = ' '.join(partes_pedidos)
        campos_cliente = ' '.join(str(c.get(k) or '') for k in
                                  ('nome', 'usuario', 'telefone', 'cpf', 'cidade', 'email', 'observacoes', 'anotacoes_internas'))
        if b and b not in norm(campos_cliente + ' ' + texto_pedidos):
            continue
        f = ficha_cliente(banco, c, pedidos_cliente, brs.get(c['id'], []))
        if filtro == 'recompra' and not f['recompra']:
            continue
        if filtro == 'problema' and not (c['problema'] or f['ocorrencias_n']):
            continue
        if filtro == 'brinde' and not f['brinde_pendente']:
            continue
        out.append(f)
    out.sort(key=lambda f: f['ultima'] or '', reverse=True)
    return out


def _so_digitos(s):
    return re.sub(r'\D', '', str(s or ''))


def sentinela_golpe(banco, cliente_id=None, dados=None):
    """cruza um cliente (ou dados de um pedido novo) com as fichas de clientes problemáticos."""
    alvo = dados or banco.pegar('clientes', cliente_id) or {}
    suspeitos = banco.q('SELECT * FROM clientes WHERE (problema=1 OR id IN (SELECT cliente_id FROM ocorrencias)) AND id<>?',
                        (cliente_id or -1,))
    batidas = []
    for s in suspeitos:
        motivos = []
        if _so_digitos(alvo.get('cpf')) and _so_digitos(alvo.get('cpf')) == _so_digitos(s.get('cpf')):
            motivos.append('mesmo CPF')
        t1, t2 = _so_digitos(alvo.get('telefone'))[-8:], _so_digitos(s.get('telefone'))[-8:]
        if len(t1) == 8 and t1 == t2:
            motivos.append('mesmo telefone')
        if _so_digitos(alvo.get('cep')) and _so_digitos(alvo.get('cep')) == _so_digitos(s.get('cep')):
            e1 = re.findall(r'\d+', norm(alvo.get('endereco')))
            e2 = re.findall(r'\d+', norm(s.get('endereco')))
            motivos.append('mesmo CEP e número' if e1 and e2 and e1[0] == e2[0] else 'mesmo CEP')
        if alvo.get('usuario') and norm(alvo.get('usuario')) == norm(s.get('usuario')):
            motivos.append('mesmo usuário')
        if alvo.get('nome') and len(norm(alvo['nome'])) > 6 and norm(alvo['nome']) == norm(s.get('nome')):
            motivos.append('mesmo nome')
        if motivos:
            batidas.append({'cliente_id': s['id'], 'nome': s['nome'], 'motivos': motivos,
                            'forte': any(m in motivos for m in ('mesmo CPF', 'mesmo telefone', 'mesmo CEP e número'))})
    return batidas


def dossie(banco, cliente_id, pasta_saida):
    c = banco.pegar('clientes', cliente_id)
    if not c:
        raise ValueError('cliente não existe')
    oc = banco.q('SELECT * FROM ocorrencias WHERE cliente_id=? ORDER BY data', (cliente_id,))
    pe = banco.q('SELECT * FROM pedidos WHERE cliente_id=? ORDER BY data', (cliente_id,))
    L = [f'# Ficha do cliente — {c["nome"] or c["usuario"]}', '', f'Gerada pelo VA em {agora()} para registro e possível denúncia.', '',
         '## Dados pessoais', '']
    for k, r in (('nome', 'Nome'), ('usuario', 'Usuário no site'), ('site', 'Site'), ('cpf', 'CPF'), ('telefone', 'Telefone'),
                 ('email', 'E-mail'), ('endereco', 'Endereço'), ('cidade', 'Cidade'), ('uf', 'UF'), ('cep', 'CEP'), ('observacoes', 'Observações')):
        L.append(f'- **{r}:** {c.get(k) or "—"}')
    L += ['', '## Ocorrências', '']
    for o in oc:
        L += [f'### {o["data"] or ""} · {o["tipo"]} · situação: {o["status"]}', '', o['descricao'] or '', '',
              f'- Pedido ligado: {o["pedido_id"] or "—"}', f'- Prejuízo: R$ {o["prejuizo"] or 0:.2f}',
              f'- Boletim de ocorrência: {o["boletim"] or "—"}', f'- Provas (prints, links, conversas): {o["provas"] or "—"}', '']
    L += ['## Pedidos', '']
    for p in pe:
        itens = ', '.join(f"{i.get('qtd', 1)}× {i.get('titulo', '')}" for i in (p.get('itens') or []))
        L.append(f'- {p["data"]} · nº {p["numero"]} · {p["site"]} · R$ {p["total"] or 0:.2f} · {p["status"]} · {itens} · rastreio {p["rastreio"] or "—"}')
    os.makedirs(os.path.join(pasta_saida, 'fichas_de_clientes'), exist_ok=True)
    nome = re.sub(r'[^A-Za-z0-9_\-]+', '_', norm(c['nome'] or c['usuario'] or 'cliente'))[:40]
    arq = os.path.join(pasta_saida, 'fichas_de_clientes', f'ficha_{cliente_id}_{nome}_{hoje()}.md')
    with open(arq, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    return {'arquivo': arq, 'texto': '\n'.join(L)}


# ====================================================================== estoque, reposição e preço
def vendas_por_produto(banco, dias=30):
    desde = (dt.datetime.now() - dt.timedelta(days=dias)).strftime('%Y-%m-%d')
    cont = {}
    for p in banco.q('SELECT itens,status FROM pedidos WHERE data>=?', (desde,)):
        if 'cancel' in norm(p['status']):
            continue
        for i in p.get('itens') or []:
            chave = i.get('produto_id') or ('sku:' + str(i.get('sku') or i.get('titulo')))
            cont[chave] = cont.get(chave, 0) + int(i.get('qtd') or 1)
    return cont


def estoque_resumo(banco):
    s = sites_cfg(banco)
    prods = banco.q("SELECT * FROM produtos WHERE status<>'apagado'")
    v30 = vendas_por_produto(banco, 30)
    valor_venda = valor_custo = lucro_pot = 0.0
    out = []
    for p in prods:
        l = lucro(p['preco'], p['custo'], 'shopee', s)
        e = max(0, int(p['estoque'] or 0))
        vend = v30.get(p['id'], 0)
        ritmo = vend / 30
        dias = round(e / ritmo, 1) if ritmo > 0 else None
        if p['status'] == 'ativo':
            valor_venda += e * (p['preco'] or 0)
            valor_custo += e * (p['custo'] or 0)
            lucro_pot += e * l['lucro']
        out.append({**p, 'calc': l, 'vendidos_30d': vend, 'dias_para_acabar': dias, 'lucro_todo_estoque': round(e * l['lucro'], 2)})
    return {'produtos': out, 'totais': {'valor_venda': round(valor_venda, 2), 'valor_custo': round(valor_custo, 2),
                                        'lucro_potencial': round(lucro_pot, 2),
                                        'ativos': sum(1 for p in prods if p['status'] == 'ativo'),
                                        'pausados': sum(1 for p in prods if p['status'] == 'pausado'),
                                        'sem_estoque': sum(1 for p in prods if p['status'] == 'ativo' and int(p['estoque'] or 0) <= 0)}}


def reposicao(banco):
    prazo = {'paraguai': float(banco.cfg('prazo_paraguai', 10)), 'aliexpress': float(banco.cfg('prazo_aliexpress', 30))}
    r = []
    for p in estoque_resumo(banco)['produtos']:
        if p['status'] != 'ativo':
            continue
        pz = prazo.get(p['origem'], 15.0)
        if p['dias_para_acabar'] is not None and p['dias_para_acabar'] <= pz + 3:
            r.append({'id': p['id'], 'titulo': p['titulo'], 'estoque': p['estoque'], 'vendidos_30d': p['vendidos_30d'],
                      'dias_para_acabar': p['dias_para_acabar'], 'origem': p['origem'], 'prazo_compra': pz,
                      'comprar': max(1, math.ceil(p['vendidos_30d'] / 30 * (pz + 30)) - int(p['estoque'] or 0)),
                      'texto': f"Acaba em ~{p['dias_para_acabar']:g} dias e a compra no {p['origem']} leva ~{pz:g}: hora de repor."})
        elif int(p['estoque'] or 0) <= int(p['estoque_min'] or 0):
            r.append({'id': p['id'], 'titulo': p['titulo'], 'estoque': p['estoque'], 'vendidos_30d': p['vendidos_30d'],
                      'dias_para_acabar': p['dias_para_acabar'], 'origem': p['origem'], 'prazo_compra': pz, 'comprar': None,
                      'texto': 'Estoque no mínimo ou zerado.'})
    return r


def precificador(banco, produto_id=None, margem=None):
    s = sites_cfg(banco)
    margem = float(margem if margem is not None else banco.cfg('margem_alvo', 30))
    prods = [banco.pegar('produtos', produto_id)] if produto_id else banco.q("SELECT * FROM produtos WHERE status='ativo'")
    out = []
    for p in prods:
        if not p:
            continue
        atual = lucro(p['preco'], p['custo'], 'shopee', s)
        sug = {k: preco_para_margem(p['custo'], margem, k, s) for k in p.get('sites') or ['shopee'] if k in s}
        out.append({'id': p['id'], 'titulo': p['titulo'], 'atual': atual, 'margem_alvo': margem, 'sugerido': sug,
                    'abaixo': atual['margem_pct'] < margem})
    return out


# ====================================================================== mercado
def mercado(banco):
    s = sites_cfg(banco)
    cot = float(banco.cfg('cotacao_dolar', 5.4))
    itens = banco.q("SELECT * FROM mercado WHERE status<>'descartado' ORDER BY id DESC")
    for m in itens:
        l = lucro(m['preco_shopee'], m['custo'], 'shopee', s)
        risco = {'sem_registro': 0.25, 'parecidos': 0.7, 'sem_base': 0.8, 'nao_conferido': 0.8}.get(m['anatel'], 1.0)
        m['calc'] = l
        m['nota'] = round(max(0, l['margem_pct']) * math.log(2 + (m['vendas_vistas'] or 0)) * risco, 1)
        m['custo_usd'] = round((m['custo'] or 0) / cot, 2) if cot else None
    itens.sort(key=lambda m: -m['nota'])
    # o que mais vende na loja, por origem (Paraguai x AliExpress)
    v90 = vendas_por_produto(banco, 90)
    por_origem = {}
    top = []
    for p in banco.q("SELECT id,titulo,origem,preco,custo FROM produtos WHERE status<>'apagado'"):
        q = v90.get(p['id'], 0)
        por_origem[p['origem'] or 'outro'] = por_origem.get(p['origem'] or 'outro', 0) + q
        if q:
            top.append({'id': p['id'], 'titulo': p['titulo'], 'origem': p['origem'], 'vendidos_90d': q,
                        'lucro_un': lucro(p['preco'], p['custo'], 'shopee', s)['lucro']})
    top.sort(key=lambda t: -t['vendidos_90d'])
    return {'ideias': itens, 'por_origem': por_origem, 'mais_vendidos': top[:15], 'cotacao_dolar': cot}


# ====================================================================== vigia de promoções
def rodar_vigia(banco, vid):
    from . import rede
    v = banco.pegar('vigias', vid)
    if not v:
        raise ValueError('vigia não existe')
    try:
        pag = rede.ler_produto(v['url'])
        pr = pag['preco']
    except Exception as e:
        banco.x('INSERT INTO vigia_leituras(vigia_id,data,preco,ok,nota) VALUES(?,?,?,?,?)', (vid, agora(), None, 0, f'{type(e).__name__}: {e}'[:300]))
        banco.x('UPDATE vigias SET ultima_leitura=?, status=? WHERE id=?', (agora(), 'erro', vid))
        return {'ok': False, 'erro': f'{type(e).__name__}: {e}'}
    if not pr:
        banco.x('INSERT INTO vigia_leituras(vigia_id,data,preco,ok,nota) VALUES(?,?,?,?,?)',
                (vid, agora(), None, 0, 'a página abriu mas não mostrou o preço (site monta o preço por programa)'))
        banco.x('UPDATE vigias SET ultima_leitura=?, status=?, nome=COALESCE(NULLIF(nome,""),?) WHERE id=?',
                (agora(), 'sem_preco', pag['titulo'][:120], vid))
        return {'ok': False, 'erro': 'não consegui ler o preço nesta página', 'titulo': pag['titulo']}
    preco = pr['preco']
    menor = min(x for x in (preco, v['menor_preco']) if x is not None)
    status = 'promocao' if (v['preco_alvo'] and preco <= v['preco_alvo']) or (v['ultimo_preco'] and preco < v['ultimo_preco'] * 0.93) else 'vigiando'
    banco.x('INSERT INTO vigia_leituras(vigia_id,data,preco,ok,nota) VALUES(?,?,?,?,?)', (vid, agora(), preco, 1, pr['fonte']))
    banco.x('UPDATE vigias SET ultimo_preco=?, menor_preco=?, moeda=?, ultima_leitura=?, status=?, nome=COALESCE(NULLIF(nome,""),?) WHERE id=?',
            (preco, menor, pr['moeda'], agora(), status, pag['titulo'][:120], vid))
    if status == 'promocao':
        banco.evento('promocao', f"{v['nome'] or pag['titulo']}: {preco:.2f} (alvo {v['preco_alvo'] or '—'})")
    return {'ok': True, 'preco': preco, 'status': status, 'fonte': pr['fonte'], 'titulo': pag['titulo']}


def vigias_vencidos(banco):
    out = []
    for v in banco.q('SELECT * FROM vigias WHERE ativo=1'):
        ul = _d(v['ultima_leitura']) if v['ultima_leitura'] else None
        if not ul or (dt.datetime.now() - ul).total_seconds() >= float(v['intervalo_h'] or 6) * 3600:
            out.append(v['id'])
    return out


# ====================================================================== banimento
MOTIVOS_BAN = [
    ('homologacao', ['anatel', 'homolog', 'certifica', 'telecomunica']),
    ('marca', ['marca', 'falsific', 'replica', 'réplica', 'propriedade intelectual', 'contrafa']),
    ('proibido', ['proibido', 'restrito', 'nao permitido', 'não permitido']),
    ('enganoso', ['engan', 'informac', 'descricao', 'categoria errada', 'imagem']),
    ('preco', ['preco', 'preço', 'abusivo']),
]


def ler_aviso_ban(banco, texto, produto_id=None, site='shopee'):
    t = norm(texto)
    motivo = next((m for m, ch in MOTIVOS_BAN if any(norm(c) in t for c in ch)), 'outro')
    if not produto_id:
        melhor, pts = None, 0
        ws = set(re.findall(r'[a-z0-9]{4,}', t))
        for p in banco.q("SELECT id,titulo FROM produtos WHERE status<>'apagado'"):
            n = len(ws & set(re.findall(r'[a-z0-9]{4,}', norm(p['titulo']))))
            if n > pts:
                melhor, pts = p['id'], n
        produto_id = melhor if pts >= 2 else None
    prod = banco.pegar('produtos', produto_id) if produto_id else None
    engano, porque = 0, []
    if prod and motivo == 'homologacao':
        if prod.get('homologacao'):
            engano, porque = 1, [f"o produto tem homologação {prod['homologacao']} cadastrada"]
        else:
            cz = AN.cruzar(banco, prod['titulo'], prod.get('modelo', ''), '', prod.get('tipo', ''))
            if cz['veredito'] == 'nao_precisa':
                engano, porque = 1, ['pelo tipo do produto ele não deveria precisar de homologação']
            elif cz['veredito'] == 'homologado':
                engano, porque = 1, ['achei o modelo na base da Anatel']
    if prod and motivo == 'marca' and prod.get('sem_marca'):
        porque.append('anunciado como sem marca: confira se título/fotos citam marca')
    cont = contestacao(prod, motivo, porque)
    aid = banco.inserir('avisos', {'data': agora(), 'tipo': 'banido', 'produto_id': produto_id, 'site': site, 'texto': texto[:4000],
                                   'motivo': motivo, 'pode_ser_engano': engano, 'status': 'aberto', 'contestacao': cont})
    if prod:
        banco.atualizar('produtos', prod['id'], {'status': 'banido'})
    return {'id': aid, 'motivo': motivo, 'produto_id': produto_id, 'pode_ser_engano': bool(engano), 'porque': porque, 'contestacao': cont}


def contestacao(prod, motivo, porque):
    nome = prod['titulo'] if prod else '[produto]'
    if motivo == 'homologacao':
        num = (prod or {}).get('homologacao') or '[número de homologação]'
        return (f'Olá, equipe Shopee. O anúncio "{nome}" foi bloqueado por falta de homologação Anatel. '
                f'O produto possui homologação nº {num}, que pode ser conferida na consulta pública da Anatel '
                f'({AN.CONSULTA}). Envio em anexo o print da consulta. Peço a revisão e a reativação do anúncio. Obrigado.')
    if motivo == 'marca':
        return (f'Olá, equipe Shopee. O anúncio "{nome}" é de um produto sem marca registrada, sem uso de logotipo ou nome de terceiros. '
                'Revisei título, descrição e fotos. Peço a revisão do bloqueio. Obrigado.')
    return (f'Olá, equipe Shopee. Recebi o aviso sobre o anúncio "{nome}". Revisei as informações'
            + (' (' + '; '.join(porque) + ')' if porque else '') + ' e peço a revisão do bloqueio. Obrigado.')


# ====================================================================== financeiro
def sincronizar_financeiro(banco):
    """cada pedido vira uma entrada (a liberar até concluir). Não duplica: usa o pedido_id."""
    feitos = 0
    for p in banco.q('SELECT * FROM pedidos'):
        st = norm(p['status'])
        ja = banco.um("SELECT * FROM financeiro WHERE pedido_id=? AND categoria='venda'", (p['id'],))
        if 'cancel' in st or 'devolv' in st:
            if ja:
                banco.apagar('financeiro', ja['id'])
            continue
        valor = round(float(p['total'] or 0) - float(p['taxa'] or 0), 2)
        lib = 1 if any(x in st for x in ('conclu', 'entregue', 'finaliz', 'liberad')) else 0
        if ja:
            if ja['valor'] != valor or ja['liberado'] != lib:
                banco.atualizar('financeiro', ja['id'], {'valor': valor, 'liberado': lib})
        else:
            banco.inserir('financeiro', {'data': p['data'], 'tipo': 'entrada', 'categoria': 'venda', 'valor': valor,
                                         'descricao': f"Pedido {p['numero']}", 'site': p['site'], 'pedido_id': p['id'], 'liberado': lib})
            feitos += 1
    return feitos


def financeiro(banco, mes=None):
    mes = mes or time.strftime('%Y-%m')
    t = banco.q('SELECT * FROM financeiro ORDER BY data DESC, id DESC LIMIT 400')
    ent_lib = sum(x['valor'] for x in banco.q("SELECT valor FROM financeiro WHERE tipo='entrada' AND liberado=1"))
    ent_pend = sum(x['valor'] for x in banco.q("SELECT valor FROM financeiro WHERE tipo='entrada' AND liberado=0"))
    saidas = sum(x['valor'] for x in banco.q("SELECT valor FROM financeiro WHERE tipo='saida'"))
    saldo_ini = float(banco.cfg('saldo_inicial', 0) or 0)
    vendas_mes = banco.q('SELECT * FROM pedidos WHERE substr(data,1,7)=?', (mes,))
    receita = custo = taxas = 0.0
    for p in vendas_mes:
        if 'cancel' in norm(p['status']):
            continue
        receita += float(p['total'] or 0)
        taxas += float(p['taxa'] or 0)
        for i in p.get('itens') or []:
            pr = banco.pegar('produtos', i['produto_id']) if i.get('produto_id') else None
            custo += float(pr['custo'] if pr else 0) * int(i.get('qtd') or 1)
    gastos_mes = sum(x['valor'] for x in banco.q("SELECT valor FROM financeiro WHERE tipo='saida' AND substr(data,1,7)=?", (mes,)))
    return {'saldo_liquido': round(saldo_ini + ent_lib - saidas, 2), 'a_liberar': round(ent_pend, 2), 'saidas_total': round(saidas, 2),
            'saldo_inicial': saldo_ini, 'mes': mes, 'receita_mes': round(receita, 2), 'custo_mes': round(custo, 2),
            'taxas_mes': round(taxas, 2), 'gastos_mes': round(gastos_mes, 2),
            'lucro_mes': round(receita - custo - taxas - gastos_mes, 2), 'pedidos_mes': len(vendas_mes), 'lancamentos': t}


# ====================================================================== calendário comercial
def calendario(dias=60):
    hoje_d = dt.date.today()
    anos = [hoje_d.year, hoje_d.year + 1]
    datas = []
    for a in anos:
        for m in range(1, 13):
            if m >= 3:
                datas.append((dt.date(a, m, m), f'{m}.{m} (campanha de data dupla da Shopee)'))
        def domingo(n, mes):
            d = dt.date(a, mes, 1)
            d += dt.timedelta(days=(6 - d.weekday()) % 7)
            return d + dt.timedelta(days=7 * (n - 1))
        quinta = dt.date(a, 11, 1) + dt.timedelta(days=(3 - dt.date(a, 11, 1).weekday()) % 7) + dt.timedelta(days=21)
        datas += [(domingo(2, 5), 'Dia das Mães'), (dt.date(a, 6, 12), 'Dia dos Namorados'), (domingo(2, 8), 'Dia dos Pais'),
                  (dt.date(a, 10, 12), 'Dia das Crianças'), (quinta + dt.timedelta(days=1), 'Black Friday'),
                  (dt.date(a, 12, 25), 'Natal'), (dt.date(a, 3, 15), 'Dia do Consumidor')]
    fut = sorted((d, n) for d, n in datas if 0 <= (d - hoje_d).days <= dias)
    return [{'data': d.isoformat(), 'nome': n, 'faltam': (d - hoje_d).days,
             'dica': 'prepare anúncios e estoque com 2 semanas de antecedência' if (d - hoje_d).days > 14 else 'ative cupom/desconto e poste vídeo curto'}
            for d, n in fut]


# ====================================================================== gerente
def decisoes(banco):
    d = []
    esp = banco.q("SELECT id,texto FROM perguntas WHERE status IN ('esperando','precisa_voce','rascunho') AND enviado=0 ORDER BY recebida")
    if esp:
        d.append({'tipo': 'perguntas', 'urgente': True, 'titulo': f'{len(esp)} pergunta(s) de cliente esperando você',
                  'texto': esp[0]['texto'][:120], 'ir': 'perguntas', 'alvo': f'perg-{esp[0]["id"]}'})
    pend = banco.q("SELECT id,valor FROM conhecimento WHERE status='pendente'")
    if pend:
        d.append({'tipo': 'aprovar', 'titulo': f'{len(pend)} dado(s) pesquisados na internet esperando sua aprovação',
                  'texto': 'Confira se é o MESMO produto antes de aprovar.', 'ir': 'perguntas', 'alvo': 'bloco-aprovar'})
    av = banco.q("SELECT a.id, a.motivo, p.titulo FROM avisos a LEFT JOIN produtos p ON p.id=a.produto_id WHERE a.status='aberto'")
    for a in av[:3]:
        d.append({'tipo': 'banido', 'urgente': True, 'titulo': f'Anúncio bloqueado: {a["titulo"] or "produto não identificado"}',
                  'texto': f'motivo: {a["motivo"]} · veja se pode ser engano e conteste', 'ir': 'avisos', 'alvo': f'aviso-{a["id"]}'})
    for r in reposicao(banco)[:3]:
        d.append({'tipo': 'estoque', 'titulo': f'Repor: {r["titulo"]}', 'texto': r['texto'], 'ir': 'estoque', 'alvo': f'prod-{r["id"]}'})
    promo = banco.q("SELECT id,nome,ultimo_preco FROM vigias WHERE status='promocao'")
    for v in promo[:3]:
        d.append({'tipo': 'promocao', 'titulo': f'Promoção achada: {v["nome"]}', 'texto': f'preço agora {v["ultimo_preco"]:.2f}',
                  'ir': 'vigia', 'alvo': f'vig-{v["id"]}'})
    br = [c for c in lista_clientes(banco, filtro='brinde')][:3]
    for c in br:
        d.append({'tipo': 'brinde', 'titulo': f'{c["nome"] or c["usuario"]} comprou de novo ({c["pedidos_n"]}ª compra)',
                  'texto': c['sugestao_brinde'], 'ir': 'clientes', 'alvo': f'cli-{c["id"]}'})
    for p in precificador(banco):
        if p['abaixo'] and p['atual']['lucro'] < 0:
            d.append({'tipo': 'preco', 'urgente': True, 'titulo': f'Vendendo no prejuízo: {p["titulo"]}',
                      'texto': f'lucro por unidade R$ {p["atual"]["lucro"]:.2f}', 'ir': 'estoque', 'alvo': f'prod-{p["id"]}'})
    return d


def objetivos_do_dia(banco):
    h = hoje()
    obj = banco.q('SELECT * FROM objetivos WHERE data=? ORDER BY feito, ordem, id', (h,))
    if not obj:
        # o que ficou por fazer ontem passa para hoje (nada se perde)
        velhos = banco.q('SELECT * FROM objetivos WHERE data<? AND feito=0 ORDER BY data DESC, ordem LIMIT 20', (h,))
        for o in velhos:
            banco.atualizar('objetivos', o['id'], {'data': h})
        obj = banco.q('SELECT * FROM objetivos WHERE data=? ORDER BY feito, ordem, id', (h,))
    return obj


def painel(banco):
    hoje_s = hoje()
    ped_hoje = banco.q('SELECT total FROM pedidos WHERE substr(data,1,10)=?', (hoje_s,))
    fin = financeiro(banco)
    est = estoque_resumo(banco)['totais']
    esperando = banco.q("SELECT COUNT(*) n FROM perguntas WHERE status IN ('esperando','precisa_voce','rascunho') AND enviado=0")[0]['n']
    mais_antiga = banco.um("SELECT recebida FROM perguntas WHERE status IN ('esperando','precisa_voce','rascunho') AND enviado=0 ORDER BY recebida LIMIT 1")
    return {'pedidos_hoje': len(ped_hoje), 'vendido_hoje': round(sum(p['total'] or 0 for p in ped_hoje), 2),
            'perguntas_esperando': esperando, 'mais_antiga': mais_antiga['recebida'] if mais_antiga else None,
            'saldo_liquido': fin['saldo_liquido'], 'a_liberar': fin['a_liberar'], 'lucro_mes': fin['lucro_mes'],
            'estoque': est, 'decisoes': decisoes(banco), 'objetivos': objetivos_do_dia(banco), 'calendario': calendario(45)[:4],
            'clientes': banco.q('SELECT COUNT(*) n FROM clientes')[0]['n'],
            'eventos': banco.q('SELECT * FROM eventos ORDER BY id DESC LIMIT 12')}
