# -*- coding: utf-8 -*-
"""Grava a ESTRUTURA do projeto Bolsa no formato GEP (E:\\NERAEL_GEP\\bolsa.gep.sqlite). Escrito pelo Claude em 06/12/2026.
Tudo aqui tem origem 'claude_infraestrutura': é desenho de projeto, NÃO aprendizado do Nerael. O aprendizado de verdade (uso, feedback do doug,
simulação própria) entra depois, pelos programas, com a origem certa. Idempotente: repetir não duplica (o contrato reforça o que já existe)."""
import sys
sys.path.insert(0, r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS')
from gep import GEP
O = 'claude_infraestrutura'
g = GEP('bolsa', r'E:\NERAEL_GEP\bolsa.gep.sqlite', versao_programa='desenho_06dez', autor='claude')
with g.lote():
    prog = {}
    for k, t in [('mesa', 'BV_MESA: tela do doug, papéis de análise, debate touro x urso, parecer (porta 47950)'),
                 ('dados', 'BV_DADOS: preço, balanço, macro e notícia com data de chegada, origem e licença (porta 47951)'),
                 ('leitor', 'BV_LEITOR: PDF, imagem de gráfico, tabela escaneada, áudio e vídeo viram dado (porta 47952)'),
                 ('lab', 'BV_LAB: regra, backtest honesto, walk-forward, contador de tentativas, prova ao vivo em papel (porta 47953)'),
                 ('guarda', 'BV_GUARDA: veto de risco, imposto e regra; diário imutável de decisões (porta 47954)')]:
        prog[k] = g.no('prog_' + k, t, tipo='entidade', camada='bolsa_programas', origem=O)
    ext = {}
    for k, t in [('pesquisador', 'Pesquisador (porta 47910): única porta de leitura da internet'), ('mcr', 'MCR: programa de padrões, mede contra o acaso'),
                 ('ocrota', 'Ocrota: OCR de PDF e imagem'), ('ota', 'OTA: observa a tela, nunca clica em ordem')]:
        ext[k] = g.no('ext_' + k, t, tipo='entidade', camada='bolsa_programas', origem=O)
    regra = {}
    for k, t in [('sem_dinheiro_real', 'regra: nenhum programa da Bolsa envia ordem a corretora nem guarda chave de corretora'),
                 ('nunca_compre_venda', 'regra: o agente não escreve compre ou venda; mostra evidência a favor, contra e o que falta'),
                 ('prova_antes_de_confianca', 'regra: estratégia só vale com teste fora da amostra, custos, imposto, contagem de tentativas e prova ao vivo em papel'),
                 ('dado_com_data_de_chegada', 'regra: todo dado guarda origem, licença e data de chegada (point-in-time) contra vazamento de futuro'),
                 ('afirmacao_com_fonte', 'regra: afirmação sem fonte é descartada pelo Árbitro e registrada'),
                 ('diario_so_acrescenta', 'regra: o diário de decisões só acrescenta; nada se edita nem se apaga'),
                 ('modelo_de_fora_so_gabarito', 'regra do doug: modelo externo (FinBERT, FinGPT) só como alvo de imitação, nunca vira conhecimento')]:
        regra[k] = g.no('regra_' + k, t, tipo='regra', camada='bolsa_regras', origem=O)
    risco = {}
    for k, t in [('vazamento_futuro', 'risco: teste usa informação que ainda não existia'), ('vazamento_modelo', 'risco: o modelo já viu o que está sendo previsto'),
                 ('excesso_tentativas', 'risco: testar muitas variações e mostrar a melhor é mostrar sorte'), ('custo_imposto', 'risco: custo e imposto ignorados no teste'),
                 ('licenca_dado', 'risco: dado com licença restrita, ex. yfinance só uso pessoal'), ('regra_muda', 'risco: IR e CVM mudam; regra precisa de data de vigência')]:
        risco[k] = g.no('risco_' + k, t, tipo='conceito', camada='bolsa_riscos', origem=O)
    # ligações entre programas (as mesmas da decisão)
    for a, b in [('mesa', 'dados'), ('mesa', 'leitor'), ('mesa', 'lab'), ('mesa', 'guarda'), ('lab', 'dados'), ('lab', 'guarda'), ('leitor', 'dados')]:
        g.aresta(prog[a], prog[b], 'usa', 1.0, origem=O)
    for a, b in [('dados', 'pesquisador'), ('lab', 'mcr'), ('leitor', 'ocrota'), ('mesa', 'ota')]:
        g.aresta(prog[a], ext[b], 'usa', 1.0, origem=O)
    # regra -> quem cumpre
    for r, p in [('sem_dinheiro_real', 'guarda'), ('nunca_compre_venda', 'mesa'), ('prova_antes_de_confianca', 'lab'), ('dado_com_data_de_chegada', 'dados'),
                 ('afirmacao_com_fonte', 'mesa'), ('diario_so_acrescenta', 'guarda')]:
        g.aresta(regra[r], prog[p], 'parte_de', 1.0, origem=O)
    g.aresta(regra['modelo_de_fora_so_gabarito'], prog['leitor'], 'parte_de', 1.0, origem=O)
    # risco -> regra que corrige
    for rk, rg in [('vazamento_futuro', 'dado_com_data_de_chegada'), ('vazamento_modelo', 'modelo_de_fora_so_gabarito'), ('excesso_tentativas', 'prova_antes_de_confianca'),
                   ('custo_imposto', 'prova_antes_de_confianca'), ('licenca_dado', 'dado_com_data_de_chegada'), ('regra_muda', 'afirmacao_com_fonte')]:
        g.aresta(regra[rg], risco[rk], 'corrige', 1.0, origem=O)
    # variáveis PROPOSTAS (o doug decide)
    g.variavel('limite_concentracao_setor', 0.35, minimo=0.1, maximo=1.0, unidade='fracao', de=prog['guarda'], origem=O)
    g.variavel('limite_perda_carteira_papel', 0.10, minimo=0.01, maximo=0.5, unidade='fracao', de=prog['guarda'], origem=O)
    g.variavel('semanas_prova_ao_vivo', 12, minimo=4, maximo=52, unidade='semanas', de=prog['lab'], origem=O)
    g.variavel('janela_trancada_fora_da_amostra', 0.20, minimo=0.1, maximo=0.5, unidade='fracao', de=prog['lab'], origem=O)
    g.variavel('registros_minimos_para_tendencia_diario', 30, minimo=10, maximo=200, unidade='registros', de=prog['guarda'], origem=O)
g.fechar()
print('ok: bolsa.gep.sqlite')
