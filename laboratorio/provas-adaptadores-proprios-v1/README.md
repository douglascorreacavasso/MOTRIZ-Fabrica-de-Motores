# MOTRIZ — Banco de provas por adaptador (piloto V1)

Três adaptadores mínimos, cada um em **0.1.0 de bancada**, para código-fonte público próprio e entradas sintéticas. A execução usa `motriz.contrato.rodar` e `motriz.provas.rodar_provas` do MOTRIZ oficial, isoladamente. Não altera os três programas, não executa ações da receita fora da simulação, não instala dependências, não busca rede durante o teste e não toca o MOTRIZ do usuário, seu grafo, pesos ou catálogo. Somente copie as fontes fixadas para pastas descartáveis. O piloto não redistribui as fontes upstream; `fontes.json` fixa os commits e SHA-256 dos arquivos lidos.

| Adaptador de bancada | Operação nativa sob prova | Evidência forte local |
| --- | --- | --- |
| `lab/origami/0.1.0` | ORIGAMI `popup180.poligonos3D` + `cruzamentos` (ponte MOTRIZ/Python → processo Node efêmero) | Uma dobra V: 2 polígonos; duas separadas: 4 sem cruzamento; duas V sobrepostas na fixture: cruzamento (1,2). Teste discreto a 172°, não certificação de movimento contínuo, espessura ou contato. |
| `lab/receitas/0.1.0` | Fábrica de Receitas `receitas_v32.replanejar`, sem prior aprendido | Oráculo independente por relaxamento exaustivo em estados booleanos: custo ótimo 5 e 9 quando a ação é bloqueada. Sem plano é resultado válido; orçamento zero é inconclusivo. Não autoriza executar ações ou recomendar treino. |
| `lab/argos/0.1.0` | ARGOS `adaptive.investigate` com `World` e `Demo` nativos. O laboratório de campanha da R02 é referência de replay; não treina nem transfere memória. | Defeitos virtuais semeados: parede atravessada e placar negativo, ambos detectados e reproduzidos. Mundo limpo sem orçamento permanece inconclusivo. Até 12×12 e no máximo 110 ações; nada de alvos reais. |

## Prova executada

- Linux Python 3.12.16 e Node 24.24.0. Os **18/18 portões do Banco de Provas** passaram (6 por adaptador). Cada adaptador completou 300 chamadas seguidas, total 900 por rodada. Os testes próprios compararam **10 saídas funcionais exatas** e **12 entradas inválidas** (7 rejeitadas pelo upstream e 5 pela guarda explícita do adaptador), em ordem original e inversa. Não houve exceção de execução nem divergência nas fixtures. O placar textual parcial/flexível do Banco de Provas não substitui a igualdade exata do piloto.
- `classe=entrada_rejeitada` com `ok=true` do executor significa que a validação funcionou; `falha_execucao` significa exceção real (reprova). Um achado de colisão ou `failed` no mundo de teste do ARGOS é resultado funcional do detector; não é falha do adaptador. Ver `evidencia/recibo-sem-tempo.json` para operações, hashes e limites.
- No primeiro lote, médias locais por chamada de 121,94 ms ORIGAMI, 1,06 ms Receitas e 6,74 ms ARGOS. O valor ORIGAMI inclui abrir um Node por chamada; a memória registrada pelo Banco usa `tracemalloc` do processo Python e **não mede** RAM do Node. Não generalize para outros PCs/cargas.
- As duas rodadas em destinos novos reproduziram o recibo sem tempos **byte a byte**. Campo de duração vivo fica fora do recibo; os logs nativos da primeira execução são publicados separadamente. A contraprova com bytes diferentes do hash fixado foi recusada antes de criar a saída ou executar.
- A separação em subprocesso/tempo limite é parte do executor MOTRIZ, mas **não** é sandbox universal. Use somente as revisões e entradas próprias permitidas. Não há GUI, Windows físico, instalador, promoção de modelo ou vínculo com catálogo real nesta rodada.

## Reproduzir

Na pasta deste piloto, disponibilize cópias próprias das revisões em `fontes.json`, sem alterar o seu checkout em uso. Em `MOTRIZ` podem ser os quatro arquivos listados no manifesto, obtidos a partir do commit fixado; o resto não é necessário. Os três demais caminhos devem ser checkouts Git novos, nos HEADs exatos. Rode:

```sh
python -B rodar.py --motriz /copia/motriz --origami /copia/origami \
  --receitas /copia/receitas --argos /copia/argos --saida prova-a
python -B rodar.py --motriz /copia/motriz --origami /copia/origami \
  --receitas /copia/receitas --argos /copia/argos --saida prova-b
cmp prova-a/recibo-sem-tempo.json prova-b/recibo-sem-tempo.json
```

Cada saída precisa ser um diretório novo. Rodar grava contratos e recibos naquela pasta, nunca sobrescreve dados anteriores. Os arquivos `*-contrato.json` são os contratos de saída da bancada e não versões instaláveis. Remova ou ignore a pasta nova para reverter o laboratório; as fontes não foram alteradas.

## Identidade e registro futuro

O catálogo histórico de 516 itens não foi aberto nem usado como prova. No snapshot **público**, o registro extraído `fabricade-receita-receitas-v32/0.1.0` aponta para o arquivo `src/receitas_v32.py`, porém declara como função principal **`grafo_receita`**, diferente da operação **`replanejar`** testada. Localização de arquivo/nome semelhante é pista, não identidade. Nenhum destes recibos está anexado ao cadastro anterior.

Para vincular posteriormente: compare **repositório, commit, caminho, hash do arquivo e símbolo**, depois versão do adaptador, esquema e limites do contrato. Guarde separadamente hashes de entrada, saída e recibo, ambiente/caso e status do executor/resultado. Se houver empate de identidade, mantenha `lab/…` sem vínculo e peça revisão; se for a mesma função em outra versão, abra novo vínculo de versão com possibilidade de reversão. Grave primeiro em uma cópia do catálogo, confira leitura/repetição e preserve versões anteriores. Sem prova comparativa de ganho em reserva independente, não promover.
