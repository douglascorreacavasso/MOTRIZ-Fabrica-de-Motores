# MNEMOS — Levantamento e plano de integração v0.3.0
17/12/2026 · Desenvolvimento privado · Nenhuma publicação ou criação de repositório.

## Decisão de arquitetura
A interface usa o padrão funcional do MLflow (experimentos, métricas, registro de modelos e comparação), Aim (exploradores e painéis), MOA (laboratório de fluxo contínuo) e Orange (organização visual de ferramentas). O front-end atual foi escrito localmente em HTML/CSS/JS, não é um fork nem contém código copiado desses quatro projetos. A implementação combina o núcleo v0.2.0, SQLite e um adaptador scikit-learn realmente testado. As bibliotecas demais são candidatos, não funcionalidades já incorporadas. Um só produto e uma só interface; bibliotecas e processos opcionais permanecem isolados, para evitar dependências incompatíveis.

## Repositórios e componentes avaliados
Prioridades: P0 núcleo; P1 próxima etapa; P2 laboratório/escala; R referência, sem dependência padrão. As licenças devem ser validadas no commit fixado e em suas dependências antes de incorporar/distribuir. Não há auditoria legal final ou lockfile de terceiros nesta rodada.

| Projeto / fonte primária | Capacidade e destino MNEMOS | Prioridade / decisão |
|---|---|---|
| [River](https://github.com/online-ml/river) | learn_one, métricas progressivas, ADWIN; Learn/Drift | P0; adaptador anterior não testado (pacote ausente) |
| [scikit-learn](https://github.com/scikit-learn/scikit-learn) | SGDClassifier.partial_fit, comparação; Learn | P0; adaptador testado; reconstrução por manifesto, sem snapshot próprio |
| [Avalanche](https://github.com/ContinualAI/avalanche) | Replay, EWC e benchmarks; Deep/Retention | P1; worker neural PyTorch; MIT no projeto consultado |
| [Deep River](https://github.com/online-ml/deep-river) | API de streaming com PyTorch; Deep | P1; alternativa neural incremental |
| [Continual Learning Baselines](https://github.com/ContinualAI/continual-learning-baselines) | Reprodução de algoritmos; Benchmark | P1; referência experimental, não duplicar Avalanche |
| [CapyMOA](https://github.com/adaptive-machine-learning/CapyMOA) | Aprendizado em fluxos, OCL, árvores e detecção de mudanças | P1; avaliar BSD-3-Clause e dependências Java |
| [MOA](https://github.com/Waikato/moa) | Avaliação e algoritmos de streaming; Benchmark | P2; executar laboratório Java separado; revisar GPL |
| [Mammoth](https://github.com/aimagelab/mammoth) | Comparação de métodos contínuos PyTorch | P2; pesquisa, verificar licença e datasets |
| [Renate](https://github.com/awslabs/renate) | Treinamento contínuo e atualização | R; repositório arquivado, não incluir em produção |
| [Vowpal Wabbit](https://github.com/VowpalWabbit/vowpal_wabbit) | Online learning e bandits; Reward/Selection | P2; decisões com recompensa observável |
| [Evidently](https://github.com/evidentlyai/evidently) | Relatórios e monitoramento; Drift/Guardian | P1; comparar com ADWIN; Apache-2.0 no repo consultado |
| [Alibi Detect](https://github.com/SeldonIO/alibi-detect) | Drift multivariado e outliers | R/P2; descrito como source-available, não assumir licença permissiva |
| [FAISS](https://github.com/facebookresearch/faiss) | Índice local de vetores; Memory | P1; medir recall e latência, manter fallback exato |
| [Qdrant](https://github.com/qdrant/qdrant) | Banco vetorial com metadados; Memory/Transfer | P2; alternativa de escala, não obrigatório junto com FAISS |
| [DuckDB](https://github.com/duckdb/duckdb) | SQL analítico sobre históricos; Audit | P1; SQLite continua transacional |
| [MLflow](https://github.com/mlflow/mlflow) | Tracking e model registry; Versions/Laboratory | P1; referência visual principal e futura integração por API |
| [Aim](https://github.com/aimhubio/aim) | Comparação visual e exploradores; Visual | R/P2; evitar duplicar armazenamento do MLflow |
| [ClearML](https://github.com/clearml/clearml) | Experimentos e orquestração | R/P2; alternativa pesada, avaliar cada componente/licença |
| [Optuna](https://github.com/optuna/optuna) | Otimização de hiperparâmetros | P2; nunca otimizar no conjunto final cego |
| [Flower](https://github.com/flwrlabs/flower) | Aprendizado federado | P2; somente modelos compatíveis e dados autorizados |
| [Apache ECharts](https://github.com/apache/echarts) | Gráficos interativos | P1; Apache-2.0 e avisos de subcomponentes |
| [Dash Cytoscape](https://github.com/plotly/dash-cytoscape) | Grafo cognitivo / workflow | P2; MIT indicado, alternativa a Cytoscape.js direto |
| [Plotly.js](https://github.com/plotly/plotly.js) | Gráficos científicos | R; alternativa a ECharts, não carregar ambos por padrão |
| [Grafana](https://github.com/grafana/grafana) | Painéis e observabilidade | R; AGPL-3.0 com exceções específicas; não copiar código por padrão |

## Distribuição, programas e fontes fora do GitHub
Alguns possuem também repositório GitHub, mas a origem/documentação/download abaixo é independente. Dados e referências não são motores executáveis.

| Fonte | Aproveitamento |
|---|---|
| [MOA — Universidade de Waikato](https://moa.cms.waikato.ac.nz/getting-started/) | ZIP e GUI/CLI de experimentos; benchmark Java |
| [WEKA — SourceForge](https://sourceforge.net/projects/weka/) | Programa Windows de análise, visualização e baselines; GPL a revisar |
| [Orange Data Mining](https://orangedatamining.com/) | Programa visual com widgets e workflows; referência de interação, não copiar código sem licença |
| [R stream — CRAN](https://cran.r-project.org/web/packages/stream/) | Agrupamento em fluxos e geradores; laboratório R isolado |
| [CapyMOA — PyPI](https://pypi.org/project/capymoa/) | Distribuição Python de algoritmos de fluxo |
| [River — documentação](https://riverml.xyz/) | Interfaces e validação progressiva |
| [MLflow — documentação](https://mlflow.org/docs/latest/ml/tracking/) | UI, métricas, parâmetros, artefatos e comparações |
| [OpenML](https://docs.openml.org/benchmark/) | Conjuntos padronizados; confirmar licenças por dataset |
| [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) | Governança e risco; referência anterior, não biblioteca |
| [Nature: loss of plasticity](https://www.nature.com/articles/s41586-024-07711-7) | Pesquisa anterior de plasticidade; hipóteses experimentais, não garantia |

## Cruzamento concreto e ordem
1. Núcleo: SQLite + adaptadores SGD/scikit-learn/River. Protocolo por tarefa, esquema, versão e procedência. River permanece P0 bloqueado nesta máquina.
2. Validação: River ADWIN + Evidently (dados e erro separados) + MOA/CapyMOA para benchmark; não promover automaticamente em alerta.
3. Neural: PyTorch + Avalanche + Deep River (workers e ambientes separados); Mammoth apenas para comparar estratégias de replay e regularização.
4. Memória: SQLite para origem e permissão, FAISS para busca local e DuckDB para consultas; Qdrant apenas se escala/concorrência justificar.
5. Registro: MLflow API para experimentos e artefatos; manifesto assinado e recuperação local. Aim como referência de visualização.
6. UI: padrões MLflow/Aim + laboratório MOA/Orange; ECharts/Cytoscape opcional; interface original e paleta MNEMOS.
7. Cooperação: passaporte de conhecimento, autorização, validação no receptor e somente então promoção; Flower opcional, não confundir transferência de registros com aprendizado federado.

## Requisitos de aceitação e PTSA
- Cada adaptador deve declarar operações, formatos, licenças, hardware, versões fixas e capacidade de persistir/reconstituir o estado. A versão atual não contém esse manifesto completo.
- Conjuntos de treinamento, validação e teste cego independentes por origem/tempo; medir acurácia balanceada, F1, calibração, retenção e tempo, não apenas acurácia. No protótipo só existe teste de duplicidade exata e precisão binária; repetição do mesmo conjunto pode causar sobreajuste.
- Transferência: cópia autorizada não significa melhoria; comparar receptor com e sem transferência, medir regressão por tarefa, revogar futuros acessos e documentar política de exclusão.
- Stress: 10 mil/100 mil/1 milhão, RAM/GPU/latência, falhas de disco, concorrência, restauração após corrupção. Não realizados na v0.3.0.
- Segurança: proteger segredos, validar importações atomicamente, quotas, isolamento de workers, inventário de dependências/SBOM; restrição loopback e token local já implementados, não equivalem a autenticação multiusuário.
- Windows: instalador EXE, ícone ICO e atualização controlada; build e testes em máquina limpa ainda pendentes. Preservar v0.2.0 e v0.1.0. Nenhuma publicação até autorização.

## Interface e próximos incrementos
11 bancadas funcionais iniciais: Central, Experiências, Aprendizado, Memória, Retenção, Mudanças, Versões, Transferência, Auditoria, Fluxograma e Configurações. Próximas: editor visual de pipelines, fila de treinamento e cancelamento, gráfico temporal real, comparação multicritério, modo aula, passaporte e quarentena, biblioteca neural e integração-piloto MRC/CAIN. A rede da Central é conceitual e não mostra programas conectados. Capturas são renderizações do HTML/CSS/JS real com respostas reais da API gravadas; a navegação direta no Chromium gerenciado foi bloqueada. Testes de API foram executados separadamente.
