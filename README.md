# MOTRIZ · Fábrica de Motores

**Motor bom é motor provado.** Programa nº 61 do portfólio de Douglas Corrêa Cavasso.
É um programa só para **construir, manter, testar, treinar, clonar, extrair, fundir, alternar e melhorar** todos os motores do portfólio.
O desenho completo está no DOCUMENTA-O-BASE, em `61 - MOTRIZ-Fabrica-de-Motores.docx`.

## Como abrir

- **Windows:** dois cliques em `ABRIR-MOTRIZ.bat`. O Studio abre no navegador, em `http://127.0.0.1:8765`.
- **Linha de comando:** `python abrir_motriz.py`.
  - `--programas "C:\Users\Douglas\Documents\GitHub"` diz onde estão os seus repositórios.
  - `--extrair-todos` varre e extrai os motores de todos os programas, sem abrir a tela.
  - `--exportar-base` grava `dados/base_aprendida.json`.

Precisa só do Python 3.10 ou mais novo, sem nenhuma biblioteca externa. Roda local, sem rede, e o servidor só aceita `127.0.0.1`.

## Telas (14)

| Tela | O que faz de verdade |
|---|---|
| Galpão | Catálogo de todos os motores, com saúde (aprovado, sem prova, falhando, só registro), origem e quantos programas usam cada um. |
| Bancada | Manutenção: contrato, parâmetros editáveis, código editável, dependências, arquivos e diário. Toda edição cria uma **versão candidata**. |
| Banco de Provas | Provas no padrão PTSA: contrato, exemplos, reprodutibilidade, entrada inválida, tempo e memória, e estresse com 300 chamadas. Cada motor roda isolado (`python -I`, com limite de tempo). |
| Treino | Treina **um motor específico**: busca de parâmetros por evolução (1+λ), divisão 70/15/15, curva treino × validação e alerta de "decorando, não aprendendo". Se ganhar no teste, cria uma candidata. |
| **Modo Automático** | Você **descreve** o motor em português e/ou **desenha o fluxograma**. A fábrica gera do zero o código, o contrato, os exemplos, o nome, a descrição do objetivo, o **ícone** e a **paleta** pelo grafo de design, e roda as provas. |
| Prancheta | Construção guiada em 5 passos: propósito, molde, peças, provas e registro. |
| Extrator | Varre os programas da pasta GitHub sem alterar nada, acha os módulos que já funcionam como motor e registra cada um. Para módulos Python, gera um adaptador executável. |
| Clonar | Cópia independente para especializar, com genealogia registrada no grafo. |
| Fusão | Junta dois motores: o fundido roda os dois e precisa passar nas provas dos dois pais. |
| Versões e Alternância | Promove uma versão a ativa (só com prova aprovada), escolhe a versão que cada programa usa e tem **ponto de retorno** para voltar em um clique. |
| Melhoria | Testa 3 estratégias (ajuste fino ATLAS, busca larga GÊNESIS e outra semente) e aplica só o que ganhou em dados nunca vistos. Serve para melhorar **qualquer** motor treinável. |
| Conexões | Mostra quem usa cada motor e exporta o pacote `.motor` (zip com código, contrato, provas e ícone). |
| **Grafo de conhecimento** | A base da fábrica: conceitos, motores, programas, cores, símbolos, regras de design e palavras aprendidas. **Cresce com o uso.** |
| Configurações | A pasta dos programas. |

## O grafo de conhecimento e como ele cresce

- **Base de design de partida:** significado das cores (matiz → sensação), símbolos por conceito e regras: contraste mínimo de 4,5:1, zona segura do símbolo e matiz a pelo menos 25° das cores dos motores que já existem.
- **Cada motor criado** liga as palavras da descrição ao conceito escolhido. Da próxima vez, o modo automático reconhece melhor.
- **Cada ícone** reforça a ligação entre a cor e o conceito. **Cada prova e cada treino** registram um evento no motor. **Cada extração** liga programa → motor → conceito.
- O arquivo `dados/base_aprendida.json` traz no repositório o que a fábrica já aprendeu, incluindo a extração dos programas do GitHub. Na primeira abertura, ele é importado.

## Contrato padrão (`motor.json`)

`nome, versao, categoria, descricao, entradas[], saidas[], parametros[] (padrão + faixa), capacidades[], dependencias[], exemplos[], limites, origem (automatico | extraido | clone | fundido | registrado)`.

Todo motor executável tem um `motor.py` com `executar(entrada, parametros) -> dict`. Entrada inválida devolve `{"erro": ...}` em vez de quebrar.

## Limites honestos (v0.1.0)

- Os 19 motores de 17/12 (ÍRIS, CINÉTICA, GÊNESIS…) entram como **registro**, com o ícone e os programas consumidores. O código deles fica no pacote local de cada um. O Extrator traz os módulos que achar nas pastas desses motores.
- O contrato de um motor extraído é **inferido** pela assinatura da função principal, e é preciso revisar na Bancada. Módulos JavaScript ficam como fonte registrada, sem execução automática.
- Os exemplos gerados pelo modo automático são **de regressão**: garantem que uma versão nova não muda o comportamento. Para treinar de verdade, o motor precisa de exemplos com a resposta certa. O motor **LIMIAR** vem com 60 exemplos rotulados (limiar certo 0,40, começa em 0,50) para demonstrar.
- Sem instalador nesta versão. O empacotamento Windows segue o Protocolo Universal e fica para a V1.0.

## Testes

`python -m unittest discover -s testes -v` roda 8 testes: semente, provas, treino achando o limiar, modo automático, extração com adaptador, clone, fusão, bloqueio de versão sem prova, paleta e crescimento do grafo.
