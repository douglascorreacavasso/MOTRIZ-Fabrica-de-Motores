# Bancada de geração tipificada CAIN R24 — 28/12/2026

Candidato de pesquisa baseado na revisão 0.4.2. Não altera o catálogo, a instalação, a versão ativa ou o repositório principal. O objetivo é substituir a dependência exclusiva de receitas autoradas por busca de sequências de operações auditadas no catálogo.

Execução (com cópia consistente ou catálogo fechado, pacote CAIN R24 exato e saída nova, fora da instalação):
`python qa/geracao_tipificada_r24.py --catalog DIRETORIO_MOTRIZ --cain DIRETORIO_PLANNING_R24 --output DIRETORIO_NOVO_QA`

O catálogo consultado apenas para leitura tinha 382 motores e 447 versões. Os pais ECO 0.1.0 e LIMIAR 0.1.1 foram fixados pelos hashes das fontes e pela versão ativa. A geração usa operações puras de séries: filtragem, suavização, normalização, estatística e classificação. Variáveis e restrições tipadas do planner CAIN R24 geram caminhos e parâmetros de acordo com objetivos aleatório e direcionados, e os candidatos são convertidos em motor.py a partir de funções auditadas, sem execução de código arbitrário ou fontes imprevistas.

Resultado: seis receitas distintas por assinatura de estrutura/parâmetros, inéditas em comparação com as duas sequências dos pais auditados. 126/126 verificações independentes (incluindo entradas negativas), 72/72 pelo contrato/executor real do MOTRIZ, seis recibos técnicos persistidos no grafo R17 isolado, três verificações de reinício lógico, desduplicação e perfil independente; 126/126 na reexecução portátil. Catálogo preservado. O objetivo de novidade semântica global entre os 382 motores ainda não foi provado; não alegar superioridade ou treino neural.

A bancada não é integração final de interface nem novo produto/instalador. O passo seguinte é incorporar o adaptador à função de geração do MOTRIZ, cruzar assinaturas com catálogo autorizado, manter chave CAIN por receptor, validar novos motores com oráculos próprios e registrar apenas após aprovação; preservar a linhagem de ambas as experiências existentes antes de consolidar a única versão oficial.
