# Reconciliação de motores órfãos — lote R1

Três candidatos já distribuídos na instalação MOTRIZ 0.5.1, não registrados no banco na data da auditoria e não encontrados nos caminhos canônicos main/PRs auditados. MOLDE, PLUMA, MOBILE são operações origami civis distintas. MOBILE utiliza PLUMA; o mesmo arquivo auxiliar não é um motor independente. São pacotes existentes de autoria própria, não motores novos inventados nesta rodada.

Foram preservados os contratos e módulos; os recibos anteriores encontram-se em prova_de_fabrica_historica.json. Provas reexecutadas no catálogo isolado usando motor JavaScript nativo, Node 24.17.0 com permission e bloqueio de rede, executor.mjs genuíno instalado. 18/18 gates, 4 exemplos 100%, 900 chamadas de estresse. A primeira tentativa com fonte main não continha executor.mjs e não foi computada como acerto; a segunda passou com o bridge distribuído. Não ativados, não treinados, sem hardware. A validação de impressão física não faz parte desta prova.

Os 118 slugs de disco ausentes do banco são candidatos à reconciliação; 22 já tinham um slug publicado e 96 ainda não estavam na união main/PRs consultada. Os demais não foram promovidos; dependências, proveniência e equivalência funcional precisam ser auditadas. Dados, nomes privados, bancos e caminhos locais não são publicados.

## Motor novo e composição CAIN

CATALOGO-RECONCILIACAO-PROVENIENCIA 0.1.0, distinto dos recuperados: cruzamento determinístico de IDs, versões e SHA-256 de bundles em três inventários. Não extrai, não escreve, não ativa nem funde aliases. Prova nativa 6/6 gates, 3 exemplos, 300 stress, 70 ensembles de oráculo independente, exemplo aprovado no executor congelado instalado. CAIN R24 instalado com 33 ativos verificados escolheu composição tipada em cinco ações; 40 transições vs BFS 35 (sem ganho), e abstinência correta diante de conflito (30 vs 30). Duas hipóteses úteis futuras (diagnóstico de dependências e plano de restauração de pacote com rollback) não contadas como motores. A proposta CAIN usa ações fornecidas, não certificado de invenção autônoma.
