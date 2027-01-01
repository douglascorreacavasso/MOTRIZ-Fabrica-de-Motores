# Motores estruturais R5 — candidatos independentes

Duas estruturas técnicas observadas em estudos anteriores — ordem por cadeias de premissas e busca finita com propagação de restrições — motivaram **implementações originais novas**. Nenhum código histórico foi executado ou incorporado.

| Motor | Contrato | Escopo |
| --- | --- | --- |
| Diagnóstico precedência/evidência 0.1.0 | `dados: {tarefas, dependencias, comprovadas, consulta?}` | Ordenação parcial, cadeias sustentadas pelas arestas declaradas, testemunha de ciclo, pré-requisitos não satisfeitos. Se houver ciclo ou inconsistência de recibos, não oferece itens prontos. |
| Restrições unicidade finita 0.1.0 | `dados: {dominios, grupos, orcamento?}` | Propagação, busca limitada e testemunhas de multiplicidade para restrições all-different. A unicidade e a impossibilidade exigem busca completa; o limite explícito resulta em abstenção. |

O primeiro motor é consultivo: **não autentica recibos, não autoriza, não gera despacho nem executa tarefas**. O segundo não é otimizador geral ou sistema de decisões de alto impacto.

## Validação

- 226/226 casos de precedência com oráculo independente de fecho transitivo; mais 7 entradas inválidas e cadeia de 128 nós: 234 verificações.
- 227/227 casos de atribuição com oráculo independente de produto cartesiano exaustivo; mais 6 entradas inválidas, abstenção por limite e grade latina 4×4 única: 235 verificações.
- Contrato, exemplos, reprodutibilidade, inválidos, desempenho e estresse: 6/6 PTSA por motor.
- As referências simples usadas para comparação, “apenas aresta direta” (204/226) e “escolha gulosa sem prova de unicidade” (45/227), são baselines limitados, **não** medições de motores já instalados.

Executar `python -B testes/test_motores_estruturais_r5.py`. Resultados da fábrica em cada pasta. Casos e oráculos são sintéticos.

## Distribuição

Os motores são candidatos explícitos em pastas versionadas, sem ativação, importação de pesos ou alteração do seed público `dados/base_aprendida.json`. Nenhuma alteração de catálogo local. A instalação ou registro pede revisão e reconciliação aditiva, nunca sobrescrita de registros existentes.
