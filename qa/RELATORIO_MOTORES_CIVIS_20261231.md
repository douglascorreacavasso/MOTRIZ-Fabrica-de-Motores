# Candidatos civis — 31/12/2026

Três motores independentes 0.1.0. Não incluem integração automática, controle de hardware, orientação, navegação ou certificação física. O contrato é compatível com o executor original; embutimento desativado até revisão.

- TRAMA PASSIVA: conferência documental de referências, valores e unidades de resistores/capacitores/indutores, terminais, redes e componentes conexos. Inspirado na medição de grafos MÉTRON.
- REGISTRO SENSORIAL: auditabilidade de séries ambientais de temperatura, umidade e iluminação, validação das unidades, amostras duplicadas, temporalidade, lacunas e agregados. Inspirado em fichas MÉTRON.
- PEÇAS RASTREÁVEIS: conciliação documental de estoque e ficha com diferenças, origem e identificadores. Inspirado em ROBOFICINA estado-robos e CHARNEIRA.

## Evidência real
Ambiente cloud, Python, nenhum binário de terceiros. Comando `python -B qa/test_motores_civis_candidatos_20261231.py`: 20 testes OK, 0 falhas, 0.058 s. Inclui controles negativos e comparativo explícito com um baseline ingênuo (presença do objeto aceita os três casos inválidos; motores novos rejeitam os três). Esse baseline NÃO é o código do MOTRIZ atual.

Com `motriz.contrato.validar` e `motriz.contrato.rodar` oficiais do repositório main levantado (árvore 0302b12885ff6f72f2771272a1f14b7f4150654e), os três contratos, exemplos positivos e entrada inválida passaram. Uma medição individual: TRAMA PASSIVA 0.149 ms/412 KiB; REGISTRO SENSORIAL 0.177 ms/377 KiB; PEÇAS RASTREÁVEIS 0.070 ms/261 KiB. Não é benchmark de escala.

## Limites
Nenhum teste físico. Nenhuma integração com ROBOFICINA realizada ainda, nenhum aplicativo instalado ou ativado. Não há validação de circuitos ativos, condições elétricas, compatibilidade física de peças ou decisões em tempo real. Revisão humana do contrato e catálogo antes de promover.
