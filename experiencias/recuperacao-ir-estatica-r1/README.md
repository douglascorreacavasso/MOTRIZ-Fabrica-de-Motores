# Recuperação seletiva MOTRIZ: extração fria de expressões (R1)

A versão histórica 0.1.0 do autor já tinha um extrator de retorno aritmético restrito. Seu código foi lido, nunca importado ou executado. O MOTRIZ 0.4.0 já tem catálogo, contrato, treino/validação, fusão, grafo, prova e adaptadores; restaurar a árvore antiga seria regressão. A oportunidade adicional identificada é a produção de uma IR numérica simples, sem importar o módulo observado em momento algum, como rota **opcional e restrita** antes da geração de adaptador. O extrator atual é identificado em `evidence.json`. Não se afirma ausência da ideia em todos os candidatos paralelos.

## O que se recupera e o que não volta
- Reaproveitar o padrão: extração estática estrita, fronteira do domínio e contrato explícito; registrar hash e proveniência.
- Não copiar o runtime, bancos antigos, chave local, executáveis, bibliotecas externas nem o catálogo experimental de 19 exemplos.
- O resultado é uma representação JSON limitada a escalares de ponto flutuante finitos, argumentos posicionais, aritmética básica e um único retorno. Não executa a fonte nem funções externas.
- Entrada desconhecida, import, chamada, atributo, efeitos, decorator, default, anotação, expressão profunda, memória de programa ou erro numérico: rejeitar com motivo. Não é uma sandbox de código arbitrário.
- O estado é `candidate_not_activated`. Integração futura deve exigir contrato e casos rotulados independentes, sem alterar consumidor atual; não há promoção automática.

## Testes reais
Python Windows 3.14.6, `python -B cold_ir.py`: 10 testes aprovados, incluindo 500 comparações numéricas sintéticas de semente fixa. Testes de rejeição de código com import/chamada/atributos, IR adulterada, limites, divisão por zero e dados inválidos. Tempo observado apenas neste ambiente: 0,015 s. Não é benchmark de produção.

## Recuperação planejada para outras ferramentas (sem fonte legada nem dados privados)
1. RIP: recepção de pedidos limitados por objetivo, critérios de aceite, linguagem e interface; pedido candidato não modifica o projeto original.
2. Oficina/Teste: defeito reduzido vira caso permanente; duas rodadas sem falha são evidência limitada, não certeza; contraexemplos nunca descartados.
3. Professor: mapa de símbolos/linhas/associações para leitura da cópia autorizada, separando explicação estrutural de interpretação semântica.
4. Grafo: vincular prova, origem, revisão e retorno por hashes; aprendizado de máquina só mediante avaliação separada.
5. Catálogo: ficha ou arquivo de status não equivale a pacote executável. Motor sem fonte verificável permanece identificado como pendente.

A autoria do projeto e da versão legada é do próprio portfólio; este código candidato foi produzido independentemente, com biblioteca padrão Python. Nenhuma fonte ou dependência legada foi republicada. Para reverter, basta não integrar esta experiência.
