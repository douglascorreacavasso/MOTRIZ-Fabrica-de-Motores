# CERBERUS 0.2 — seleção tecnológica e plano de mesclagem
17/12/2026 • proposta para aprovação • nenhuma publicação ou criação de repositório.

## Base visual e arquitetura
**ReportPortal/service-ui** é a referência principal de organização: dashboards, lançamentos, resultados e investigação. Licença Apache-2.0 indicada pelo repositório. **Allure 3** é referência para hierarquia e visualização de resultados; **Kiwi TCMS** para planos e casos; **k6 Studio** para construtor de testes. O Testkube é referência para separar o executor do painel, mas o dashboard atual é comercial e não deve ser presumido aberto. Não copiar marcas, fontes, assets ou código sem revisar a licença e avisos da versão escolhida. Nesta versão, a interface é código original, com mimetismo funcional de padrões gerais, não um fork nem reprodução pixel a pixel. Nenhum código upstream foi baixado ou incorporado. O núcleo Python 0.1 permanece intacto. A nova interface usa HTML/CSS/JS sem CDN, servida pelo processo Python restrito a loopback e protegido por token de sessão; a antiga GUI Tk e CLI permanecem. O navegador local é provisório; empacotamento desktop futuro com WebView2/pywebview ou equivalente, condicionado a testes Windows.

## GitHub — lista de componentes
P1 = primeira integração; P2 = segunda onda; P3 = laboratório especializado. **V** = página primária ou documentação diretamente encontrada nesta rodada; **C** = candidato de catálogo (não auditado individualmente nesta rodada). O estado não significa teste, instalação ou licença aprovada. Todas as integrações externas são propostas, exceto pytest e Playwright usados na validação de desenvolvimento; nenhum motor externo foi embarcado.

| Componente / repositório | Módulo e uso | Forma proposta | Prioridade / verificação |
|---|---|---|---|
| [ReportPortal UI](https://github.com/reportportal/service-ui) | Painel, resultados, triagem | referência visual; futura extração seletiva Apache-2.0 | P1 V |
| [ReportPortal](https://github.com/reportportal/reportportal) | Launches, qualidade e histórico | adaptador opcional; evitar stack de microsserviços obrigatório | P2 V |
| [Allure 3](https://github.com/allure-framework/allure3) | Relatórios e agrupamento | importar/exportar resultados localmente | P1 V |
| [Kiwi TCMS](https://github.com/kiwitcms/kiwitcms) | Planos, casos e rastreabilidade | referência; serviço separado se adotado (GPL-2.0 indicado) | P2 V |
| [k6 Studio](https://github.com/grafana/k6-studio) | Editor visual de testes | referência de UX, não empacotar sem revisão | P1 V |
| [Testkube](https://github.com/kubeshop/testkube) | Orquestração de executores | runner opcional; dashboard comercial excluído | P3 V (docs) |
| [Hypothesis](https://github.com/HypothesisWorks/hypothesis) | Propriedades e sequências de estados | biblioteca Python | P1 V |
| [pytest](https://github.com/pytest-dev/pytest) | Execução funcional e JUnit | processo isolado; usado nos testes próprios | P1 V |
| [pytest-cov](https://github.com/pytest-dev/pytest-cov) | Cobertura de suítes | plugin no worker Python | P1 V |
| [coverage.py](https://github.com/coveragepy/coveragepy) | Linhas/ramos | importar JSON/XML | P1 V |
| [mutmut](https://github.com/boxed/mutmut) | Teste de mutação | CLI em worker | P2 C |
| [Robot Framework](https://github.com/robotframework/robotframework) | Aceitação e modo aula | executor e XML | P1 C |
| [RESTler](https://github.com/microsoft/restler-fuzzer) | API com estado | worker isolado e autorizado | P2 V |
| [Schemathesis](https://github.com/schemathesis/schemathesis) | Teste por contrato OpenAPI | CLI/pytest, versão Python compatível | P1 V |
| [Pact Python](https://github.com/pact-foundation/pact-python) | Contratos de integração | biblioteca/worker | P1 C |
| [Hurl](https://github.com/Orange-OpenSource/hurl) | Cenários HTTP determinísticos | CLI | P2 C |
| [Testcontainers Python](https://github.com/testcontainers/testcontainers-python) | Serviços descartáveis | worker em host compatível | P2 C |
| [Playwright Python](https://github.com/microsoft/playwright-python) | UI web e screenshots | worker com browsers; usado no teste próprio | P1 V |
| [pywinauto](https://github.com/pywinauto/pywinauto) | UI Windows | worker Windows | P1 V |
| [Appium](https://github.com/appium/appium) | UI móvel | serviço/driver por plataforma | P2 C |
| [axe-core](https://github.com/dequelabs/axe-core) | Acessibilidade web | biblioteca JS no worker | P2 C |
| [reg-suit](https://github.com/reg-viz/reg-suit) | Snapshots visuais | CLI e relatório de diferenças | P1 V |
| [pixelmatch](https://github.com/mapbox/pixelmatch) | Comparação perceptual | biblioteca JS; substituir/complementar comparação exata | P1 V |
| [k6](https://github.com/grafana/k6) | Carga e thresholds | processo limitado | P1 V |
| [Locust](https://github.com/locustio/locust) | Carga parametrizada Python | alternativa ao k6 | P2 V |
| [OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector) | Métricas e traces | serviço local opcional | P2 C |
| [psutil](https://github.com/giampaolo/psutil) | Recursos e duração | biblioteca worker | P1 C |
| [Atheris](https://github.com/google/atheris) | Fuzzing Python | worker de laboratório | P3 V |
| [AFL++](https://github.com/AFLplusplus/AFLplusplus) | Testes de código nativo instrumentado | worker Linux isolado | P3 C |
| [OSV-Scanner](https://github.com/google/osv-scanner) | Auditoria de dependências | CLI; cache e base atualizada | P2 V |
| [Trivy](https://github.com/aquasecurity/trivy) | Auditoria de artefatos | CLI; não duplicar SBOM sem necessidade | P2 V |
| [Syft](https://github.com/anchore/syft) | Inventário SBOM | CLI, CycloneDX | P1 V |
| [OWASP ZAP](https://github.com/zaproxy/zaproxy) | Verificação defensiva web | worker autorizado, isolado | P3 C |
| [Tree-sitter](https://github.com/tree-sitter/tree-sitter) | Anatomia multi-linguagem | biblioteca e gramáticas | P2 V |
| [os-autoinst](https://github.com/os-autoinst/os-autoinst) | Teste de SO e instalação | worker VM, openQA | P2 V |
| [trimesh](https://github.com/mikedh/trimesh) | Malhas, conexões, dimensões | biblioteca Python | P2 C |
| [Open3D](https://github.com/isl-org/Open3D) | Nuvens de pontos, geometria | worker separado | P2 C |
| [promptfoo](https://github.com/promptfoo/promptfoo) | Avaliação de modelos | executor local; sem enviar dados por padrão | P2 V |
| [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | Benchmarks reproduzíveis | worker GPU opcional | P3 V |
| [DeepEval](https://github.com/confident-ai/deepeval) | Avaliação de respostas | worker opcional, registrar juiz/modelo | P3 C |
| [TLA+](https://github.com/tlaplus/tlaplus) | Verificação formal de estados | TLC separado | P3 C |
| [SLSA](https://github.com/slsa-framework/slsa) | Proveniência de build | formato/validação, não certificação | P2 C |

## Fora do GitHub — fontes independentes
| Projeto / fonte oficial | Uso | Decisão |
|---|---|---|
| [QEMU / GitLab](https://www.qemu.org/download/) | VMs descartáveis e snapshots | P1 para execução isolada futura; confirmar imagem/licença SO |
| [KDiff3 / KDE Invent](https://invent.kde.org/sdk/kdiff3) | Comparação de diretórios e textos | P2, referência e CLI onde suportado |
| [diffoscope / Debian Salsa](https://diffoscope.org/) | Diferença estrutural de pacotes, arquivos e binários | P1, processo externo, limites de tempo/tamanho |
| [Valgrind / Sourceware](https://valgrind.org/downloads/repository.html) | Memória e perfil de código nativo | P3 Linux, GPLv3; não presumir suporte Windows |
| [Apache JMeter / Apache](https://jmeter.apache.org/) | Carga e protocolos adicionais | P2, alternativa Java; também tem espelho GitHub |
| [Eclipse SWTBot / Eclipse](https://projects.eclipse.org/projects/technology.swtbot) | Testes Java SWT | P3, somente alvos SWT; também tem GitHub |
| [Windows Sandbox / Microsoft Learn](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file) | Instalação e execução descartável | P1, recurso proprietário do SO; rede desabilitada e pastas somente leitura quando viável |
| [openQA](https://open.qa/docs/) | Automação de instalação com vídeos e logs | P2, fonte oficial independente; código GitHub |
| [NIST SSDF](https://csrc.nist.gov/projects/ssdf) | Critérios de desenvolvimento seguro | Referência de governança, não motor |
| [LLVM libFuzzer](https://llvm.org/docs/LibFuzzer.html) | Fuzzing instrumentado | P3, documentação oficial independente; código também GitHub |
| [Blender](https://projects.blender.org/blender/blender) | Validação 3D headless via scripts | P2 candidato; GPL e dependências a revisar |
| [FFmpeg](https://ffmpeg.org/download.html) | Validação de áudio/vídeo e streams | P2 candidato; LGPL/GPL conforme build |
| [SQLite](https://sqlite.org/) | Histórico local | já utilizado via Python; fonte oficial independente |

## Composição em um único produto
Interface própria → catálogo/planejador → contrato de adaptadores → worker isolado por ferramenta → normalização → evidências → gate PTSA → SQLite + arquivos. Uma interface e um instalador futuro, mas não uma colagem monolítica de todos os códigos. Cada adaptador declara plataforma, versão fixada, licença, entradas permitidas, formato de saída, timeout, recursos e escopo autorizado; não executar comandos arbitrários do usuário. Priorizar importação de resultados JUnit/JSON, depois execução isolada com versões fixadas, depois cross-checks. Usar dependências como bibliotecas apenas quando compatíveis; CLI ou serviço separado para grandes stacks e licenças específicas. Isolamento por processo não é licença para redistribuir nem fronteira de segurança suficiente. Registrar NOTICE, SBOM, hashes e proveniência antes de qualquer release.

| Cruzamento | Entrega comprovável |
|---|---|
| pytest + Hypothesis + coverage + mutmut | falhas mínimas reproduzíveis, cobertura, mutantes sobreviventes |
| Pact + Schemathesis + RESTler | contratos, casos derivados e sequências; somente alvo autorizado descartável |
| Playwright + pywinauto + Robot + axe | roteiro, traces, screenshots, acessibilidade e resultado JUnit |
| pixelmatch + reg-suit + OTA/OCROTA (contrato futuro) | diffs exatos/perceptuais, máscara de regiões e aprovação visual humana |
| k6/Locust + OpenTelemetry + psutil | latência p95, erro, uso de recursos e limites |
| QEMU/Windows Sandbox + openQA + diffoscope | instalação limpa, upgrade e rollback verificáveis |
| trimesh + Open3D + Blender + VOTRA (contrato futuro) | conectividade, escala, colisão com motor adequado e métricas geométricas |
| promptfoo + lm-eval + MNEMOS (contrato futuro) | avaliação versionada, retenção, regressão; modelo/seed e dados de avaliação registrados |
| Syft + OSV + Trivy + SLSA | SBOM, vulnerabilidades e proveniência, sem substituir teste funcional |

## Fases e critérios de aceite
1. Aprovar identidade e 26 bancadas; preservar interface 0.1, fontes e capturas. 2. Padronizar resultado de adaptador e integrar pytest/Hypothesis, JUnit, Playwright e comparação de versões; fixtures positivas e negativas. 3. Implementar Windows isolado, testes de instalação e atualização; build reproduzível e rollback. 4. Integrar API, carga e telemetria sob orçamento e autorização. 5. Laboratórios 3D/IA/mídia com adaptadores por programa e datasets conhecidos. 6. PTSA original: importar versão integral, mapear requisitos e exigir evidências. Sem release aprovado até executar todos os controles obrigatórios. Testar com regressões deliberadas, falhas de timeout, falta de ferramenta, evidências incompletas; impedir resultados falsamente positivos. Definir limite de paralelismo inicial (2 CPU workers, 1 GPU, sujeito a medição) e nunca iniciar cargas externas sem autorização.

## Limitações específicas 0.2
- 26 telas navegáveis e formulários específicos. 10 são planejamento sem executor especializado (08, 09, 10, 11, 12, 14, 17, 18, 19, 24). 2 importam JUnit não verificado; 1 compara PNGs localmente. Demais acionam operações estáticas, histórico, defeitos ou autoteste JSON, não suítes completas do alvo.
- Teste visual realizado em Chromium Linux por harness com transporte de teste (localhost direto bloqueado pelo navegador do ambiente); Python acessou o backend HTTP local real. Não representa teste end-to-end de abertura padrão no Windows. CSP e integração no navegador normal ainda precisam de validação completa.
- Planos são persistidos no diretório local de dados; JUnit e comparação visual podem ser exportados manualmente. Não há rastreabilidade criptográfica completa de evidência externa. Não há instalador compilado; não houve fork, mesclagem upstream ou instalação de todos os motores. Política PTSA integral ainda não fornecida.
