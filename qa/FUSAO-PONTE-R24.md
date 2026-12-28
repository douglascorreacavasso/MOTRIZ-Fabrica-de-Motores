# MOTRIZ – ponte QA Fusão 0.5.1 com runtime 0.4.2 e CAIN R24

**Um único projeto canônico. Não é terceira distribuição ativa nem migração.** Base exata do PR2: ce08167bfb501ba52d95c1cf082f6e86cf2945c0. A Federação histórica 0.5.1, PR2, main, executáveis, perfis e processos ativos permanecem intocados. Esta branch candidata somente demonstra a visão e o contrato incremental descritos na consolidação neutra 023c5117318ebd38394ca8871e485e07f8074389.

## Contrato técnico e limites

- O servidor 0.4.2 usa o mesmo caminho normal quando não recebe argumento opcional. A ponte exige explicitamente um objeto FederacaoQA, criado em diretório temporário novo com marcador/token e raiz runtime/SQLite correspondente, antes de inicializar Criativo. Nenhum caminho de produção é aceito, nenhum snapshot histórico ou banco real é lido. Fixtures consistem em metadados sintéticos; no teste de geração somente duas fontes numéricas públicas fixadas por SHA (ECO e LIMIAR) e Banco sintético de duas linhas.
- Porta efêmera loopback. A visão QA Federação tem seleção de proveniência, consulta de contrato, rollback da seleção e controles R24, com rótulo sintético explícito. Selecionar legado altera **somente a visualização**, não muda runtime ou banco ativo. No legado, CAIN é bloqueado.
- O wrapper mantém whitelist fechada: GET visão/catálogo/status e, somente no runtime sintético, status CAIN e pacote verificado; POST seleção/reversão ou as duas rotas tipificadas CAIN gerar-r24/feedback-r24. Host exato, Origin exata, token QA e CSRF nativo para CAIN coexistem; limite e tipo de corpo, método e query verificados. Rotas desconhecidas, POST global, importações, ativação, provas/motores arbitrários e troca de runtime recusados. A própria validação tipificada/guard de recursos/executor/recibo do PR2 continua exatamente a mesma; somente as duas rotas autorizadas são encaminhadas.
- Experiências no ledger QA são somente schema neutro fechado de software benigno sintético: identidade, digests, métrica, rótulo e proveniência. Transações FULL, dedupe por conteúdo/identidade; conflitos preservam os dois registros, sem overwrite. Backup e restore em novos arquivos no próprio QA, comparação de conteúdo semântico/integridade/seleção. Nenhuma importação real, treinamento, fusão de pesos ou experiência copiada ao produto.
- Sem aplicativo novo ou comando de instalação. O harness CI usa o handler real com perfil e porta efêmeros; apenas o teste remoto executa geração numérica autêntica e faz mock da **medição de recursos**. Guard real nunca desativado no produto e teste local confirma recusa. Nenhuma leitura do catálogo do usuário, dados reais, código de outros domínios, uso de porta existente ou motores arbitrários.

## QA

Local: 3/3 grupos leves aprovados (novo perfil/marker, idempotência de importação neutra, conflito, reabertura, restore idêntico, whitelist HTTP real, origem/tokens, seleção/rollback, legados e guard bloqueados), aproximadamente 0,76 s. 4º grupo (geração e feedback reais pelo handler) reservado à CI; nenhuma geração pesada ou build local. Os perfis QA foram descartáveis e o runtime nativo de teste não importou catálogo/pesos reais.

CI dedicada com checkout esparso de código, UI da ponte e duas fontes públicas numéricas pinadas; não usa sementes, arquivos de dados ou pipeline de distribuição. O teste remoto verifica geração R24, oráculo/contract executor, pacote, feedback único, MLP cold-start e ausência de mutações do catálogo/ledger anfitrião. Não se trata de homologação visual da janela instalada, migração de experiências reais, prova de criatividade geral ou treinamento de rede.

## Próximo gate

A ponte só demonstra viabilidade de coexistir com o contrato funcional 0.4.2 em fixture. Para sucessor único real ainda é necessário avaliar paridade visual/rotas permitidas, proprietário do perfil e fechamento normal do processo ativo, backups SQLite consistentes/replay/restore, reconciliar deltas 0.4.2 versus fontes históricas, adapter de experiência compatível sem reprocessamento, homologação da instalação e autorização específica de troca de entrada. Preservar PR2 e 0.5.1; sem direcionar atalho ou criar segunda fábrica.



## Recibo de CI concluída

Commit de código `19b308819ae18878136c80730bd4bbfe90bd9eb6`, [run 52333763365](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores/actions/runs/52333763365), job 161859208695: SUCCESS, quatro grupos de teste em 2,730 s. Log FUSION-CI-NATIVE: dois candidatos, 24/24 verificações pelo executor nativo, pacote e feedback únicos, catálogo/grafo/provas/treinos do host sintético invariáveis, ledger federado sintético invariável. Dois recibos de validade, um ciclo, MLP cold-start, score desativado até aceitação independente. A prova usa medição de recursos simulada **somente no teste CI**, e recusa do guard foi testada separadamente. Nenhum resultado comprova migração de experiências reais, instalação ou janela nativa 0.5.1; esses gates permanecem pendentes.
