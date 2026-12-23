# L5-01 Integrador das quatro Fábricas – candidato nativo
Executa funções puras de quatro sistemas autorais já auditados: grafo da Fábrica de Regras, interpretador matemático AST restrito de Fórmulas, conformidade de Receitas (MÉTIS) e perfil léxico de Metacognição. Acrescenta o motor N0 DIAFRAGMA 0.1.0 para impedir cruzamento de grupos/fingerprints temporais. Não chama `construir`, `ativar`, `clonar`, shell, código gerado ou programa externo. Registro no MOTRIZ por API nativa com versão candidata e prova guardada.

## A/B (fixtures independentes)
Contra o adapter anterior L5-01: 11 casos tiveram resultado esperado, 2 positivos preservados e 5 falsos review_candidate reduzidos a zero. Sobreajuste à partição de treino: 100% treino, 0% validação/teste; MAE 30 e 222. Entradas de treino/teste compartilhadas, grupo cruzado, grafo cíclico, repetição intra-split, expressão inválida, não finita e receita divergente não obtêm revisão positiva. Saídas direct/guard iguais nas 11. Prova nativa 6/6, stress 300, 5,58ms/chamada, pico 11,2 MB, estado candidata, versao_ativa null.

## Limites
A Fórmula é interpretada numericamente por árvore restrita, nunca executada como código de programa. As três partições são declaradas na fixture e auditadas, não demonstram generalização real nem prova causal. Metacognição aqui é apenas tokenização, não aprendizado neural. Não homologado o Megazord L7-02, nem consumidor produtivo.

## Reprodução
O manifesto contém hashes das fontes e das funções selecionadas; arquivos originais não republicados. Usar workspace autorizado com as fontes e perfis experimentais anteriores, preservando a árvore de laboratório. O setup documenta as origens relativas e aceita como argumento somente a fonte DIAFRAGMA de SHA confirmado. O teste `provar.py` usa o baseline anterior original e a API Fabrica/contrato do MOTRIZ 0.5.0 auditado com guard, em perfil separado. Nenhuma instalação ou aquisição de dados. 
