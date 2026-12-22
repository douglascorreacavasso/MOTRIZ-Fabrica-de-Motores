# MOTRIZ laboratório neural, instalação paralela

O laboratório executa o catálogo e o grafo nativos em perfis de trabalho isolados. Não substitui o executável de produção, não registra versão sobre a instalação existente e não altera outros portáteis. Não houve homologação de EXE independente ou interface gráfica. O pacote é executado pelo Python local.

## Contrato
- `perfis/checkout/dados/motriz.db` e `perfis/instalado/dados/motriz.db` devem ser cópias SQLite consistentes independentes, marcadas em `perfis/<perfil>/perfil-laboratorio.json` com `perfil`, `copia_restaurada: true` e `contagens_origem` das dez tabelas nativas, com seus respectivos acervos versionados em `perfis/<perfil>/motores` e, quando existir, `motores_locais`. Não misture perfis e não use o banco original. O laboratório não chama a rotina nativa que registra itens de fábrica ao iniciar. Semeadura é legítima em perfil novo, mas não é uma migração para um perfil já restaurado e seria incompatível com o requisito de paridade.
- Exiba o catálogo nativo com `python -B -m motriz.laboratorio_neural --perfil checkout --modo servidor`. Escuta apenas em 127.0.0.1; valida Host/Origin e bloqueia todo POST. As consultas HTTP do laboratório não executam motores.
- Consulta neural explícita: `--modo neural` ou GET local `/api/lab/neural?experimental=1`. É sombra: não troca regras, pesos de produção, estado ou autorizações. Nenhum peso é salvo.
- Varredura: `--modo varrer --projeto NOME_DO_ESCOPO`. O nome precisa estar no escopo local com checkout Git direto e lista explícita de caminhos, sem execução de motor. Registra somente metadados nas três tabelas auxiliares; as dez tabelas nativas estão protegidas de alterações pelo processo.
- Desativação/reversão: interrompa apenas o lançador do laboratório e volte a usar o MOTRIZ atual, que continua intacto. Preserve a pasta paralela como cópia de trabalho; os backups consistentes foram guardados separadamente.

## Verificação
`python -B -m motriz.laboratorio_neural --perfil checkout --modo testar` usa porta efêmera no loopback, testa a página servida, o catálogo/grafo nativo, a consulta neural, o catálogo auxiliar e a rejeição de POST e Host inválido. Repita para `--perfil instalado`.
Os dois perfis restaurados foram verificados no Windows com paridade de todas as dez tabelas, cópia dos acervos com verificação de conteúdo, endereços HTTP reais de catálogo/grafo/diagnóstico, retorno à regra e bloqueio de execução. A checagem prévia reprovou quando o construtor normal acrescentou registros de fábrica na cópia; a versão final isolou o bootstrap e só foi instalada após a verificação.

O candidato não importa automaticamente dados de fontes externas. O mapeamento Godot é catálogo separado de referências a código com revisão, licença e estado, não módulos executáveis nem treinamento. Nenhum banco, modelo treinado em dados privados, configuração real ou caminho local é publicado.
