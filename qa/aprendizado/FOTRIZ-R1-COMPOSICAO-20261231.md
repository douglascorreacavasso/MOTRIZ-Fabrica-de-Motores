# Aprendizado de composição real FOTRIZ R1 — 31/12/2026

Estado: evidência candidata para revisão, sem alterar catálogo/execução/learned graph do MOTRIZ. Não é código de FOTRIZ, que permanece pacote local do usuário. Dados estritamente sintéticos; nenhuma informação pessoal ou path privado.

## Experimento
Foram chamados os motores MÉTRON e VEREDITO 0.1.0 canônicos via executor.py do snapshot 0302b12885ff6f72f2771272a1f14b7f4150654e. Contratos separados e hashes de fontes/provas, dois workers limitados, convergência com oráculo independente de média/mediana/min/max/n e contrastes de proporção. Prova 12 execuções, 24 chamadas reais, todos outputs idênticos entre serial e paralelo. Medianas da rodada cloud: serial 178,1845ms e paralelo 106,3365ms, pico tracemalloc 2166KiB do executor; diferença ~40,3% em tempo, não generalizável. Saídas SHA256 6ed7dcbdba9e9d3536fdc9e3242af4e5541afc23d40d7601dc29aa0a3bb9aa0e e 3bc90e91cbfcec31e2151f109d313c355cdce873c3610965b794d1ff6a50bafb. 30/30 testes finais Linux e Windows (16 simulador R0 e 14 runtime; não são duas provas da mesma coisa), Windows runtime corrigido depois da primeira rodada.

## Regras candidatas transferíveis
1. Fixar versão, contratos, prova, arquivos/sha de binding; copiar snapshot e conferir sha novamente antes de iniciar. Nenhum motor arbitrário ou validação somente pelo nome.
2. Validar erro até saídas semânticas; sucesso do processo não implica sucesso de motor. Convergência só depois de receber todos recibos com hash e passar oráculo. Empate ou falta não autoriza promoção.
3. SQLite context manager faz commit/rollback MAS não fecha conexão. No Windows, isso fez os 14 testes de runtime falharem na limpeza com WinError 32, embora o trabalho lógico fosse concluído. Solução: contextlib.closing mais contexto transacional; ciclo subsequente 30/30. Testar fechamento real e limpeza em ambos SOs antes de aceitar prova.
4. Lease persistido/identificador de entrada e versão evita repetição e permite ver estado interrompido. Não reenviar automaticamente tarefa de efeito incerto.
5. Medição de subprocesso com tracemalloc não é RSS/VRAM do SO. Limitar carga e tempo; benchmarking real deve separar custo de startup e de execução dos motores.
6. Relatório de evidência deve distinguir R0 simulador DAG e runtime R1 real com dois bindings específicos. Não alegar orquestrador universal nem integração BIM/RIP/grafo ainda.

## Gate
Revisão por MOTRIZ/BIM/RIP, validar catálogo/contrato real, autorização, recurso e prova independente de composição. Para incorporar como aprendizado, registrar cada regra no grafo com origem hash, condição, contraexemplo, teste, revisão e estado candidate_for_review. Sem alteração automática de registros do catálogo ou promoção.
## Complemento QA desktop
Janela Tk 8.6 instanciada no Windows em estado withdraw, mantendo-a invisível durante todo teste; botão executou motores reais, bloqueou durante execução e apresentou recibos e status verified. Suíte Windows final 31/31, 2,237s. Não houve inspeção visual humana. Regra adicional: smoke nativo sem interferir no ambiente compartilhado deve validar estado do botão e recibos em fixture isolada, não apenas importar o toolkit. Manifesto de entrega SHA256 ab3509c32cc20aaff0454e9968509681bb6c3d8b81aca88f3d3188ff44fd14ac. Nenhum código do novo programa publicado.
