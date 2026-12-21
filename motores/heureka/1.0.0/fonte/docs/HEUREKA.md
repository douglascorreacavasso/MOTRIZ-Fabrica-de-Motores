# HEUREKA — Motor de Descoberta Científica
Autor: Douglas Corrêa Cavasso. Revisão 17/12/2026. Fundação alpha, não homologada.
## Missão
Transformar observações em hipóteses concorrentes, protocolos, experimentos, refutações e evidências reproduzíveis. Ajuste de equação não comprova causalidade, novidade ou validade universal.
## Arquitetura
Desktop local → coordenador → dados imutáveis e hash → protocolo pré-registrado → divisão treino/teste → workers isolados → adaptadores → avaliação → refutação → reprodução → SQLite → exportação JSON/RO-Crate. Sem execução de código arbitrário ou acesso a instrumentos/rede por padrão. Limites de recursos: dois workers inicialmente, expansão condicionada à medição.
## Bancadas (24)
Central, Observatório, Dados, Hipóteses, Matemática, Causalidade, Temporal, Experimentos, Física, Contrafactuais, Estatística, Refutação, Reprodução, Anomalias, Generalização, Vida Artificial, Inteligência, Biblioteca Científica, Biblioteca de Falhas, Grafo, Integrações, Metacognição, Aula, Relatórios.
## Motores previstos (28)
Observação, anomalias, curiosidade, perguntas, hipóteses, matemática, causalidade, temporal, dinâmica, desenho experimental, simulação, otimização, contrafactual, refutação, contraexemplos, estatística, incerteza, reprodução, generalização, literatura, novidade, memória, metacognição, transferência, aprendizagem, auditoria, segurança, coordenação.
## Fusão tecnológica
Orange/Orange Canvas: referência visual funcional, sem copiar código GPL antes da revisão de licença. Tetrad (CMU), jamovi, OpenMOLE e OpenModelica: referências de bancadas; integração por adaptadores quando viável. PySR/SymbolicRegression.jl para regressão simbólica; PySINDy para dinâmica; DoWhy, causal-learn, Tigramite, DAGitty e pcalg para causalidade; BoTorch, Optuna, SALib, Ax para experimentos; SciPy, statsmodels, PyMC, SymPy, Pint para estatística e matemática; Z3, Lean e Hypothesis para contraexemplos; DuckDB, SQLite, MLflow para dados e proveniência; FMPy para FMI; Mesa para agentes. AI Scientist como referência de automação, sem habilitar execução livre. Fontes: https://orangedatamining.com/ ; https://pysr.ai/ ; https://www.pywhy.org/dowhy/ ; https://openmole.org/ ; https://openmodelica.org/ ; https://www.jamovi.org/ ; https://www.dagitty.net/ ; https://cran.r-project.org/ ; https://www.nist.gov/ ; https://openalex.org/ ; https://www.researchobject.org/ro-crate/ ; https://osf.io/ . Candidatos adicionais constam no README. Auditoria de versões/licenças e integração executável pendentes.
## Fronteiras
Fábrica de Fórmulas: geração/avaliação de expressões e unidades; Metacognição: revisão metodológica e memória; MRC: padrões; CAIN/BIM: experiências e agentes; Mesa3D: simulações; Bolsa: análise histórica sem ordens. Adaptadores versionados, sem alterar bancos alheios. MNEMOS recebe evidências somente por contrato autorizado.
## Identidade
Obsidiana #080E19, painel #101E30, ciano #36DDF4, ouro #FFD166, violeta #9F7AEA, verde #42E5A4, coral #FF647C. Prisma hexagonal, órbitas e núcleo dourado. Protótipo local anterior V0.2 possui 24 telas; seus arquivos não foram incorporados nesta branch nesta rodada.
## Fluxograma
```mermaid
flowchart TD
 A[Observação] --> B[Hipóteses concorrentes]
 B --> C[Protocolo e divisão de dados]
 C --> D[Experimentos]
 D --> E[Avaliação e refutação]
 E --> F{Resultado}
 F -->|Inconclusivo ou refutado| B
 F -->|Evidência favorável| G[Reprodução]
 G --> H[Auditoria e memória]
 H --> A
```
## Estados científicos
Observado, hipótese, planejado, executado, refutado/inconclusivo/favorável, reproduzido internamente, reproduzido independentemente, generalizado, validado externamente. Nunca atribuir validação externa automaticamente.
## Homologação
Testar verdade conhecida, ruído, confundimento, efeito nulo, dados inválidos, temporalidade, extrapolação, múltiplas comparações, reprodutibilidade, falha de worker, persistência, integração, instalação/atualização/rollback. Protocolo Universal e PTSA em DOCUMENTA-O-BASE. Fonte publicada em branch candidata não equivale a release. Index raiz informativo, instalador único Windows a preparar, dados separados, ícone consistente.
## Entrega atual
Núcleo Python inicial para comparar previsões em dados reservados, registrar evidências SQLite e exportar JSON; testes unitários fornecidos, execução ainda não comprovada no GitHub. Integrações PySR/DoWhy, UI desktop, instalador, homologação e revisão de licenças pendentes. Não substituir o protótipo visual local.
