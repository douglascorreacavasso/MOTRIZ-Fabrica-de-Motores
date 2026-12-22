# MOTRIZ Studio Federação 0.5.1-candidato
Sobreposição candidata para a interface 0.5.0 teste-2 com catálogo federado de
perfis preservados. Este diretório não inclui a distribuição 0.5.0, perfis,
bancos, pesos, executáveis, logs privados ou código de terceiros.

A bancada local exige os snapshots validados e arquivos preservados em
Documents/GitHub/MOTRIZ-fusao-staging-20261222, que ficam fora do Git.
A instalação não agrega nem grava os perfis antigos. Runtime separado;
as ações legadas de mutação são bloqueadas no overlay por desenho.
O catálogo oferece proveniência por versão, seleção explícita e reversão
de seleção. A única execução pelo painel é a fixture ECO com código fixado.
'Prova do motor' aqui não significa que todos os catálogos são executáveis.

Validação local: execute reconcile.py e federar.py no staging com snapshots,
depois prove_host.py em uma cópia autorizada teste-2 e web com o painel.
O launcher windowed utiliza pywebview e permite --selftest em loopback sem
abrir janela. Os hashes da seleção/execução são verificados. A fonte de
0.5.0 continua externa, em caminho local autorizado; não redistribua sem
revisar proveniência/licenças. studio.iss tem AppId/pasta únicos por usuário.

Rollback: selecione Reverter no painel ou use runtime.py rollback. Desinstalar
o candidato afeta somente a pasta do candidato; os bancos originais e o
staging são mantidos. Não rode instalações paralelas disputando a mesma porta;
o launcher seleciona uma efêmera em loopback.
