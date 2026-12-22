# MOTRIZ: priorização experimental do teste de entrada inválida

`python experiencias/aprender_triagem_motriz.py dados/base_aprendida.json`

Os rótulos são resultados gravados no Banco de Provas da própria revisão
`f2ac9790b64de4c32e5712169dcfe8aac0235d6f`, não testes executados por este
roteiro. O join por slug/versão aponta para o nó nativo do grafo e ID da
prova. Não lê o código dos motores nem executa, aprova ou muda a base.
Exclui cópias do detector de instalador; o holdout deixa o projeto inteiro
de fora e remove coincidências do caminho/função original do caso avaliado.

16 casos, 12 projetos, 7 falhas. Regressão logística: 16/16; regra
estática simples (“uma entrada, tipo qualquer”): 15/16; prevalência por
fold: 5/16. A regra estática teve Brier menor (0,0625 contra 0,0887).
A melhoria de uma classificação nesta amostra retrospectiva não autoriza
promoção. Não usar como aprovação automática; nenhum gate é dispensado.
A próxima prova precisa ser prospectiva: novos adaptadores de projetos
não presentes, contratos congelados antes das provas, e medição da
ordem de triagem sem examinar o resultado antecipadamente.
