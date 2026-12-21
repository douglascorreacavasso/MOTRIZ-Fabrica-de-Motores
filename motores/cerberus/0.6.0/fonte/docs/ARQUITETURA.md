# CERBERUS — arquitetura e especificação 0.1
Lema: Nenhuma evolução sem comprovação. Nenhuma atualização sem validação.

## Objetivos e limites
Motor transversal, local por padrão, sem dependência obrigatória de IA. PTSA determina requisitos; CERBERUS executa e documenta testes. O texto oficial do PTSA não foi fornecido nesta conversa, portanto não há declaração de conformidade. Nenhum repositório, release ou serviço remoto será criado nesta etapa. O pacote é protótipo executável de código-fonte, não produto Windows certificado.

## Estrutura-alvo
```
Pasta local → inventário (Vigilância) → perfil/política → plano
      → executores isolados (Resistência) → normalizador de evidências
      → comparação com baseline (Integridade) → gate → relatório + memória
```
Núcleo Python 3.10+, SQLite local, GUI Tk e CLI. Motores lógicos presentes, não processos independentes nesta versão. A arquitetura futura separará os executores por processo/VM e permitirá filas com quotas de CPU/GPU/RAM, cancelamento, timeout, sementes e repetição. Nenhum agente de IA poderá mudar um resultado ou aprovar uma release. A interface usa escudo de três cabeças, vermelho/vigilância, dourado/resistência e ciano/integridade.

## Contratos de dados
- Snapshot v1: timestamp, arquivos relativos com bytes/SHA-256, problemas, sintaxe, exclusões e flag complete. Não é assinatura digital nem backup.
- Política JSON: required_files, require_syntax, required_external. A versão atual não pode aprovar o PTSA nem testes externos; toda evidência externa permanece NOT_RUN.
- Resultado: id, head, status, detail, required. Estados PASS, FAIL, NOT_RUN, ERROR, NOT_APPLICABLE. Controles obrigatórios não PASS impedem aprovação, inclusive NOT_APPLICABLE até mecanismo formal de justificativa.
- Relatório: identificador, instante, projeto, estado, resultados, snapshot, diff e política. Persistência SQLite + JSON e HTML local.
- Defeito: id, instante, título, reprodução, estado. A versão futura acrescentará gravidade, versão, seed, evidência, fingerprint e associação a teste permanente.
- Adaptador futuro: manifesto com ID/versão, linguagem, pré-requisitos, entradas, capacidades, lista de artefatos, timeout/quotas, classificação do risco e schema de resultados. Só executar adaptadores aprovados. Importação de JUnit/SARIF/OTel deve manter proveniência e distinguir resultado importado de resultado verificado.

## Bancadas e critérios de aceite
| Bancada | Implementação atual / critério futuro |
|---|---|
| 01 Central | painel e estado da última tarefa; futuro: fila/cancelamento e métricas |
| 02 Importação | seletor de pasta local somente leitura lógica; futuro: importação de arquivos com limites |
| 03 Anatomia | inventário e sintaxe Python/JSON; futuro: grafo de dependências |
| 04 Funcionais | planejado: requisitos vinculados a casos, resultados e cobertura |
| 05 Regressão | arquivos adicionados/removidos/modificados; remoção reprova; futuro: baselines aprovadas e comparações semânticas |
| 06 Estresse | autoteste JSON local; futuro: cargas específicas do alvo com SLOs |
| 07 Interface | planejado: ações observadas, asserts e screenshots |
| 08 Instalação | planejado: VM limpa, instalar/atualizar/desinstalar, dados preservados conforme política |
| 09 Integração | planejado: contratos consumidor/provedor, versões e compatibilidade |
| 10 APIs | planejado: contratos e sequências com estado |
| 11 Segurança | planejado: escopo autorizado, rede restrita, sem segredos nos logs |
| 12 Desempenho | planejado: p95/p99, taxa de erros, CPU/RAM/GPU quando disponíveis |
| 13 Persistência | parcial: persistência do histórico do próprio CERBERUS; futuro: alvo após reinício/queda |
| 14 Compatibilidade | planejado: matriz OS/arquitetura/tela, drivers e versões |
| 15 Falhas | registro manual; futuro: minimização/reprodução automática |
| 16 Comparador visual | planejado: imagens de referência, SSIM e tolerância por região |
| 17 Laboratório 3D | planejado: validade de malha, interseções, colisor e tolerâncias |
| 18 Laboratório IA | planejado: conjunto fixo + holdout, variância, drift, qualidade e custo |
| 19 Longa duração | planejado: soak, tendência de RAM/handles e recuperação |
| 20 Memória | banco local de defeitos; futuro: deduplicação e regressão obrigatória |
| 21 PTSA | política JSON e controles ausentes; futuro: importar versão oficial e mapear item por item |
| 22 Evidências | relatórios JSON/HTML; futuro: anexos, hashes e trilha de proveniência |
| 23 Releases | gate local informativo; futuro: assinatura de aprovação, autorização e bloqueio CI |
| 24 Rollback | planejado: backup, restauração e comparação de estado |
| 25 Modo aula | textos explicativos e manual; futuro: exercícios guiados reproduzíveis |
| 26 Relatórios | exportação real; não emite certificado de conformidade |

## Segurança e arquitetura de execução
O importador atual não executa código do projeto, não usa rede e não altera os arquivos lidos. Não é isolamento contra alterações concorrentes maliciosas: usar cópia estável, sem links e sem segredos. Exclui diretórios de dependências/builds; arquivo acima de 32 MiB, links, erros de leitura e mais de 20 mil entradas deixam o inventário incompleto. Registrar exclusões e nunca comparar snapshot incompleto como prova de integridade. Arquivos analisados apenas por AST/JSON não foram funcionalmente testados. Relatórios podem conter nomes de arquivos/caminhos; manter privados. Limites de recursos do alvo e isolamento são requisitos futuros, não recursos atuais.

## Estratégia de testes
N1=10, N2=100, N3=1.000, N4=10.000, N5=100.000, N6=1.000.000; N7 personalizado; N8 contínuo. Contagem não representa cobertura. Autoteste atual aceita 1 a 1 milhão de casos, mas não tem cancelamento e usa apenas JSON. Medir proporção de requisitos testados, cobertura de ramos, mutação, flakiness, latência e falhas por classe. Diferenciar erro de infraestrutura de defeito do alvo. Jamais extrapolar resultado do protótipo para os demais programas.

## Integrações do ecossistema (planejadas)
- ORIGAMI: ausência de auto-interseção, espessura mínima, dobragem reversível quando aplicável; XODÓ/PLAYER/Studio Games: conectividade corporal, colisões, exportação e FPS; ARGOS: recepção de achados com evidência.
- MYSITE: menus mobile, login, navegação e viewport; ORFEU: pistas WAV independentes, duração e integridade; CIS: métricas antes/depois com referências e qualidade.
- Arquiteto Infinity: persistência de configurações com segredos redigidos, fallback, rodadas e latência; CAIN/MNEMOS: retenção, comparação com baselines, reprodutibilidade e deriva.
- OTA/OCROTA/VOTRA: profundidade/erro geométrico com ground truth; MRC: hipóteses reproduzíveis; ATLAS: restrições e solução factível; TÊMIS: exportação de achados; OBase: relatórios versionados.

## Roadmap com portas de aceite
1. Núcleo local: inventário, regressão, gate, CLI/GUI, SQLite, iconografia. Entregue parcialmente e testado em Linux.
2. Adaptadores pytest/Hypothesis, importação de resultados com schema, seleção de requisitos e rastreabilidade. Aceite: falhas semeadas detectadas e não executados corretamente marcados.
3. Pact/Schemathesis/RESTler e k6; ambiente descartável e quotas. Aceite: contrato quebrado, sequência defeituosa e SLO violado detectados.
4. Playwright/Robot/Windows: screenshots verdadeiros, validação de instalador em VM e atualização/rollback. Aceite: reinstalação e restauração verificadas.
5. Perfis 3D, áudio, IA e demais projetos; dados de referência reais. Aceite: testes por capacidade e regressões históricas.
6. PTSA original, proveniência, assinatura, gate de entrega e integração CI somente com autorização futura. Aceite: matriz requisito → teste → evidência → decisão; revisão humana.
7. Empacotamento Windows, instalador único, atualização segura e testes em ambiente limpo. Sem release ou publicação nesta etapa.
