# MOTRIZ — geração tipificada CAIN R24 (candidato de integração)

Base de código 0.4.2 candidata, continuação da prova publicada de geração tipificada
(6 receitas; 126/126 oráculo e 72/72 executor). A versão instalada continua intacta.
A consolidação com Fusion 0.5.1 e experiências de ambas permanece separada.

Na própria aba Sugestão de motor, o novo controle de geração R24 permite modo aleatório,
dirigido para suavização de ruído ou robustez a extremos, com semente reproduzível.
Se a sugestão clássica de séries se abstém e a opção de fallback está marcada, a
geração de candidato é acionada. O planner R24 busca estrutura de estágios (não lista de
receitas), parâmetros e ordem respeitando portas e restrições do domínio numérico.
O adaptador abre apenas ECO/LIMIAR de versão ativa e SHA auditados; lê metadados do catálogo
via SQLite mode=ro/query_only, sem vasculhar fontes de outros motores. Cada candidato
passa pela própria validação de contrato MRCF/MOTRIZ e 12 casos de oráculo independente
e negativos no executor nativo, incluindo série constante, curta e extrema.
Deduplicação por assinatura de passos/parâmetros, nome de candidato, contratos com
assinatura CAIN no catálogo e histórico isolado. Não há prova de novidade semântica
global contra todos os motores nem promessa de ganho.

Candidatos, recibos e pacote .motor são gravados em dados/cain_r24_geracao;
não registra nem ativa no catálogo, não modifica grafo/treinos/provas de MOTRIZ.
O grafo CAIN R17 original mantém pesos separados de prova e preferência. Feedback humano
único ordena propostas futuras; rejeições e candidatos não promovidos são preservados.
Pacote exportável só após oráculo + executor e integridade da fonte, contrato e recibo.
O receptor neural usa o MLP 8-8-1 real de R17/laboratory, adaptador dedicado e oito atributos derivados da receita (etapas, posição, comprimento, parâmetros normalizados). Recibos técnicos são recomputados ao reabrir estado, fonte/contrato preservados, ciclo por rodada com novos candidatos. Só observa rótulos de validade quando o executor independente terminou e catálogo não mudou; falhas de infraestrutura/abstenções não inventam negativos. Cold start requer no mínimo 20 exemplos, 5 ciclos e ambas as classes em treino e reserva fixa; eventual treino fica candidato consultivo, sem usar peso para seleção antes de aceitação independente no domínio. Não há prova de treinamento no domínio nesta rodada (somente 6 positivos genuínos), nem simulação de pulsos 3D, mídia, fontes arbitrárias ou execução externa.

A guarda real de recursos (mínimo 10,5 GiB disponível, CPU <55%) permanece obrigatória.
Na máquina física em 28/12 a pré-checagem recusou 10,0 GiB / CPU 63,2%.
Não foi contornada no produto e não houve execução real pesada. A prova de integração
CI usa exclusivamente uma bancada sintética e mock da medição de recursos no teste,
com teste explícito da recusa e sem flag de bypass de produção. Fonte e provas de
origem preservadas; candidato sem instalação, sem repositório adicional.

receiver-neural.cjs SHA256 f164cc3c313c01825edbb300bd6d32657405b5c4c8b35492b36f89fe2b8b9d00
