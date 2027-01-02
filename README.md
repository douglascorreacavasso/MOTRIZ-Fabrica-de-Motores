# MOTRIZ · Fábrica de Motores

## PLAYER · Nove Casas

O catálogo contém 560 motores. O [registro de Estandarte](dados/player_estandarte.json) descreve quatro motores e dois supermotores ativos.

**Pátina** combina Declive e Grão. O primeiro normaliza as diferenças de altura em cada direção. O segundo estima a rugosidade por luminância local e pelo material informado. As propriedades são aproximações visuais, sem calibração física.

**Estandarte** combina Formação e Prioridade. Recalcula os bônus de classe com os sobreviventes e escolhe um alvo segundo distância, resistência e função. O grafo registra 81 séries de 100 batalhas e quatro perfis de superfície.

Execute `python -B gerar_estandarte.py` com Node 22.15+ e `python -B -m unittest testes.test_catalogo_041`. A [fonte compartilhada](dados/estandarte.js) roda também no navegador.

## PLAYER · Linha de Retorno

O [registro de Resgate](dados/player_resgate.json) descreve quatro motores e dois supermotores ativos.

**Horizonte** calcula a primeira cobertura com Anteparo e limita a Interseção dos drones à parte livre do raio. Usa retângulos e discos no plano horizontal da arena. A malha 3D é visual.

**Ancoradouro** combina Lastro com Janela contínua. O crédito só é liberado após dois segundos válidos no perímetro. Cabe ao jogo encerrar a missão e persistir o saldo uma única vez.

O grafo inclui as 57 extrações de teste e suas condições. Para refazer as provas use `python -B gerar_resgate.py` com Node 22.15+ e `python -B -m unittest testes.test_catalogo_041`. A [fonte compartilhada](dados/resgate.js) roda também no navegador.

## PLAYER · Cartas de Véspera

O [registro de Crônicas](dados/player_cronicas.json) descreve quatro motores e dois supermotores ativos.

**Prisma** combina a janela tonal com a diferença média entre vizinhos de uma amostra RGB. Os percentis limitam a influência de pontos isolados. A saída inclui ganho e contraste usados pelo PLAYER, indicadores de detalhe e sugestões opcionais de halo e contorno. A estimativa não avalia a qualidade artística.

**Acareação** verifica se os registros necessários foram apresentados e testa a ordem temporal. A indicação de precedência só pode ser refutada com os dois eventos presentes. Os casos são anotados manualmente. O motor não interpreta português livre.

O grafo inclui os oito perfis visuais, as combinações aceitas e a contagem de rejeições por modo. Para refazer as provas use `python -B gerar_cronicas.py` com Node 22.15+ e `python -B -m unittest testes.test_catalogo_041`. A [fonte compartilhada](dados/cronicas.js) também roda no navegador.

## PLAYER · Véu da cidade

O [registro de vigilância](dados/player_vigia.json) descreve quatro motores e dois supermotores ativos. Facho calcula o campo visual com oclusão nos cantos. Passagem encontra o caminho mais curto. Reverberação mede a distância do som pelos corredores. Suspeita acumula e reduz alerta.

O supermotor **Sentinela** combina esses sinais. **Rastro** incorpora Sentinela e decide entre seguir a patrulha, investigar ou buscar a última posição conhecida. A memória de três turnos e os alcances são regras de jogo ajustáveis. A simulação usa células quadradas e turnos discretos.

A fonte comum fica em [vigia.js](dados/vigia.js). Execute `python -B gerar_vigia.py` na raiz com Node 22.15+ para montar os pacotes e repetir as provas. O teste `python -B -m unittest testes.test_catalogo_041` verifica a importação limpa e a execução dos contratos.


## PLAYER · Oito marés

O [registro de ondas](dados/player_ondas.json) inclui quatro novos motores e dois supermotores, todos ativos na versão 1.0.0. As sequências ficam no registro e nas arestas do grafo. Cada supermotor incorpora os componentes para funcionar isolado sob a guarda do Node.

* **Égide** calcula a distância mínima relativa no intervalo, separa impactos de rasantes e aplica a carga do capacitor. Um passo pode tirar no máximo uma vida.
* **Farol** usa a varredura relativa para testar 16 direções e a espera. A cadência responde ao número de saídas, à fase e à vida. O PLAYER projeta 0,4 segundo em linha reta. Curvas, feixes e fragmentações futuras podem invalidar essa estimativa.

A fonte comum está em [ondas.js](dados/ondas.js). Execute `python -B gerar_ondas.py` na raiz com Node 22.15 ou superior para montar os pacotes e refazer as provas. A importação limpa e os contratos são cobertos por `python -B -m unittest testes.test_catalogo_041`.


**Motor bom é motor provado.** Programa nº 61 do portfólio de Douglas Corrêa Cavasso.
É um programa só para **construir, manter, testar, treinar, clonar, extrair, fundir, alternar e melhorar** todos os motores do portfólio.
O desenho completo está no DOCUMENTA-O-BASE, em `61 - MOTRIZ-Fabrica-de-Motores.docx`.

## PLAYER · 30 motores de análise

Os 30 motores 1.0.0 estão ativos na base pública. Cada diretório contém implementação Python, contrato com contraexemplo e caso de controle, e relatório do Banco de Provas. Para repetir as provas, execute `python ferramentas/provar_pilares.py`.

O PLAYER fornece três formatos de entrada em `dados`. Textura recebe uma grade `rgb` de 4 a 64 pixels por eixo. Complexidade recebe `n` estados e `edges` na ordem origem, destino, custo, risco e recompensa. O estado zero é a origem e o último é terminal. História recebe `paths` com eventos anotados por ramo. Os alertas são heurísticas. Um detector de continuidade opera sobre os fatos anotados e não interpreta prosa livre.

| Pilar | Motor | Detecção |
|---|---|---|
| textura | [costura](motores/player-textura-costura/1.0.0) | Compara transições de borda opostas com gradientes internos da textura repetida. |
| textura | [periodicidade](motores/player-textura-periodicidade/1.0.0) | Busca translação periódica por autocorrelação normalizada nos dois eixos. |
| textura | [direcao](motores/player-textura-direcao/1.0.0) | Estima direção predominante e coerência pelo tensor de estrutura dos gradientes. |
| textura | [recorte-tonal](motores/player-textura-recorte-tonal/1.0.0) | Detecta manchas conectadas de altas luzes e sombras sem detalhe. |
| textura | [microdetalhe](motores/player-textura-microdetalhe/1.0.0) | Separa o relevo fino e o contraste regional por duas escalas de vizinhança. |
| textura | [bandas](motores/player-textura-bandas/1.0.0) | Localiza patamares tonais sucessivos em rampas de baixa amplitude. |
| textura | [cromatismo](motores/player-textura-cromatismo/1.0.0) | Detecta desvios cromáticos locais com mediana e desvio absoluto mediano dos canais oponentes. |
| textura | [subamostragem](motores/player-textura-subamostragem/1.0.0) | Mede perda relativa de energia em blocos após redução de resolução por média. |
| textura | [rugosidade](motores/player-textura-rugosidade/1.0.0) | Distingue microvariação de superfícies lisas pela matriz de coocorrência de níveis de cinza. |
| textura | [normais](motores/player-textura-normais/1.0.0) | Avalia inclinação extrema de relevo no mapa com gradientes de Sobel. |
| complexidade | [becos](motores/player-complexidade-becos/1.0.0) | Cruza busca direta e inversa para detectar estados alcançáveis sem saída até a vitória. |
| complexidade | [gargalos](motores/player-complexidade-gargalos/1.0.0) | Calcula gargalos obrigatórios por remoção contrafactual de cada estado intermediário. |
| complexidade | [ciclos](motores/player-complexidade-ciclos/1.0.0) | Detecta componentes fortemente conexas, armadilhas cíclicas e retornos de estado. |
| complexidade | [economia](motores/player-complexidade-economia/1.0.0) | Busca ciclos de recompensa líquida positiva alcançáveis antes do final. |
| complexidade | [reserva](motores/player-complexidade-reserva/1.0.0) | Determina o capital inicial mínimo necessário para pagar cada ação antes da recompensa. |
| complexidade | [dominancia](motores/player-complexidade-dominancia/1.0.0) | Localiza ações dominadas com o mesmo destino, considerando risco, custo e retorno. |
| complexidade | [ramificacao](motores/player-complexidade-ramificacao/1.0.0) | Calcula diversidade efetiva das decisões por entropia de utilidades normalizadas. |
| complexidade | [dificuldade](motores/player-complexidade-dificuldade/1.0.0) | Identifica saltos entre o menor risco de duas etapas sucessivas por profundidade de busca. |
| complexidade | [risco](motores/player-complexidade-risco/1.0.0) | Calcula o menor risco máximo por caminho e reconstrói uma rota de menor exposição. |
| complexidade | [redundancia](motores/player-complexidade-redundancia/1.0.0) | Mede a redundância de rotas até o fim com fluxo máximo por arestas independentes. |
| historia | [elenco](motores/player-historia-elenco/1.0.0) | Detecta presença de personagens sem introdução na mesma linha de acontecimentos. |
| historia | [causalidade](motores/player-historia-causalidade/1.0.0) | Reproduz aquisição e perda de fatos para detectar pré-condições ausentes por ramo. |
| historia | [promessas](motores/player-historia-promessas/1.0.0) | Vincula promessas a resoluções posteriores e identifica encerramentos sem preparação. |
| historia | [cronologia](motores/player-historia-cronologia/1.0.0) | Localiza regressões temporais e trocas de lugar instantâneas sem transição declarada. |
| historia | [climax](motores/player-historia-climax/1.0.0) | Analisa amplitude, posição do clímax e queda de tensão no encerramento de cada caminho. |
| historia | [eco-verbal](motores/player-historia-eco-verbal/1.0.0) | Identifica cenas diferentes com frases recicladas por sobreposição de trigramas lexicais. |
| historia | [consequencias](motores/player-historia-consequencias/1.0.0) | Agrupa finais por fatos, local e resolução para medir escolhas que convergem ao mesmo efeito. |
| historia | [protagonismo](motores/player-historia-protagonismo/1.0.0) | Mede concentração de presença pelo índice de Herfindahl e ausências longas dos protagonistas. |
| historia | [objetivos](motores/player-historia-objetivos/1.0.0) | Detecta mudanças de objetivo sem conclusão, descoberta ou escolha que as justifique. |
| historia | [exposicao](motores/player-historia-exposicao/1.0.0) | Estima sobrecarga de leitura por palavras, conceitos novos e distância entre decisões. |

## BRASA 0.1.0 · motor ativo

O [BRASA](motores/brasa/0.1.0) compara duas regiões de imagem usando brilho, contraste local e excesso de branco. Recebe os perfis lineares de Luz e Material Visual. Quanto menor o desvio, mais próximas estão essas três características. O motor não mede fidelidade de uma cena inteira.

O catálogo público inclui o contrato, a implementação e as [seis provas da fábrica](motores/brasa/0.1.0/prova_de_fabrica.json). O grafo associa o motor a dois experimentos do PLAYER.

- A [receita de calibração](motores/brasa/0.1.0/motriz_brasa.json) registra o ensaio da fogueira, três configurações e a escolha por treino, seguida de verificação em dois quadros reservados da mesma cena. O desvio local caiu de 0,121775 para 0,005625. A configuração é uma referência inicial para essa cena.
- As [regras de corpo e fogo](motores/brasa/0.1.0/regras_corpo_fogo.json) registram medidas dos personagens, marcha e o efeito virtual da água e do gelo. Esses ensaios pertencem ao jogo. O BRASA avalia a fotometria.

A base pública leva as evidências estruturadas e os parâmetros selecionados, sem pesos neurais novos. Para conferir a importação em base isolada, execute `python -m unittest testes.test_catalogo_041`.

## Como abrir (programa local)

O MOTRIZ é um **programa local**: abre numa **janela própria**, não numa página do navegador. O servidor interno só atende em 127.0.0.1 e fecha junto com a janela.

- **Instalado (Windows):** rode o `MOTRIZ-Setup-<versão>.exe` gerado pelo **GERAR_INSTALADOR.bat**. Ele instala em `%LOCALAPPDATA%\Programs\MOTRIZ`, sem administrador, com atalho e atualização automática pelo instalador universal. Já vai com o Python embutido.
- **Executável para o sistema atual (Windows, Linux ou macOS):** `python ferramentas/gerar_executavel.py`, ou `./GERAR-EXECUTAVEL.sh`. Gera `dist_executavel/MOTRIZ/` e roda o teste de fumaça.
- **Pelo código:** `ABRIR-MOTRIZ.bat` ou `python abrir_motriz.py`.

**Janela:** a primeira opção é a nativa (pywebview: WebView2 no Windows, WebKit no macOS, GTK/Qt no Linux). No Windows ela é a única: não abre navegador nem janela preta. Se falhar, aparece um aviso com o motivo, que também fica em `dados/motriz.log`. No Linux e no macOS, sem a janela nativa, usa o Chrome/Edge em modo app. Se o MOTRIZ já estiver aberto, a janela dele vem para a frente.

`MOTRIZ --teste` sobe, confere a tela, a API, um motor isolado e, no Windows, a janela própria, e sai (0 = ok). É o teste de fumaça do instalador. Dentro do executável, os motores rodam isolados por `MOTRIZ --motriz-executor <pasta>`, que substitui o `python -I executor.py`.

O executável leva só a parte pública: `web/`, `motores/` e as sementes de `dados/` (base aprendida, fichas e ícones). **Nunca** leva o seu `motriz.db`, a `config.json` nem `motores_locais/`.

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

Todo motor executável tem um `motor.py` com `executar(entrada, parametros) -> dict`. Motor JavaScript usa `motor.mjs` com `export function executar(entrada, parametros)` e roda no Node com guarda: não grava arquivo, não abre processo e não usa a rede. Entrada inválida devolve `{"erro": ...}` em vez de quebrar.

## Motores novos (0.4.0)

São 20, todos com ficha completa dentro do próprio `motor.json` (como funciona, como ligar e limites) e com a prova de fábrica guardada ao lado, em `prova_de_fabrica.json`. Quem já usa o MOTRIZ recebe os novos ao abrir, sem perder nada do banco.

- **12 Frankensteins, montados com peças do código que já existia:** VEREDITO, KAIRÓS, ESFINGE, LOGOS, ARIADNE, GARIMPO, APRENDIZ, MÉTIS, PROTEU, QUIMERA, MÉTRON e JANUS.
- **3 de animação e fluidez:** FLUIDO (acha no CSS o que trava e converte o que é seguro), RASTRO (transforma um movimento gravado em animação leve) e CADÊNCIA (mede a fluidez no aparelho).
- **5 de dobra:** VINCO (dobra pelo ponto puxado), FISCAL (acusa papel esticado, rasgado ou atravessado), FOLHA (vira a página), CHARNEIRA (dobra em material com espessura) e DOBRAS (barco e tsuru exatos; precisa do Node.js).

Também mudou: motor sem dados de treino precisa acertar 100% dos exemplos (antes bastavam 90%), o Extrator pula biblioteca de terceiros e script de instalação, e a ativação em lote procura primeiro entradas de verdade nos testes e nas chamadas do programa.

## Limites honestos (v0.1.0)

- **Código real dos motores (21/12/2026):** 13 motores ganharam o código de verdade, como versão **candidata**. A versão em uso não muda sem passar nas provas. Detalhes na seção abaixo. **CINÉTICA, MORFOGÊNESE, ONÍRIA, ATLAS, HEFESTO, MATERIA e MERCÚRIO** continuam só como registro: não há código deles em nenhum repositório online.
- O contrato de um motor extraído é **inferido** pela assinatura da função principal, e é preciso revisar na Bancada. Módulos JavaScript extraídos ficam como fonte registrada; para rodar, o motor precisa de um `motor.mjs` que exporte `executar` e do Node.js 22.15 ou mais novo no PC.
- Os exemplos gerados pelo modo automático são **de regressão**: garantem que uma versão nova não muda o comportamento. Para treinar de verdade, o motor precisa de exemplos com a resposta certa. O motor **LIMIAR** vem com 60 exemplos rotulados (limiar certo 0,40, começa em 0,50) para demonstrar.
- Sem instalador nesta versão. O empacotamento Windows segue o Protocolo Universal e fica para a V1.0.

## Várias pastas de programas (v0.2.0)

Em **Configurações** você põe uma pasta por linha, por exemplo `Documents\GitHub`, `E:\PROJETOS`, `Downloads` e `Desktop`. Cada subpasta de cada uma vira um programa. Também dá para ajustar quantos motores tirar por programa (padrão 8), quanto tempo gastar em cada um (padrão 90 s) e o máximo de arquivos de código (padrão 4.000).

- Se duas pastas têm um programa com o mesmo nome, cada um aparece com a pasta-raiz entre colchetes: `MARKETING [GitHub]` e `MARKETING [PROJETOS]`.
- **Arquivo igual não vira motor repetido.** A fábrica guarda a impressão digital (SHA-1) de cada módulo extraído. Uma cópia (backup, versão antiga) só liga o programa ao motor que já existe ("contém cópia de").
- A varredura **para de verdade** ao estourar o tempo ou o limite de arquivos. Ela lê cada programa **uma vez só** e pula a própria pasta do MOTRIZ, pastas de mídia, cache e lixeira.
- O grafo aprende mais em cada extração: as bibliotecas que cada motor usa, a linguagem e as palavras da documentação do módulo ligadas ao conceito.
- O Extrator mostra a **última extração geral** (novos, cópias, cortados, erros), continua mostrando o progresso se você sair e voltar, e tem o botão **Parar**.

## Pastas públicas e privadas (o que vai para o GitHub)

Em **Configurações → Pastas PÚBLICAS** você diz quais pastas podem ir para o repositório. O padrão é só a primeira pasta, `Documents\GitHub`.

- Motores tirados de qualquer outra pasta (Downloads, Desktop, discos D: e E:…) ficam em `motores_locais/`. Essa pasta está no `.gitignore`, então o código fica só neste PC. No Galpão eles aparecem com 🔒.
- **Exportar base para o repositório** grava `dados/base_aprendida.json` sem os motores privados e sem o nome e o caminho dos programas privados. O vocabulário e as capacidades aprendidas continuam no grafo.
- Motores privados de rodadas antigas que ficaram em `motores/` são movidos para `motores_locais/` automaticamente na exportação.

## Ativar extraídos em lote (⚡ no Galpão)

Torna executáveis os motores extraídos que são Python. Também dá para rodar com `python abrir_motriz.py --ativar-lote`.

Para cada motor:
1. **Filtro pelo código.** Fica de fora o módulo que importa janela, servidor, processo ou rede (tkinter, PyQt, http, subprocess, threading…), que chama exec/eval/input, que roda código ao ser importado ou que depende de outros arquivos do programa.
2. **Adaptador com guarda.** É um *audit hook* do Python que **bloqueia gravar ou apagar arquivo, abrir processo e usar a rede** enquanto o motor roda. Ler arquivo continua permitido.
3. **Caracterização.** O motor é chamado com entradas plausíveis pelo nome de cada argumento. O que funciona vira **exemplo de regressão** e define o tipo de cada entrada (lista, número, texto…), que o adaptador passa a exigir.
4. **Nova versão candidata e Banco de Provas.** Se for aprovada, vira a versão em uso. Se for reprovada, fica como candidata.

**v2:**
- As entradas são lidas do código: anotações, valores padrão, docstring e como cada argumento é usado (`x["chave"]`, `for it in x: it["preco"]`, `.split()`, `.shape`…).
- O código solto no nível do módulo roda primeiro **sob a guarda**. Se falhar, vai numa cópia saneada, e o original fica como `<nome>.original.py`.
- Arquivos e pacotes vizinhos do programa que o módulo importa são trazidos junto, e também verificados.
- Argumento numpy (`.shape`) recebe array.
- `cv2` entra quando não usa janela, câmera ou gravação.

Atenção: exemplo de regressão registra o que o código faz **hoje**. Não prova que está certo.

## Documento técnico em Word de cada motor

Na Bancada, o botão **📄 Documento Word** gera e baixa o `.docx` do motor. No Galpão, **Documentar todos (Word)** gera um por motor em `dados/exportados/documentos/`. Pela linha de comando: `python abrir_motriz.py --documentar ECO` ou `--documentar todos`. Só usa a biblioteca padrão do Python.

O documento traz:
1. Identificação: origem, programa, fonte, linguagem, SHA-1 e pasta.
2. Objetivo.
3. Funcionalidades e módulos.
4. Contrato: tabelas de entradas, saídas, parâmetros e limites.
5. **Referência técnica de cada função e classe**, lida do código: assinatura, linha e documentação.
6. **Exemplo de caso de uso**: cenário, entrada de exemplo e **saída real executada** quando é seguro (motores da fábrica ou com exemplos de verdade). Código extraído de terceiros não é executado com dados inventados.
7. Como chamar pelo código.
8. Provas, treinos e suíte do autor.
9. Versões e diário.
10. Ligações no grafo.
11. Dependências.
12. Limites e riscos.
13. O `motor.py`.

Se a versão em uso é só a ficha, o documento sai da versão mais nova que tem código.

## Código real dos motores

`python ferramentas/importar_motores_reais.py --github "C:\Users\Douglas\Documents\GitHub"` busca o código de cada motor na branch onde ele está. Usa `git archive`, que só lê e não mexe em nenhum repositório. O código é copiado para `motores/<motor>/<versão>/fonte/`, e a **suíte de testes do próprio autor** roda numa cópia temporária. Cada motor vira versão candidata. Para ver a situação: `--status`. Na Bancada, o cartão "Código real do motor" mostra a origem, a suíte e os módulos, e tem os botões *Gerar adaptador desta versão*, *Provar esta versão* e *Importar código real* (de qualquer pasta).

| Motor | Versão | Origem | Suíte do autor |
|---|---|---|---|
| HEUREKA | 1.0.0 | HEUREKA@dev/heureka-alpha | 64 ok, 3 pulados |
| ÍRIS | 0.6.0 | OTA@dev/iris-v0.6.0 (modulos/iris) | 88 ok |
| PRÁXIS | 0.6.0 | DOCUMENTA-O-BASE@dev/praxis-v06-source | 64 ok, 1 pulado |
| CERBERUS | 0.6.0 | DOCUMENTA-O-BASE@cerberus/rodada-1-v060 | 62 ok, 8 pulados (precisa jsonschema ≥ 4.18) |
| MNEMOS | 0.6.0 | MNEMOS@main | 9 ok, 2 pulados |
| TRAZ O MORTO | 0.1.0 | TRAZ-O-MORTO@dev/fundacao-01 | 30 ok |
| GÊNESIS | 0.7.0 | DOCUMENTA-O-BASE@main/codigo-fonte | sem suíte |
| TÊMIS | 0.6.0 | DOCUMENTA-O-BASE@main/projetos | sem suíte |
| PERSUAS | 0.6.0 | DOCUMENTA-O-BASE@main (só round06.py) | sem suíte |
| MIMESIS | 0.6.0-codigo | DOCUMENTA-O-BASE@main (só dense_colmap.py) | sem suíte |
| ÁGORA | 0.6.0 | DOCUMENTA-O-BASE@main/codigo-em-preparacao (JavaScript) | sem suíte |
| ÂNIMA | 0.6.0 | DOCUMENTA-O-BASE@main (só a prévia HTML) | sem suíte |
| DÉDALO | 0.6.0-codigo | DOCUMENTA-O-BASE@dev/dedalo-v060 | **não roda sozinho**: é o delta sobre a v0.5.0 local |

A função escolhida para o adaptador é um **palpite** (nome de motor/análise, com entradas, sem efeito colateral como instalar, gravar ou apagar). Confira na Bancada antes de gerar o adaptador e provar. Exemplo testado: o PRÁXIS `point_segment` roda dentro da fábrica e devolve a distância certa.

## Testes

`python -m unittest discover -s testes -v` roda 23 testes, entre eles: semente, provas, treino achando o limiar, modo automático, extração com adaptador, clone, fusão, bloqueio de versão sem prova, paleta, crescimento do grafo e importação de código real (candidata, suíte do autor, adaptador de pacote, versão ativa intacta).

## MOTRIZ 0.4.1 — moldura nativa, catálogo e operações de áudio

- Janela WebView2 integrada, sem a barra de título duplicada do Windows; cantos superiores arredondados, base reta, ícone original preservado. Maximizar, restaurar, minimizar, redimensionar e fechar agem na janela nativa.
- Resumo de fila e catálogo consulta o banco/arquivos reais; no erro mostra indisponibilidade, não 0 fictício. Importação do índice em uma transação com rollback.
- Índice versionado: 370 motores, 435 versões, 92 recibos de provas, 3.860 nós, 5.180 relações, 77 programas e 466 vínculos. Estes números são do catálogo, não uma homologação de todos os motores. O Galpão distingue os que têm código executável e provas dos registros/fonte apenas.
- Cinco motores de áudio v0.1.0 com implementação Python, contrato, exemplos e recibo de fábrica:
  - **Comparador Audio:** correlação alinhada, duração, F0 e espectro (proxy de timbre); WER da transcrição ASR fornecida, não ASR próprio. Não certifica identidade.
  - **Separador Faixas:** canais, mid/side e bandas FFT; recomposição verificada com ground truth. Separação semântica Demucs é um worker externo e produz estimativas.
  - **Clone Fala:** prepara contratos de fala original autorizada para XTTS, Qwen3-TTS e VoxCPM2, avalia candidato e preserva negativos; **não executa inferência por si só** e não é prova de fidelidade.
  - **Preparar Referencia Vocal:** bordas por energia, ganho limitado, silêncio/clipping, saída candidata; não identifica voz nem executa VAD.
  - **Comparar Temporizacao Fala:** atividade energética, onset/final/duração e intervalos; não confirma palavras/fonemas.
- INSPIRA v0.1.0 combina capacidades tipadas e dados de evidência; não executa sugestões nem inventa promoção.
- 5×6 provas de fábrica + 1.500 chamadas de estresse nos cinco motores; testes unitários e testemunhas nativas independentes em QA. A separação real do worker Demucs obteve +9,14 dB SI-SDR numa fixture sintética não musical; não equivale a qualidade de música/fala real. Nenhuma voz foi homologada por este release.
- O catálogo exportado preserva as linhas anteriores e incorpora exclusivamente novos registros associados a fontes públicas/código próprio. Dados e metadados locais de execução permanecem privados; sem banco SQLite bruto, áudios, pesos ou credenciais incluídos.

### Reexecutar a verificação

    python -m unittest discover -s testes -p test_motores_audio_r1_r2.py -v
    python -m unittest discover -s testes -p test_catalogo_041.py -v

Os contratos nos diretórios de cada motor contêm casos e resultados esperados, e o executor real da fábrica os reexecuta. Todos os sinais são sintéticos e não musicais. O script independente em qa/0.4.1/qa_executor_audio.py usa o executável instalado do MOTRIZ no Windows (requer numpy/psutil para a fixture); copie-o a uma pasta de QA antes de rodar, pois grava o comprovante ao lado. O comprovante original e os hashes dos estímulos/resultados estão em qa/0.4.1. O teste Demucs opcional exige o adaptador/worker compatível do ORFEU e o runtime autorizado local; não baixa modelos nem distribui pesos; use os argumentos --out, --adapter e --runtime.

A licença de cada motor está no respectivo contrato; não há redistribuição de pesos/modelos externos nem gravações privadas.

Prova de entrega: qa/0.4.1/PROOF-RELEASE-041.json registra instalação 0.4.1 em Windows, 10 saídas idênticas no novo executável, 10/10 também no executor preservado e 5/5 recibos iguais na ponte compatível. O instalador final inclui versao.txt e foi recompilado após a instalação verificada; seu SHA-256 está no comprovante. A captura física é MOTRIZ-installed-live.png. O teste de janela qa_native_shell.py exige um checkout isolado sem banco e uma pasta de saída existente; não aponte para a instalação produtiva.


## 0.4.2 — Bancada criativa CAIN

Duas novas telas: **Sugestão de motor** consulta o catálogo local e os 216
candidatos históricos R20/R21, compara tipos e nomes, classifica propostas por
escopo/objetivo, exclui duplicações e explica finalidade, método e dependências.
**Construção criativa** exige seleção e confirmação, gera pacote candidato
com código revisado ou composição/adaptação de pais fixados por SHA-256 e
executa os casos positivos e negativos pelo executor real MOTRIZ. Propostas
simples de ligação por metadados exigem revisão semântica/fonte antes de
qualquer construção. Um candidato com prova não é homologado automaticamente.

CAIN R19 é um motor simbólico de síntese de regras booleanas (NAND), não uma
rede neural. A gramática de propostas e os adaptadores foram escritos pela
engenharia. O bridge verifica a AST nas oito linhas possíveis, usa consentimento,
validade e contexto como condições de construção, registra memória simbólica
somente após prova e mantém histórico/feedback em `dados/cain_criativo`. A
preferência útil/não útil muda a classificação da próxima rodada, não o grafo
principal ou pesos. Apenas artefatos de prova aprovados são exportáveis. Não
há promessa de novidade global, geração arbitrária de programas ou execução
de fontes não auditadas.

Exemplos: ECO + LIMIAR (paralelo e resumo), adaptação por janelas, PRISMA +
contraste, conversão amostra/tempo (sem gerar áudio). R20/R21 são candidatos
históricos para reexecução, não novos motores. Dependência Node.js com suporte
a --permission; sem disponibilidade ou recursos adequados, a bancada informa
pendência e mantém o catálogo acessível. Guarda local de RAM 10,5 GiB e CPU
abaixo de 55%; nenhum treinamento contínuo ou promoção automática.

Validação de código em bancada isolada: 7 estruturas/candidatos, 22/22 checks,
incluindo rejeição de entrada/consentimento, histórico, feedback e interface
HTTP/Playwright de composição e adaptação. Nenhum registro de motor, versão,
grafo ou prova da fábrica principal foi modificado durante esses testes.
O instalador local preserva as sementes existentes quando encontra o banco local e desativa fechamento automático. O fluxo central externo deve reproduzir esta regra antes de publicar atualizações em main. A PR candidata não publica release.

## O Último Ramal

[Seis módulos ativos](dados/player_ramal.json). Expressão combina Olhar e Dicção visual com respiração, inclinação e gesto. Use segundos para time e elapsed, humor entre -1 e 1 e o índice do personagem entre 0 e 2. Consequência reúne Vínculo e Depoimento, avalia a confiança e testa os bits das pistas. Recrie os contratos com `python -B gerar_ramal.py`.

## A Casa das Marés

[Seis módulos ativos](dados/player_mare.json). Descoberta testa pré-requisitos e aplica uma aquisição. Guia avalia rotas até o objetivo e gradua a ajuda. Cada bit indica uma descoberta. O índice de cada entrada em needs identifica o bit a adquirir e seu valor codifica os pré-requisitos. A fábrica limita a busca a dez entradas. Recrie os módulos com `python -B gerar_mare.py`.

## Ilha do Vento

[Três módulos ativos](dados/player_ilha.json). Vendaval combina Cerco e Margem de segurança. Usa passos inteiros a 60 Hz e calcula dano a cada 30 passos fora do perímetro. As provas incluem tangência na borda. Recrie os contratos com `python -B gerar_ilha.py`.

## Asa de Cobre

[Três módulos ativos](dados/player_asa.json). O supermotor Varredura combina Aproximação e Raio de contato. Recebe posição e deslocamento relativos em um passo e o raio combinado. A saída inclui o instante normalizado da menor distância e o teste de colisão. Recrie os contratos a partir da [fonte compartilhada](dados/asa.js) com `python -B gerar_asa.py`.

## Palco

[Seis módulos ativos](dados/player_palco.json) com [fonte compartilhada](dados/palco.js). Painel combina Alvo tátil e Contraste. Resposta combina Orçamento de movimento e Trajetória de partícula. A prova do PLAYER inclui 39 medições de largura e 720 comparações com o catálogo. Execute `python -B gerar_palco.py` para gerar os contratos.

## Cais

[Seis módulos ativos](dados/player_cais.json) com [fonte compartilhada](dados/cais.js). Tecelagem combina Sarja e Acabamento. Manopla combina Extensão e Transição. O PLAYER valida a repetição de 1.024 pontos e a coincidência temporal entre extensão e impacto. Recrie os contratos e as provas com `python -B gerar_cais.py`.

## Ferro e Bruma

[Seis módulos ativos](dados/player_ferro.json) usam a [mesma fonte do PLAYER](dados/ferro.js). Passada combina Apoio e Joelho para posicionar a bota em duas fases de marcha. Riposta testa o Setor de corte antes de aplicar a Janela de guarda. Cada passo de defesa equivale a 1/60 de segundo. Recrie os contratos e provas com `python -B gerar_ferro.py`. A base registra os resultados de 45 encontros com modos variados e o controle por inatividade.

## Duas Margens · WEB-053

[Sequências de execução](dados/player_margens.json) e [fonte portátil](dados/margens.js). O supermotor Atuação combina tensão facial com articulação por classe de letra. O supermotor Contracena combina olhar e respiração com um aceno defasado em 380 ms para o ouvinte. O atraso é um ajuste expressivo experimental. O PLAYER compara 360 entradas por supermotor e preserva o histórico no grafo. Para gerar as provas, execute `python gerar_margens.py`.

## Sal da Lua · WEB-008

[Sequências](dados/player_sal.json) e [funções](dados/sal.js). Máscara 3D compõe órbita e tensão labial. Duelo compõe estocada e absorção de impacto. As entradas normalizadas aceitam valores finitos entre 0 e 1. A saída chin está em metros e twist em radianos. Para repetir as provas execute `python gerar_sal.py`. O teste de paridade no PLAYER compara 600 casos por supermotor e outros 600 casos inválidos por supermotor.

## Orla de Âmbar · WEB-009

[Sequências](dados/player_orla.json) e [fonte](dados/orla.js). O supermotor Relevo de superfície aplica Pigmentação local e Fibra de âmbar. Reação em grupo combina Alerta orbital e Arrasto de mechas. As entradas são finitas no intervalo de 0 a 1. A saída de altura deve ser calibrada para a escala da malha. Para gerar as provas execute `python gerar_orla.py`.

## Vigília Boreal · WEB-010

[Catálogo](dados/player_vigilia.json) e [funções](dados/vigilia.js). Mímica orbital e labial coordena o arco das pálpebras com as comissuras. Coordenação de dupla combina urgência e prioridade de cura. As entradas estão entre 0 e 1. O jogo envia danger como indicador binário. Refaça as provas com `python gerar_vigilia.py`.

## A Guarda do Vale · WEB-051

[Catálogo](dados/player_vale.json) e [funções](dados/vale.js). Relevo facial anatômico combina o fechamento palpebral e a tração zigomática. Alfaiataria combina altura, rugosidade e tensão da fibra para os mapas de tecido. As entradas variam entre 0 e 1 e os deslocamentos faciais usam milímetros. Para refazer as provas execute `python gerar_vale.py`.

## Cartas do Estuário · WEB-011

[Catálogo](dados/player_estuario.json) e [funções](dados/estuario.js). Folga cervical combina Decote elíptico e Desnível frontal. As medidas estão em milímetros na escala dos retratos do PLAYER. Retrato fotométrico combina Sombra submentoniana e Luz bilateral. As relações de luz são parâmetros artísticos derivados de amostras de retratos. Para refazer os testes de fábrica execute `python gerar_estuario.py`.

## Fala e movimento · WEB-051 e WEB-011

[Catálogo](dados/player_revisao.json) e [funções](dados/revisao.js). Articulação labial combina arco do lábio e abertura silábica em milímetros. Movimento de combate interpola o percurso e o golpe em fases separadas. A fala é aproximada pelo texto. Verifique a abertura e o fechamento da boca, a passagem dos personagens e a coerência do mapa antes de aprovar uma cena. Execute `python gerar_revisao.py` para repetir as provas.

## Farol de Âmbar · WEB-012

[Catálogo](dados/player_farol.json) e [funções](dados/farol.js). Vigia do farol limita o alcance e ordena os invasores pelo avanço. Tiro de área calcula a altura normalizada e o dano radial do morteiro. Repita as provas com `python gerar_farol.py`.

## Campanhas WEB-013, WEB-047 e WEB-050

[Catálogo](dados/player_trinca.json) e [funções](dados/trinca.js). Impacto protegido combina força e cobertura. Celeiro calcula produção e estoque com teto de 200 unidades. Repita as provas com `python gerar_trinca.py`.

## Baía das Acácias · WEB-014

[Catálogo](dados/player_alameda.json) e [funções](dados/alameda.js). Ocupação urbana limita as casas abastecidas. Drenagem urbana calcula o excedente pluvial após retenção nos jardins. Os coeficientes são ficcionais. Execute `python gerar_alameda.py` para refazer as provas.

## Sítio das Andorinhas · WEB-015

[Catálogo](dados/player_safra.json) e [funções](dados/safra.js). Quatro motores simulam chuva, umidade, calor e maturação. Os dois supermotores combinam essas regras para irrigar e avançar um dia na horta. Os ciclos são simplificações para o jogo. Execute `python gerar_safra.py` para refazer as provas.

## Oficina das Marés · WEB-016

[Catálogo](dados/player_oficina16.json) e [funções](dados/oficina16.js). Transferência na doca verifica a liberação da peça e a disponibilidade do próximo trecho. Ritmo da doca calcula o tempo médio por entrega para o pedido. Execute `python gerar_oficina16.py` para refazer as provas.

## Correio das Brumas · WEB-017

[Catálogo](dados/player_bruma.json) e [funções](dados/bruma.js). Deriva costeira soma deslocamento lateral e vento. Subida em curva combina o comando vertical e a perda quadrática por inclinação. São regras de pilotagem assistida de um jogo. Execute `python gerar_bruma.py` para refazer as provas.

## Barcas do Açor · WEB-048

[Catálogo](dados/player_barcas.json) e [funções](dados/barcas.js). Embarque insular calcula passageiros atendidos e fila restante conforme a capacidade da linha. Resultado da linha desconta a operação da receita de bilhetes. Os valores são fictícios. Execute `python gerar_barcas.py` para refazer as provas.

## Refúgio da Neblina · WEB-018

[Catálogo](dados/player_neblina.json) e [funções](dados/neblina.js). Exposição na trilha combina chuva e proteção. Reserva de insumo verifica quantidades normalizadas e calcula o saldo de cada material. A aplicação só confirma a receita completa. Os valores térmicos são fictícios. Execute `python gerar_neblina.py` para refazer as provas.

## Lavra assistida · WEB-018

[Catálogo](dados/player_lavra.json) e [funções](dados/lavra.js). Os motores Rendimento da pedreira e Espaço de mineração calculam produção e capacidade. Lavra assistida escolhe o menor valor. Refaça as provas com `python gerar_lavra.py`.
