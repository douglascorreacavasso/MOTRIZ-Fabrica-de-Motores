# Pesquisa técnica e matriz de seleção
Data de referência: 17/12/2026. A seleção separa arquitetura proposta de dependência efetivamente instalada. Nenhuma biblioteca de terceiros foi copiada para o pacote. Verificar versões, licenças, dependências transitivas e condições de redistribuição antes de empacotar.

| Tecnologia / fonte primária | Papel | Decisão / estágio |
|---|---|---|
| [Hypothesis](https://hypothesis.readthedocs.io/en/latest/stateful.html) | propriedades, máquinas de estado, minimização | teste opcional escrito; não executado neste ambiente |
| [RESTler / Microsoft Research](https://www.microsoft.com/en-us/research/publication/rest-ler-automatic-intelligent-rest-api-fuzzing/) | sequência de operações REST dependentes | adaptador futuro em ambiente descartável |
| [Schemathesis](https://schemathesis.readthedocs.io/en/stable/) | validação derivada de contratos OpenAPI e outros esquemas compatíveis | prioridade 1; complementar ao RESTler, não duplicar geração de casos sem necessidade |
| [Pact](https://docs.pact.io/) | contrato consumidor/provedor | prioridade 1 para integrações entre programas |
| [pytest](https://docs.pytest.org/) | executor de testes | utilizado para autotestes; adaptador de projeto futuro |
| [coverage.py](https://coverage.readthedocs.io/en/latest/) | cobertura de linhas e ramos | ferramenta de medição; não prova correção |
| [Robot Framework](https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide) | testes de aceitação legíveis | prioridade 2; modo aula e cenários reutilizáveis |
| [Playwright](https://playwright.dev/python/docs/trace-viewer) | web, traces, screenshots | prioridade 1 para MYSITE e interfaces web |
| [pywinauto](https://pywinauto.readthedocs.io/) | interface Windows | candidato: validação em máquina Windows |
| [Appium](https://appium.io/docs/en/latest/) | dispositivos e drivers suportados | candidato: compatibilidade mobile, sem prometer suporte universal |
| [k6](https://grafana.com/docs/k6/latest/using-k6/thresholds/) | carga com limiares | prioridade 1; execução local controlada |
| [Locust](https://docs.locust.io/) | carga com cenários Python | candidato alternativo ao k6 |
| [LLVM libFuzzer](https://llvm.org/docs/LibFuzzer.html) | fuzzing de código nativo guiado por cobertura | candidato para alvos compilados instrumentados |
| [AFL++](https://aflplus.plus/) / Atheris | fuzzing nativo/Python | candidatos para laboratório isolado |
| [mutmut](https://mutmut.readthedocs.io/) | mutação para verificar sensibilidade dos testes | candidato; medir mutantes sobreviventes |
| [OpenTelemetry](https://opentelemetry.io/docs/) | traces, métricas e logs | prioridade 1; exportador local e redação de segredos |
| [OWASP ZAP](https://www.zaproxy.org/docs/automate/automation-framework/) | segurança web autorizada | candidato; sem execução nesta versão |
| [Windows Sandbox](https://learn.microsoft.com/windows/security/threat-protection/windows-sandbox/windows-sandbox-overview) | ambiente Windows descartável | prioridade 1; disponibilidade por edição e configuração |
| Docker / máquinas virtuais | isolamento por plataforma | candidato; contêiner não substitui VM em código hostil |
| [NIST SSDF](https://csrc.nist.gov/projects/ssdf) | referência de práticas de desenvolvimento seguro | mapeamento orientativo, não certificação e não substitui PTSA |
| [TLA+ / TLC](https://docs.tlapl.us/) | model checking de protocolos e transições | candidato para agentes e concorrência |
| CycloneDX / SLSA | inventário de dependências e proveniência | candidatos; exigir formatos verificáveis |
| SQLite / hashlib / ast / json / Tk | memória, hashes, sintaxe, interface | implementados no núcleo usando biblioteca padrão |

Fontes efetivamente consultadas nesta pesquisa: documentação Hypothesis, Microsoft Research RESTler, Schemathesis, Grafana k6, coverage.py, Microsoft Learn Windows Sandbox, OWASP ZAP, Pact, Robot Framework, Playwright, OpenTelemetry, NIST SSDF, LLVM e TLA+ Wiki. Os demais links são referências candidatas, não validação prática. Não presumir compatibilidade entre versões. Nenhum serviço de terceiros foi acionado pelo aplicativo.

## Cruzamento de tecnologias
- API: Pact (expectativas) → Schemathesis (casos derivados do esquema) → RESTler (sequências com estado) → k6 (limites sob carga). Cada etapa usa dados descartáveis e evidências separadas.
- Qualidade de testes: pytest → coverage.py → Hypothesis → mutmut. Cobertura alta sem detecção de mutantes não é evidência suficiente.
- Interface: Robot Framework organiza aceitação; Playwright executa web; pywinauto executa desktop Windows; Appium somente quando houver driver adequado. Guardar prints reais e traces, nunca imagens sintéticas como prova.
- Entrega: NIST SSDF orienta segurança de cadeia de desenvolvimento; PTSA define os requisitos internos; Sandbox/VM reproduz instalação limpa; hashes e proveniência registram candidato; gate bloqueia ausência de prova.
- Desempenho: OpenTelemetry correlaciona sinais de execução; k6 ou Locust gera carga autorizada. Diferenciar latência do executor e do alvo.
