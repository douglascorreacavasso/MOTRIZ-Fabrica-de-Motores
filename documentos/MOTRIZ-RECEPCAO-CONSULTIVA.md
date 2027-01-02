# MOTRIZ — Recepção consultiva de evidências

Candidato somente para PLAYER, ROBOFICINA e BIM. Utiliza o servidor local nativo do MOTRIZ e o mesmo Banco SQLite, com tabela aditiva review_evidence. Sem novo serviço, nenhum motor ou código de terceiros. Não lê arquivos, não chama rede, não executa nada e não recebe dados/projetos reais. Esta rota registra **metadados declarados** de testes sintéticos de software civil: não comprova origem, resultado físico, aprovação humana, ingestão de grafo ou treino. Não incluir dados privados.

- GET /api/experiencias/status: contagens e escopo.
- POST /api/experiencias/revisar: origem local exata, token CSRF existente de GET /api/cain/status; JSON estrito, até 4096 bytes, confirmações explícitas; corpo {"confirmed":true,"record":{...}}.
- GET /api/experiencias/recibo?sha256=<digest>: recarrega/verifica metadados e recibo.

Campos exactos: schema motriz.review-evidence.v1; scope synthetic-civil-software; program (PLAYER, ROBOFICINA, BIM); capability da lista do módulo; revision (40 hex); fixture_sha256 e proof_sha256 (64 hex); ci_run_id decimal; outcome (passed/failed/blocked), checks_total, checks_passed. Não há URLs arbitrários, anexos, caminhos, código, textos livres nem importação geral. O SHA é do conteúdo canônico; identidade é hash de programa, capacidade, revisão e fixture. Repetição idêntica devolve o mesmo recibo; divergência exige revisão, retorna 409, não sobrescreve. Transação BEGIN IMMEDIATE e UNIQUE, limite 10.000 entradas. Estado observed_review_only, origin_verified=false, trained=false, graph_mutated=false, promoted=false.

A rota atual não exporta essas linhas na base pública, não modifica os consumidores automáticos e não incorpora ao grafo. O importador de snapshots legado não é usado. As evidências reais verificadas dos três programas não são fixtures e não entram neste candidato. Para uso futuro, revisão independente da origem/commit/run/recibo, contrato versionado de capacidade, licenciamento e decisão humana separada; para treino real, exemplos rotulados válidos, divisão treino/validação/teste do motor, ganho independente A/B e promoção explícita. FOTRIZ continuará somente consumidor de blueprint/pin/recibo aprovado, sem nova fábrica ou motor nesta mudança.

QA: Windows e Ubuntu, servidor HTTP nativo, banco temporário, concorrência/replay/migração aditiva, recusas, não alteração das tabelas produtivas. Nenhuma instalação ou merge.
