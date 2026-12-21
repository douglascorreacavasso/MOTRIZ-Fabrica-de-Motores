# CERBERUS Studio 0.3.0 — Segunda camada de execução

Base preservada: ZIP 0.2.0; não houve publicação ou acesso de escrita ao GitHub. Mantidas as 26 bancadas, o ícone e a paleta. O novo código foi construído sobre a base existente; não houve fork ou incorporação de código-fonte externo. O jsonschema e o Trimesh/NumPy são usados como bibliotecas locais opcionais.

## Novas operações
| Bancada | Realmente executado | Ainda não comprovado |
|---|---|---|
| 08 Instalação | Inspeção ZIP, caminhos, CRC, hash | EXE/MSI, instalação limpa, atualização e desinstalação |
| 09 Integração | JSON Schema local, documento candidato | Contratos de serviços ao vivo, Pact |
| 10 API | Subconjunto estrutural OpenAPI 3.0/3.1 JSON, operações e IDs | Validação integral OpenAPI, RESTler, Schemathesis, HTTP |
| 12 Desempenho | p95 (nearest rank) e taxa de erro a partir de amostras | Geração de carga, autenticidade de amostras, k6/Locust |
| 13 Persistência | SQLite deserialize em memória, integrity_check, foreign_key_check | Reinício e recuperação do aplicativo alvo |
| 14 Compatibilidade | Manifesto de runtime local | Matriz de Windows, navegadores e resoluções |
| 17 3D | OBJ triangular, faces degeneradas, componentes, fechamento opcional | Autointerseção e colisões; análise dinâmica de dobras |
| 24 Rollback | Conferência de pasta de backup com snapshot | Restauração, execução e rollback real |

Os oito novos validadores retornam controles PASS/FAIL/NOT_RUN, são salvos no histórico com JSON e HTML. Qualquer requisito obrigatório não executado impede aprovação. Nenhuma aprovação de release decorre dessas operações. Os resultados da comparação PNG e da importação JUnit anteriores continuam disponíveis, sem autenticação automática. Segurança (11), IA (18), longa duração (19) continuam em planejamento especializado; as demais têm operação inicial ou evidência, não implementação completa.

## Limites
- Não executa código do projeto importado; não faz chamadas HTTP a serviços do alvo; nenhuma ferramenta externa de fuzzing foi instalada nesta rodada.
- Arquivos locais de origem confiável; não é sandbox de segurança para entradas maliciosas. Limites de leitura e processamento são parciais. SQLite exige cópia fechada sem WAL/journal e Python com deserialize. OBJ exige triângulos, índices positivos, sem carregar materiais. JSON Schema não usa referências externas; não é um validador de todos os formatos. OpenAPI faz verificações de um subconjunto, não certificação. ZIP não extrai arquivos nem instala. Snapshot tem exclusões definidas pelo núcleo; não é backup completo de todos os arquivos.
- Planos anteriores das 8 bancadas alteradas são mantidos em studio-plans.json, sem reutilizar campos incompatíveis automaticamente; planos das demais são migrados para studio-plans-v03.json.
- Windows/instalador não compilados/testados. Receita Studio separada adicionada; a receita antiga continua disponível. Nenhum atualizador automático implementado.
- O PTSA original não foi fornecido, portanto a conformidade completa não pode ser aferida.

## Evidência da rodada
33 testes aprovados, 1 ignorado (Hypothesis indisponível). 26/26 telas visitadas no Chromium com transporte de teste conectado ao servidor local real; 8/8 operações novas acionadas pela UI com fixtures sintéticas; todos os resultados parciais ficaram INCONCLUSIVO. Autoteste JSON anterior repetido com 10.000 casos. Coverage de linhas: núcleo 96%, validadores 98%, total 61%; execução em subprocesso, GUI e JS não cobertos por esse indicador. Capturas não são mockups. Não foram testados projetos reais como ORIGAMI; as malhas são exemplos sintéticos.

## Próxima sequência de desenvolvimento
1. Executores com isolamento de processo e autorização de escopo, limites de tempo e memória; adaptação a pytest/Hypothesis e ferramentas de interface.
2. Validação de colisão e autointerseção em 3D; incorporar fixtures reais de ORIGAMI e XODÓ, mediante disponibilidade dos projetos.
3. Teste Windows em VM limpa, compilação e validação de EXE/MSI; instalação, atualização, desinstalação e rollback.
4. Conectores Pact, RESTler, Schemathesis, k6, OpenTelemetry, ferramentas defensivas e avaliações de IA; execução sob escopo autorizado.
5. Evidências vinculadas a versões, memória de regressão e integração com PTSA original; gate de release independente.
