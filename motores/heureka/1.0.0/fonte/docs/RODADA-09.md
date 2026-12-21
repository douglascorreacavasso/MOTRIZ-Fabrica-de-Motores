# R09 — métodos científicos adicionais e intercâmbio
Versão candidata 0.8.0-alpha.2; preservar versões anteriores.

## Operações
| Bancada | Operação | Contrato e limitação |
|---|---|---|
| Hipóteses | Priorizar perguntas | Lacunas mensuráveis, heurística de extrapolação, dispersão residual e diversidade de amostra; não novidade. |
| Experimentos | Otimização | Ajuste quadrático no treino, previsão em candidatos dentro do domínio observado, RMSE reservado; ótimo previsto precisa confirmação. |
| Estatística | Incerteza | Bootstrap percentil da média, seed, orçamento computacional, hipótese IID explícita; não usar automaticamente em séries. |
| Refutação | Contraexemplos | Erros fora da tolerância registrada em dados reservados independentes do ajuste; não refutação universal. |
| Integrações | Exportar/importar pacote | Intercâmbio JSON versionado e verificado por SHA-256, sem acesso a outros bancos. A origem é autodeclarada e evidência importada não é validada. |

Estas operações são complementares às anteriores nas mesmas 24 bancadas, não quatro novos softwares especializados independentes. Selecionar operação na bancada; o campo JSON permite editar parâmetros. As operações de referência podem ser reproduzidas na bancada 13 (Reprodução). O contrato externo é documentado em EXCHANGE.md; conectores parceiros ainda não foram certificados.

## Evidência
54/57 testes locais aprovados, 3 nativos opt-in separados, 0 falhas. Os três nativos foram executados separadamente no protocolo R08. O navegador local não pôde iniciar: o binário Chromium não está completo e o download do Playwright foi bloqueado. Uma CI própria de navegador realiza regressão das 24 operações, testes das quatro novas operações e intercâmbio, guardando capturas reais.

## Correção de interoperabilidade
CI Chromium 50719703823: 24/24 anteriores e quatro novas operações executadas; importação de pacote falhou porque o navegador normalizou números do payload e alterou a representação usada pelo hash. O formato candidato foi corrigido para payload_json canônico opaco (preserva 1.0 e inteiros maiores que 2^53). Acrescentado teste de roundtrip JSON/JavaScript; repetir a CI GUI antes da aprovação final.

## Confirmação R09B — 0.8.0-alpha.3 (21/12/2026)
Repetição local completa 58/58 (3 motores nativos reais, sem skips). Regressão de navegador GitHub Actions 50720006444 aprovada: 24/24 operações originais, quatro novas operações, exportação e importação do pacote corrigido. 29 capturas reais arquivadas em artefato 17403048967, SHA-256 5608669c22a9ca616652360298c107ff65ae412048e130eeccfc372718fd3cab. A captura de otimização foi inspecionada; o resultado computacional e o gráfico estão legíveis. O arquivo de evidências está salvo separadamente. Links: https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/actions/runs/50720006444 e https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/actions/runs/50720006444/artifacts/17403048967 .

### Benchmark adicional (reproduzível)
`PYTHONPATH=. python examples/benchmark_r09.py`
- Otimização: 120 ajustes sintéticos (30 seeds × 4 níveis de ruído). Com desvio 1, perda verdadeira média 0,03192 contra 0,3025 de candidato central fixo; sem ruído, perda numérica desprezível. É uma família quadrática corretamente especificada e um domínio finito, não otimizador universal.
- Incerteza: em 100 amostras independentes simuladas de tamanho 100, 92/100 intervalos percentis nominalmente 95% contiveram a média verdadeira 5. Isso mostra variação e não comprova cobertura nominal universal.
- Série histórica de manchas solares 1700–2008: pergunta de extrapolação recebeu prioridade 1,0; em 78 anos reservados, 16 observações ultrapassaram a tolerância 67,77 derivada apenas do treino. Refuta a tolerância do ajuste linear limitado, não uma teoria solar. Não foi aplicado bootstrap IID à série temporal.
Resultados completos: docs/logs/R09-benchmark.json.

Pacote Linux x64 offline V0.8.0-alpha.3, CI 50720006582, artefato 17403543786, tar.gz 40.654.216 bytes, SHA-256 95cb5b2dd93a77615a4384658c00d1dc457c70e1e66739eb3ad23017f1205346. Baixado, extraído e autocheck local aprovado (NumPy). Instalador Windows do mesmo código ainda em validação. CI de Core Linux/Windows e Science R09B 50720006587: 3/3 jobs aprovados.
Matriz auditável dos 28 motores: [MATRIZ-28-MOTORES.md](MATRIZ-28-MOTORES.md).
