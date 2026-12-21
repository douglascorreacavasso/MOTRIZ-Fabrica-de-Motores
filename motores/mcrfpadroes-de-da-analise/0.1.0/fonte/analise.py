# -*- coding: utf-8 -*-
"""SUTIL · varredura de uma tabela pequena (tela 05) e montagem dos achados (tela 06). Claude, 20/11/2026.
Ordem: cópia congelada da tabela → 8 famílias → ajuste pelo número de testes (Benjamini-Hochberg) → frases em português.
Regra de ouro: o número total de testes entra na conta do acaso; nada é escondido."""
import hashlib, json, time
import numpy as np
from . import familias as F
from .acaso import bh, bonferroni, de_cada_100, poucos_dados, rng as _rng, VERSAO_NUCLEO

Q_LIMITE = 0.05
TETO_TESTES = 2000


def impressao(tab):
    h = hashlib.sha256()
    for c in tab.colunas:
        h.update(c['nome'].encode('utf-8'))
        h.update(json.dumps([str(x) for x in c['bruto']], ensure_ascii=False).encode('utf-8'))
    return h.hexdigest()[:12]


def _ordem(tab):
    for tipo in ('data', 'indice'):
        for c in tab.colunas:
            if c['tipo'] == tipo:
                v = np.where(np.isfinite(c['valores']), c['valores'], np.inf)
                return np.argsort(v, kind='mergesort'), c['nome']
    return np.arange(tab.n), 'ordem das linhas'


def analisar(tab, embaralhamentos=9999, semente=0, pesos_familia=None, registro=None, ajuste='BH'):
    t0 = time.time(); rng = _rng(semente); m = int(embaralhamentos)
    log = registro if registro is not None else []
    nums = [c for c in tab.colunas if c['tipo'] == 'numero']
    cats = tab.categoricas()
    ordem, ordem_nome = _ordem(tab)
    log.append(f'cópia congelada · {tab.n} linhas · {len(nums)} colunas de número · {len(cats)} de texto · ordem do tempo: {ordem_nome}')
    testes = []
    r1, pulados = F.f1_repeticao(nums + cats, ordem, m, rng); testes += r1; log.append(f'F1 repetição curta · {len(r1)} testes')
    if pulados: log.append(f'F1 pulou {", ".join(pulados)}: leituras vizinhas parecidas demais para este teste')
    r = F.f2_coocorrencia(cats, m, rng); testes += r; log.append(f'F2 coocorrência · {len(r)} testes')
    r = F.f3_intervalo(cats, ordem, m, rng); testes += r; log.append(f'F3 intervalo regular · {len(r)} testes')
    r = F.f4_subgrupos(cats, nums, m, rng); testes += r; log.append(f'F4 subgrupo · {len(r)} testes')
    ordenadas = [dict(c, valores=c['valores'][ordem]) for c in nums]
    r = F.f5_tendencia(nums, ordem); testes += r; log.append(f'F5 tendência · {len(r)} testes')
    r = F.f6_relacoes(ordenadas, m, rng); testes += r; log.append(f'F6 relação entre colunas · {len(r)} testes')
    r = F.f7_formulas(nums, m, rng); testes += r; log.append(f'F7 fórmula curta · {len(r)} testes (só as que melhoram)')
    defeitos = F.f8_defeitos(tab); log.append(f'F8 defeitos · {len(defeitos)} (checagem direta, sem acaso)')
    # o ajuste usa TODOS os testes feitos (cortar os fracos antes do ajuste seria trapaça)
    q = (bonferroni if ajuste == 'Bonferroni' else bh)([x['p'] for x in testes]) if testes else []
    for x, qq in zip(testes, q): x['q'] = float(qq)
    total_testes = len(testes); fora = []
    if total_testes > TETO_TESTES:     # teto de exibição: os mais fracos saem da lista, e a lista do que saiu vai para o relatório
        testes.sort(key=lambda x: x['p']); fora = [x['titulo'] for x in testes[TETO_TESTES:]]; testes = testes[:TETO_TESTES]; q = [x['q'] for x in testes]
        log.append(f'teto de {TETO_TESTES} testes mostrados: {len(fora)} mais fracos ficaram de fora da lista (todos contaram no ajuste)')
    pesos = pesos_familia or {}
    for x, qq in zip(testes, q):
        x['q'] = float(qq)
        x['estado'] = 'passou' if (qq <= Q_LIMITE and x['n'] >= F.MIN_CASOS) else ('quase' if x['p'] <= 0.05 else 'nao')
        x['frase_final'] = poucos_dados(x['n']) + x['frase'] + \
            f' De cada 100 tabelas embaralhadas, {de_cada_100(x["p"])} mostram isso; contando os {total_testes} testes feitos, a chance de ser sorte fica em {qq * 100:.1f}%.'
        x['peso_aprendido'] = float(pesos.get(x['familia'], 1.0))
        x['id'] = hashlib.sha1(f"{x['familia']}|{x['titulo']}".encode('utf-8')).hexdigest()[:10]
    for d in defeitos:
        d.update(q=0.0, estado='defeito', frase_final=poucos_dados(d['n']) + d['frase'] + ' Checagem direta, não depende de acaso.',
                 peso_aprendido=float(pesos.get('F8', 1.0)), id=hashlib.sha1(f"F8|{d['titulo']}".encode('utf-8')).hexdigest()[:10])
    # a ordem de quem passou usa o peso aprendido no grafo (feedback do doug); a estatística nunca muda com o feedback
    passaram = sorted([x for x in testes if x['estado'] == 'passou'], key=lambda x: (-x['peso_aprendido'], x['q']))
    quase = sorted([x for x in testes if x['estado'] == 'quase'], key=lambda x: x['p'])
    log.append(f'ajuste pelo número de testes sobre {total_testes} · {len(passaram)} passaram · {len(quase)} "quase"')
    esperado_quase = round(0.05 * len(testes), 1)
    return dict(impressao=impressao(tab), versao_nucleo=VERSAO_NUCLEO, ajuste=ajuste, fora_do_teto=fora[:200], linhas=tab.n, testes=total_testes, embaralhamentos=m, passaram=passaram, quase=quase[:12],
                defeitos=defeitos, esperado_quase=esperado_quase, segundos=round(time.time() - t0, 1), registro=log,
                por_familia={f: sum(1 for x in testes if x['familia'] == f) for f in F.NOMES})
