# MOTRIZ — R1 contrato resiliente (candidato, 25/12/2026)
Base imutável: 82d9acf5c01aabe2f40e491dd54c46b4a5cc1c69.
Corrige formato do contrato motor.json, não restringe exploração ou aprendizado.
Antes: nos 25 casos inéditos de estrutura JSON inválida, 14 lançavam exceções, 5 eram aceitos incorretamente e 6 eram diagnosticados.
Depois: 25/25 retornam diagnóstico e a rotina nativa rodar_provas registra reprovação explícita do contrato e não executa o motor inválido; 2/2 casos de JSON truncado/ausente também retornam prova estruturada.
Compatibilidade: 429/429 contratos existentes mantêm zero problemas. ECO 0.1.0 nativo: 6/6 provas (inclui 300 chamadas de estresse). 4/4 grupos de testes executados em Python no ambiente cloud.
Reprodução: python -B experiencias/contrato-resiliente-r1/test_contrato.py
Limites: somente leitura do catálogo e ECO civil de referência; sem homologação geral, sem alteração de instalação Windows, sem execução dos motores malformados e sem treino.
ATLAS, ONÍRIA e MORFOGÊNESE continuam bloqueados por fonte original ausente. ONÍRIA v0.8 e MORFOGÊNESE v0.7 possuem hashes documentados no commit-base; nenhum binário correspondente foi encontrado no GitHub titular/Library autorizada, PC offline. Não se reconstruíram seus contratos.
