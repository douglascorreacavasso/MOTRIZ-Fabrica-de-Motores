# MNEMOS 0.2 — plano mestre privado

## Objetivo e fronteiras
Motor local compartilhável que aprende, retém e atualiza modelos por tarefa. MRC identifica padrões e hipóteses; MNEMOS mantém o ciclo de aquisição, avaliação e consolidação. Studio é a interface de inspeção; SDK é a biblioteca incorporável. Nenhum repositório deve ser criado ou publicado sem autorização futura.

## Camadas
- Entrada: adaptadores por domínio, validação de esquema, procedência, consentimento, ID idempotente, partição cronológica e quarentena.
- Memória: experiências originais por programa, índice associativo, artefatos externos por hash, retenção configurável; SQLite inicial, DuckDB/Parquet opcional para análise, FAISS/Qdrant opcionais.
- Aprendizado: interface por backend (classificação, regressão, previsão temporal, recompensa, redes profundas); River prioritário; SGD de referência; trabalhadores neurais isolados.
- Retenção: amostras de replay com orçamento, EWC/LwF em redes compatíveis, histórico e testes de tarefas antigas, comparação com versões congeladas.
- Validação: fluxo predizer-observar-aprender, conjunto de retenção, recente e holdout selado independente; promoção somente após critérios por domínio; relatório por classe e subgrupo, incerteza e comparação com baseline.
- Governança: modelo candidato, revisão, promoção, rollback, auditoria, backup; autorização de transferência por origem/destino/esquema; revogação e exclusão planejadas; autenticação necessária antes de exposição em rede.
- Interface: Studio local, SDK Python e adaptadores IPC/HTTP somente após autenticação e revisão de ameaças. Nenhum envio externo padrão.

## Contratos e integração
Identidade: programa/tarefa/schema_id; cada experiência traz ID, características, rótulo, partição, origem, horário, autorização. Versões futuras: unidades, modalidades, versão semântica do esquema, licença, fonte, qualidade e consentimento. Fluxo: ingerir -> validar -> candidato -> medir retenção e aprendizado -> aprovar/rejeitar -> versionar -> distribuir -> observar.

Pilotos: MRC (pontuar reconhecimento), CAIN (novidade e resultados experimentais), PLAYER/Studio Games (qualidade e desempenho de materiais), OTA/OCROTA/VOTRA (erros de geometria/profundidade), XODÓ (movimento e estabilidade), ORFEU (métricas de áudio), ORIGAMI (validade geométrica), Infinity (latência e resultados de agentes). Cada domínio define seu próprio alvo e unidades; nenhum peso universal. Interfaces reais dos programas ainda não inspecionadas nem alteradas.

## Plano de rodadas com portas de aceite
| Rodada | Entrega | Critério |
|---|---|---|
| 1 | base, identidade e núcleo | testes de ingestão e persistência |
| 2 | snapshots, recuperação, autorização, monitoramento | testes locais, restauração e alerta controlado |
| 3 | River + baseline scikit-learn | instalar e executar em ambiente limpo; comparação prequential |
| 4 | esquemas e importação atômica | contratos, deduplicação semântica e quarentena |
| 5 | ADWIN e rótulos atrasados | atraso/falso alarme em fluxo sintético e real |
| 6 | memória vetorial e replay | recuperação validada, orçamento e retenção |
| 7 | Avalanche, Deep River | matriz de tarefas, forgetting/BWT, plasticidade |
| 8 | adaptadores de projetos | pilotos autorizados, teste de integração e não regressão |
| 9 | Studio completo | 20 bancadas, acessibilidade, telas reais, modo aula |
| 10 | segurança e privacidade | controle de acesso, revogação, exclusão, backups testados |
| 11 | escala | 10k/100k/1M eventos com tempos e memória, sem extrapolar |
| 12 | instalador Windows | máquina limpa, upgrade/rollback, assinatura quando disponível |
| 13 | documentação/PTSA | auditar protocolo completo, evidências, revisão de licenças |
| 14 | eventual publicação | somente autorização explícita do usuário |

## Métricas e critérios
Acurácia, balanced accuracy, macro F1, log loss, Brier, latência p50/p95, RAM/VRAM, throughput e consumo de disco. Para aprendizado neural: matriz de desempenho por tarefa, forgetting, backward/forward transfer; para deriva: precisão dos alertas, atraso e falsos positivos. Para avaliação definitiva, holdout independente e intervalos de incerteza. Os limiares do protótipo (70% mínimo, tolerâncias 5/2 pontos) são experimentais, não SLA. Reutilizar a mesma validação repetidamente pode induzir sobreajuste; ainda falta governança de holdout selado.

## Limitações atuais
Classificação binária numérica; sem aprendizado multimodal, neural, federado ou metaprendizado. River não instalado; seu caminho usa replay. O detector de duas janelas não é ADWIN nem comprova causa de drift. Busca exata não escalável; treinamento consulta histórico inteiro, embora atualize apenas eventos novos no SGD. A transferência copia eventos autorizados, não pesos e não comprova transferência positiva. A interface local não é a versão futurista final. Não há instalador compilado, atualização automática, auditoria integral PTSA ou integração real com outros programas. Orçamento alvo inicial 32 GB RAM/12 GB VRAM, ainda não medido nessa máquina.
