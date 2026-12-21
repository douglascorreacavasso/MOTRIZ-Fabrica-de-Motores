# HEUREKA V1.0.0 — Manual de utilização
**Idealização e autoria do projeto:** Douglas Corrêa Cavasso.  
**Contato técnico:** [Issues do repositório HEUREKA](https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/issues). Nenhum e-mail pessoal foi presumido.

## Objetivo
Laboratório local de investigação científica assistida. O programa reúne observações, hipóteses, experiências, refutação, incerteza, reprodução, literatura e evidências. Ajuste estatístico, associação, simulação ou ausência de referências similares não comprovam causalidade, novidade ou uma descoberta científica universal.

## Instalação
- Windows x64: execute o `Instalar_Windows.exe` da release verificada. Confira SHA-256 em `release-manifest.json`. Siga o assistente, que instala HEUREKA.exe e um atalho. O Python científico privado acompanha o instalador; não substitui o Python do sistema.
- Linux x64: extraia `HEUREKA-linux-candidate.tar.gz` e execute `HEUREKA/HEUREKA`. O pacote Linux usa o motor NumPy offline; para motores nativos em Linux, modo fonte com dependências opcionais.
- PySR pode baixar/inicializar Julia e dependências na primeira seleção explícita de modo nativo/auto. PySINDy e DoWhy utilizam o ambiente científico privado Windows. O modo offline não requer inicializar Julia. Não houve homologação macOS, celular ou GPU.
- O aplicativo serve sua interface no navegador local em 127.0.0.1, com porta escolhida dinamicamente e token. Não é um serviço público. Feche o console/processo HEUREKA para encerrar o servidor.

## Primeiro experimento
1. Inicie HEUREKA. O exemplo inicial é sintético e identificado como tal. Para dados próprios use Importar CSV com dois campos numéricos `x,y`; revise o número de observações.
2. Escolha Matemática. Offline NumPy é regressão polinomial delimitada, não busca simbólica irrestrita. Em Nativo estrito a operação exige o motor científico original; Auto permite fallback identificado.
3. Execute análise. O resultado mostra motor, métricas e limitações. O gráfico de previsão usa teste reservado, quando aplicável.
4. Em Hipóteses → Priorizar perguntas, revise as propostas; em Experimentos → Otimizar experimento, confirme candidatos dentro do domínio observado.
5. Em Refutação → Buscar contraexemplos, defina tolerância antes de observar o teste. Em Reprodução, cole o ID da execução elegível offline; reprodução interna não substitui replicação independente.
6. Use Exportar JSON para um arquivo local com os registros mais recentes. O limite atual da exportação na interface é 50 registros, e a busca lexical examina até 500 evidências recentes.

## Novas operações da V1
- **Temporal:** série regularmente espaçada com ao menos 80 valores; erro de previsão de um passo em teste cronológico, utilizando passado observado.
- **Contrafactuais:** confirme DAG, ausência de confundidores não medidos, SCM linear aditivo e invariância do erro individual antes da operação. O resultado é condicional a essas hipóteses.
- **Inteligência:** aprendizagem cumulativa compara família linear fixa treinada em lotes adicionais, mantendo o conjunto final separado. Não alimenta o treino com o teste.
- **Biblioteca Científica:** consulta Crossref apenas após preencher query e allow_network=true e confirmar envio. Apenas o texto de consulta sai do computador. Use o ID do resultado para triagem de novidade. O estado sempre distingue triagem de comprovação; DOI e título são metadados, não artigos integralmente revisados.
- **Central:** fila offline pré-autorizada de até oito tarefas permitidas; interrompe em falha, sem recursão/rede ou código arbitrário.
- **Grafo:** memória lexical sobre registros; **Integrações:** exportação/importação por contrato `heureka.exchange/1` (ver EXCHANGE.md); **Metacognição:** revisões e integridade SHA-256. O contrato não prova identidade do emissor nem certificação dos programas vizinhos.
- **Modo aula:** botão independente na barra superior abre exercício didático de recuperação de relações. Não é a tela inicial nem certifica aprendizagem formal.

## Atualizações, backup e rollback
Abra Atualizações → Verificar agora. A verificação automática ao iniciar é opt-in e sua preferência é local. Se existir release estável mais nova com asset Windows e SHA-256 oficial válido, confirme Preparar atualização. O programa baixa o EXE, confere tamanho e hash, cria snapshot SQLite e informa caminho. Feche HEUREKA e execute manualmente o instalador preparado. Não ocorre execução remota/silenciosa. Caso o GitHub, digest ou rede esteja indisponível, nenhum instalador é executado e a versão atual permanece utilizável.

Banco Windows: `%LOCALAPPDATA%\HEUREKA\heureka.sqlite` (ou caminho explícito --db). No Linux o padrão do launcher é `~/.local/share/HEUREKA/heureka.sqlite`.
Comandos de manutenção, em terminal no diretório do executável (substitua HEUREKA pelo nome HEUREKA.exe no Windows):
- `HEUREKA --self-test --db teste.sqlite` — autocheck, arquivo de teste separado.
- `HEUREKA --backup backup.sqlite --db caminho.sqlite` — snapshot íntegro; destino deve ser novo.
- `HEUREKA --restore-copy backup.sqlite recuperado.sqlite SHA256` — restaura em novo arquivo, não sobrescreve banco ativo.
- `HEUREKA --verify-update Instalar_Windows.exe SHA256` — verifica integridade, não assinatura.
- `HEUREKA --stage-update Instalar_Windows.exe SHA256 novo-diretorio --db caminho.sqlite` — cria cópia verificada e snapshot.
- `HEUREKA --check-channel` — consulta oficial com rede.
- `HEUREKA --native-status` e `HEUREKA --native-self-test` — diagnósticos privados Windows. PySR pode demorar vários minutos na primeira inicialização.
Rollback: feche o programa; preserve os arquivos e o snapshot; desinstale o binário atual, instale a versão anterior aprovada e abra um banco compatível; se necessário, restaure o snapshot em novo caminho e use --db. As regressões automatizadas verificam upgrade/reinstalação/desinstalação/rollback e preservação SHA-256; não garantem dados de cenários futuros não testados.

## Evidência e limitações
Veja MATRIZ-V1.md, RODADA-10.md e os logs. A V1 entrega operações delimitadas nos 28 motores e 24 bancadas. Não apresenta autenticação de autoria, assinatura digital do instalador, certificação científica independente, homologação manual em PC externo, nem integração operacional certificada dos emissores externos. Os arquivos de dependências e inventário de terceiros são preservados no runtime; uma auditoria jurídica integral de licenças permanece fora da homologação automatizada.


## Encerramento comprovado — V1.0.0
Release estável oficial: https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/releases/tag/v1.0.0. Código validado: `e3f88d58dd71a327d5a4c37536f1d9b130bcdc60`. Nenhum código de produção alterado no registro final.
- CI testes [50723449542](https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/actions/runs/50723449542): Science 67/67, Core Windows e Linux 64 aprovados e 3 skips esperados em cada; esses três casos nativos aprovados em Science.
- CI GUI [50723449544](https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/actions/runs/50723449544): Chromium aprovado, 24 bancadas exercitadas, 39 capturas reais; inclui operações avançadas e atualização.
- CI distribuição [50723449556](https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/actions/runs/50723449556): Windows, Linux e publicação aprovados. Upgrade de V0.8, backup, teste do executável instalado, reinstalação, desinstalação e rollback preservando hash do SQLite. Linux x64 offline validado.
- Windows instalado: PySR 2.7.3 RMSE 0, PySINDy 2.1.0 RMSE 5,49228e-6, DoWhy 0.14 efeito 3,0403132151 (verdade sintética 3). Evidência no asset native-science-test.json. Resultados delimitados em referências sintéticas.
- Canal real: V1 reconhecida como atualizada; versão anterior simulada 0.9.0 encontrou V1. Download do EXE oficial conferido por SHA-256, snapshot SQLite de teste criado; nenhuma execução do EXE no ambiente Linux. Instalação validada em CI Windows separadamente.
- Windows: 184198718 bytes, SHA-256 `957a8d87386dc3d188744c5412ccb97502b8713054c6383c457ad4e08e1fbbdb`.
- Linux: 40684656 bytes, SHA-256 `0e81a1cd98a8f6bddcb3106c3b01832d13d01f7f7579e447e867b290dcdf1805`.
- Encerramento do escopo operacional V1: 24 bancadas e 28 operações motoras delimitadas; não equivale à autonomia científica ilimitada. Não homologados: PC independente/manual, macOS, GPU, certificação científica externa, assinatura digital e integração efetiva dos programas vizinhos. Auditoria jurídica de distribuição não concluída. Nenhuma rodada adicional obrigatória para o escopo V1.
