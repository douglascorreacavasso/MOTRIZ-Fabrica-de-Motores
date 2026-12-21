# MNEMOS — arquitetura e plano diretor
Versão 0.1.0 | Proposta de produto e protótipo verificável | 17/12/2026

## Objetivo e limites
Infraestrutura local de aprendizado contínuo para programas heterogêneos. Distinguir memória (registro), recuperação (consulta), aprendizado (alteração mensurável do comportamento) e transferência (benefício demonstrado no receptor). MRC propõe padrões/hipóteses; MNEMOS recebe sinais e aprende sob avaliação. Não pressupõe acesso aos pesos de modelos proprietários. Uma API de LLM fechada pode fornecer exemplos ou avaliações, mas não se torna treinável por isso. Cada programa conserva seu armazenamento especializado e decide o que exportar. Nenhum dado privado sai automaticamente.

## Topologia
Aplicativos → SDK/adaptadores → validação de esquema/proveniência → diário de eventos → memória privada por projeto/tarefa/esquema → laboratório/candidato → avaliação histórica e recente → aprovação/rejeição → registro de versão → inferência → feedback. Em produção, autenticação e autorização no gateway; fila durável com backpressure; isolamento de treinadores; snapshots imutáveis; serviço de distribuição assinado. Studio é cliente, não autoridade de promoção. Treinamento e uso local devem funcionar sem Internet após instalar dependências. A versão inicial usa chamadas Python e SQLite, sem servidor de rede.

## Componentes e contratos
| Componente | Função | Estado 0.1 |
|---|---|---|
| Core / Learn | Ingestão, classificação binária incremental, avaliação e versões | Protótipo executado; adaptador River escrito, não executado |
| Memory | Eventos privados, separação treino/retenção/recente, proveniência | Parcial; sem busca semântica |
| Replay | Reconstrução por manifesto ordenado de eventos | Executado; não é replay neural com buffer |
| Guardian | Barreiras de regressão, mínimo de amostras, deduplicação básica | Executado; critérios iniciais heurísticos |
| Recovery | Restauração de versão aprovada | Executado em teste; falta backup/desastre e migração |
| Transfer | Cópia explícita de exemplos autorizados para mesmo esquema | Executado; sem prova de transferência positiva real |
| Observer | Avaliação progressiva, rótulo tardio, observação sem rótulo | Planejado |
| Deep | Redes neurais, Avalanche, Deep River e PEFT | Planejado |
| Drift | ADWIN, Page-Hinkley, análise de distribuição e mudança de erro | Planejado |
| Meta | Escolha de estratégia com benchmark e orçamento | Planejado |
| Compression | Reservoir estratificado, coreset, compactação e política de descarte | Planejado |
| Bridge | SDK Python inicial; REST/gRPC, .NET/JS e eventos assíncronos | Parcial |
| Studio | Quatro abas, seleção de motor, importação JSON, demonstração | Código produzido; execução gráfica não verificada |
| Benchmark | Testes unitários e dados sintéticos | Executado parcialmente |
| Federation | Flower, agregação segura, privacidade diferencial | Planejado |

## Experiência e governança
Contrato inicial: ID idempotente, projeto, tarefa, schema_id, x numérico, y binário, partição, autorização de compartilhamento, origem, instante. Contrato futuro: versão semântica do esquema e hash de transformação, unidade, dimensão, modalidade, identidade autenticada, versão do produtor, timestamp de observação/rótulo, licença, finalidade, consentimento, qualidade, referência de artefato com SHA-256, política de retenção, expiração, revogação e linhagem. Um mesmo schema_id é apenas uma convenção no protótipo; validar formalmente compatibilidade no produto. Não importar executáveis, scripts, pickle ou pesos desconhecidos. A avaliação não pode entrar no treino. Dados sintéticos e reais em espaços separados.

Memórias: episódica (eventos), procedural (receitas e parâmetros), semântica (conhecimento validado), associativa (índice vetorial derivado), erros/sucessos (resultados auditados), temporária (fila), arquivo (snapshots). O índice vetorial não é fonte de verdade. Transferência nunca significa copiar pesos entre arquiteturas arbitrárias. Escolher exemplos, embeddings compatíveis, destilação com professor autorizado ou adaptadores compatíveis. O receptor testa candidato localmente. Autorização, remoção e revalidação precedem redistribuição. Na versão inicial, o SDK confia no chamador local e não oferece isolamento de segurança entre usuários do SO.

## Estratégias
River para tabular/stream: classificação, regressão, anomalia e drift; usar predict-then-learn e tratamento de rótulos tardios. Deep River para representação incremental; Avalanche para experiência por tarefa/classe/domínio, ER, EWC, SI, GEM/A-GEM, LwF e DER. Vowpal Wabbit para bandits com feedback parcial e avaliação off-policy; não confundir recompensa observada com contrafactual. Scikit-learn partial_fit como referência comparativa. MOA como laboratório Java independente, não carregar JVM no serviço padrão. PEFT/LoRA apenas para modelos compatíveis e autorizados, com testes de segurança e retenção. Flower para colaboração entre instâncias do mesmo modelo; agregação segura não basta para impedir vazamentos, envenenamento ou incompatibilidade. ONNX Runtime para inferência portátil e treinamento em dispositivos quando suportado, não como formato universal de estado de treino.

## Validação
Protocolo de produção: divisão temporal e por grupo, registro de previsão antes da atualização, janelas recentes independentes, conjunto histórico protegido e conjunto de teste final intocado. Baselines congelado, treino conjunto de referência quando viável, SGD ingênuo, replay, métodos regulares. Medir macro-F1, balanced accuracy, AUROC/calibração quando aplicável; MAE/RMSE para regressão; matriz tarefa×tempo, esquecimento médio, backward/forward transfer, atraso de drift, falsos alertas, latências p50/p95, memória, energia quando disponível. Medir também abstenção e robustez por subgrupo. Múltiplas sementes e intervalos de confiança. Limites por tarefa aprovados pelo responsável; exemplo inicial do protótipo: pelo menos 20 exemplos e duas classes por partição, acurácia >=70% em ambas, queda histórica <=5 pontos, queda recente <=2 pontos, melhoria estrita em pelo menos uma. Não tratar esses números como critérios universais. O protótipo usa os mesmos conjuntos para decidir promoção repetidamente e não possui teste final intocado, portanto métricas são demonstração, não prova de generalização produtiva. A reconstrução de modelo repassa todos os eventos de treino a cada inferência; otimizar com snapshots verificados e cache antes de escala.

## Integração dos projetos
| Aplicação | Sinal de aprendizado | Validação proposta |
|---|---|---|
| CAIN/Autotelic/GÊNESIS | novidade, diversidade, resultados de experimentos | generalização e diversidade preservada |
| ONÍRIA | previsão e consequência observada | erro de previsão fora da amostra |
| MORFOGÊNESE/XODÓ | forma, energia, estabilidade, movimento | integridade física e adaptação |
| MRC/BIM/NERAEL/Neurobica | hipótese confirmada, correção, escolha | acerto e retenção |
| OTA/OCROTA/VOTRA/CIS | profundidade, geometria, máscaras e erros de imagem | erro métrico, IoU, comparação visual |
| PLAYER/Studio Games | material, animação, colisões e desempenho | qualidade e FPS em cenas independentes |
| ORFEU | qualidade de áudio, ajustes e resultados | métricas de áudio e avaliação humana |
| ORIGAMI | dobra, colisão e integridade geométrica | testes físicos/geométricos |
| RIP Studio | fluxo, falhas e reparos | sucesso e idempotência |
| MARKETRON | estratégia, resultado, custo | experimento controlado, sem inferir causalidade de correlação |
| ROBOFICINA/CINÉTICA | estado, ação e resultado físico | simulação e limites de segurança |
| Arquiteto Infinity | latência, custo e qualidade por agente | avaliação independente e custo por tarefa |
| Fábrica de Metacognição | eficácia de estratégia | melhoria reproduzível |
Não foram conectados esses programas nesta entrega. Os sinais acima são contratos propostos, não capacidades verificadas dos repositórios.

## Interface e identidade
Studio com Central, rede, sessões ao vivo, memórias, treinamento, drift, candidatos, transferência, histórico, recuperação, laboratório, modo aula, configurações e relatório. Protótipo Tkinter com quatro abas e tema escuro; futura interface PySide6/QML com visual vidro, grafo e acessibilidade, evitando que transparência prejudique leitura. Ícone M neural, dois anéis de retenção/transferência, quatro nós de experiências e núcleo dourado, SVG/PNG/ICO multirresolução. O ícone é original para esta entrega, sem pesquisa de marca registrada.

## Cronograma por marcos (não são promessas de prazo)
| Marco | Saída | Critério de passagem |
|---|---|---|
| 01 | estrutura, eventos, identidade | testes do núcleo |
| 02 | River e avaliação prequential | benchmark stream e rótulo tardio |
| 03 | política de memória e backup | recuperação e exclusão testadas |
| 04 | drift | mudança abrupta, gradual e recorrente |
| 05 | replay e Avalanche | matriz retenção × tarefas |
| 06 | Deep River | imagens/embeddings, orçamento GPU |
| 07 | transferência | comparar receptor com/sem fonte |
| 08 | segurança e SDK | autenticação, contratos e abuso |
| 09 | MRC e CAIN pilotos | integração real e métricas |
| 10 | SDK JS/.NET e adaptadores restantes | contrato e regressão por projeto |
| 11 | busca e memória procedural | recuperação útil e proveniência |
| 12 | metaprendizado | selecionar estratégia sem vazamento |
| 13 | PEFT e bandits | avaliação específica por modalidade |
| 14 | Studio QML | testes de usabilidade e prints reais |
| 15 | laboratório e modo aula | experimentos reproduzíveis |
| 16 | distribuição/federação opcional | testes adversariais e compatibilidade |
| 17 | capacidade | 10k, 100k, 1M eventos, medir em hardware alvo |
| 18 | segurança/observabilidade | SBOM, dependências fixadas, backups |
| 19 | Windows | instalação limpa, upgrade, desinstalação, rollback, assinatura |
| 20 | release e documentação OBase | evidências, changelog e aprovação |

## Distribuição e recursos
Hardware-alvo inicial 32 GB RAM / 12 GB VRAM. Proposta de orçamento configurável: CPU default para River, worker GPU exclusivo, RAM 8 GB inicial para serviço, VRAM 8 GB inicial para treinamento neural, fila e limites de disco. Medir antes de prometer capacidade. Inno Setup + PyInstaller para EXE único de instalação; scripts incluídos, não compilados. Dados fora da pasta de instalação; atualização futura deve usar manifesto assinado, backup transacional, migração reversível e confirmação para apagar experiência. Index da raiz só informa instalação desktop; não servir o Studio via Pages. PTSA/Protocolo Universal: consultar texto oficial integral antes de certificar; aplicar preservação, evidência, rollback e documentação, sem declarar conformidade integral. Publicação no GitHub e OBase não executadas nesta entrega. A decisão de usar SQLite e Tkinter para protótipo, classificação binária inicial e política conservadora de promoção é proposta técnica, não requisito imposto pelo solicitante.
