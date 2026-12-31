# SENTINELA DE ESTEIRAS 0.1.0 — verificador estático para FOTRIZ

## Lacuna específica
Catálogo principal MOTRIZ árvore 0302b12885ff6f72f2771272a1f14b7f4150654e, 3.257 caminhos consultados. 
- Fábrica de Receitas V32 (`motores/fabricade-receita-receitas-v32/0.1.0/fonte/receitas_v32.py`): grafo_receita valida DAG de nós e arestas, camadas, redução transitiva. O próprio contrato avisa que camadas não autorizam paralelismo físico. NÃO substituir.
- RIP core (`motores/ripstudio-planeja-core/0.1.0/fonte/core.js`): valida operações/portas de um grafo de funções escalares fixas. NÃO substituir.
- CONVERGÊNCIA DE COMPETÊNCIAS: compatibilidade direcional, evidências declaradas e recomendações para catálogo de competências. NÃO substituir.
- ARIADNE: proveniência declarada e licenças; BLACKBOARD OPERACIONAL: CAS/ACL/TTL/recibos segregados. NÃO substituir.
- NEXO/OFÍCIO DE DADOS mencionados pelo proprietário/coordenação não encontrados na árvore principal recuperada, podem ser candidatos fora dela. Não alego inexistência nem substituição desses motores.

A lacuna trabalhada é verificar **um plano multiesteiras já elaborado** com portas declaradas, junções entre esteiras, conflitos de recursos exclusivos em nós que não possuem ordem de dependência, limites conservadores e recibos vinculados ao SHA do plano e saídas das etapas predecessoras. Não planeja nem executa.

## Interface e receita
Entrada dados.plano: nos [{id,esteira,motor,versao,entradas:{porta:tipo},saidas:{porta:tipo},recursos_exclusivos:[],custo_ms,memoria_mb,juncao:"nenhuma"|"todos"}]; conexoes [{origem,saida,destino,entrada}], origem "@entrada" para externas {porta:{tipo,sha256}}; limites {ms,memoria_mb}. Tipos MOTRIZ rasos. "todos" obrigatório em nós com entradas advindas de duas esteiras distintas. Limites por soma de custo serial e soma conservadora de memória declarada. Não prevê duração real nem otimiza agenda.
Retorno inclui sha256_plano (JSON canônico que preserva ordem das listas), plano_valido, erros_plano, camadas_declaradas, limites e recibos_pendentes. 
Host usa este resultado para revisar, NÃO para autorizar execução. Depois de execução independente autorizada, enviar dados.evidencias [{no,sha256_plano,entradas:{porta:sha256},saidas:{porta:sha256}}]. O motor verifica o encadeamento declarado e recusa recibo de um plano alterado, hash divergente, porta extra, recibo ancestral ausente. Não verifica arquivos ou autoria; host precisa atestar evidências reais independentes. Sempre execucao_confirmada=false, autoriza_execucao=false.
Limitações: dependências e recursos precisam ser declarados pelo chamador; ausência de conflito não garante segurança. Tipos rasos não validam campos internos dos objetos. Não há acesso a motores, shell, arquivos, rede ou ações.

## Provas reais
Cloud, exclusivamente fixtures sintéticas. `python -B qa/test_sentinela_esteiras_20261231.py`: 23/23 aprovados (0.004s). Um contrato validado pelo contrato MOTRIZ oficial, duas chamadas positivas/negativas pelo executor oficial, 1.220ms e pico de 969KiB no exemplo, medição pontual.
Contraexemplos: mesmas arestas e topologia não garantem tipo compatível; duas esteiras sem relação de dependência compartilhando recurso exclusivo são rejeitadas mesmo quando aparecem em camadas topológicas diferentes; versão alterada invalida recibos anteriores; recibo aparentemente completo com hash de entrada diferente falha. Nenhuma execução das etapas, nenhuma ativação nem promoção automática.
