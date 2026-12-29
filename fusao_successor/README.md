# MOTRIZ Fusão successor — runtime modular candidato (0.5.1 proposta)

Este pacote não é instalador nem a versão oficial 0.5.1. A base funcional é o runtime público MOTRIZ 0.4.2 R24, commit 0229ca8; o antigo 0.5.1 continua overlay read-only, fixado em snapshot temporário, com apenas prova ECO. O novo loader usa perfil clone explicitamente marcado, o servidor e executor MOTRIZ nativos, biblioteca restrita de 23 versões aprovadas, catálogo de candidatos separado e importação opcional de metadados legados exclusivamente por whitelist de 20 slugs dentro do clone. Nenhum catálogo privado acompanha o pacote. Não promove automaticamente. Os endpoints POST desta bancada permitem somente rotas CAIN nativas em clone; outros fluxos mutáveis de produção ainda devem ser homologados. A interface web original é preservada; APIs /api/fusao/status e /api/fusao/catalog?slug=... expõem o índice restrito. Não há painel de UI dedicado a esse índice nesta versão modular.

## Prova de fixture e empacotamento

python fusao_successor/make_payload.py candidate_bundle monta apenas os 23 motores com provas candidatas e hashes. python fusao_successor/qa_driver.py fusao_successor/runtime.py qa-source.json reproduz importação aditiva 4→20 motores/4→27 versões, preservação de 4 ativos anteriores e histórico sintético, filtragem de metadados legados, replay zero, smoke HTTP native/CAIN status, execução isolada real JANUS, rollback sem alterações e bloqueios de colisão/clone sem marcador. CI Windows constrói EXE onedir isolado e repete prova pelo EXE. Smoke GUI WebView2 separado é tentado e o resultado explícito gravado; não considerar aprovação se falhar. Nenhum instalador oficial, release ou artefato privado é publicado; o arquivo CI é candidato de validação, não distribuição.

## CorelDRAW

As duas variantes CorelDRAW 0.1.1 foram validadas no EXE real instalado de MOTRIZ 0.4.2 em ambiente local autorizado, pelo executor sandboxed e host Python confiável com SHA: CDR+SVG e PNG 1280×768, 2/2, prova registrada no commit 0229ca8. O host COM não é empacotado separadamente no CI, nem sua saída privada ou o registro COM; o novo EXE precisa de homologação com o host autorizado antes de concluir paridade para CorelDRAW.

## Uso de laboratório

MOTRIZ-Fusao-Candidato.exe qa-seed --profile <nova-pasta-vazia> cria uma fixture sintética. prepare --profile <essa-pasta> importa 23 candidatas sem ativar; repetir é no-op. Opcionalmente --legacy-index <clone>/dados/legacy-catalog-index.sqlite lê metadados aprovados do índice em modo read-only; nenhuma cópia do índice vem neste pacote. selftest, gui-selftest, open, rollback sempre exigem perfil clone preparado; rollback nega mudança de banco ou arquivos adicionais após importação. O marcador é proteção operacional, não mecanismo de segurança contra usuário hostil; não criar marcador artificialmente numa instalação real. Em crash/interrupção durante importação, preservar staging e backup e revisar antes de repetir; não há journal distribuído para arquivos e SQLite. Não promove nem instala.

## Próxima etapa

Após CI e revisão dos hashes, testar o pacote num clone autorizado do registro canônico atual (não copiar bases privadas para CI), preservando 0.4.x para rollback e overlay original. Validar telas, fluxos completos, armazenamento persistente, competição de processos, importação aditiva atualizada, CorelDRAW, reparo/desinstalação e instalação incremental; somente então definir versão canônica única. Não declarar 0.5.1 completo a partir da fixture. Não reintroduzir projetos excluídos. Nunca apontar loader para bancos em uso ou forçar encerramento.
