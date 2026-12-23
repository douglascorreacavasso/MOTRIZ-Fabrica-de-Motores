# Reabertura de fontes L1-10 MATÉRIA e L1-18 ATLAS

Consulta adicional de proveniência, não reclassificação nem ativação. Matriz anterior: 13 descendentes declarados em MATÉRIA, 15 em ATLAS (não somar: sobreposição). Foram pesquisadas rotas alternativas de evidência, sem descartar fontes históricas, sem criar núcleo substituto.

## ATLAS L1-18

A entrega histórica do autor especifica 298 arquivos no pacote `ATLAS_0.6.0_Pacote_Local.zip`, SHA256 informado:
`117ae2391566e67f6853a8417cedc7bfe0fcd1bff332663d4e94b2905ee92295`.
O bundle `ATLAS_0.6.0_Historico.bundle` deveria conter commits locais abreviados 1a71e79 (snapshot importado 0.5) e 3d5570f (desenvolvimento 0.6), tag v0.6.0; não é histórico original anterior. Hash do bundle ainda não disponível.

* [Commit conector Infinity](https://github.com/douglascorreacavasso/-Arquiteto-Infinity/commit/86532e647929523ae9432ff88bc24083cbc81540): exatamente um arquivo `integrations/infinity_atlas.py`, previamente verificado. [Actions](https://github.com/douglascorreacavasso/-Arquiteto-Infinity/actions/runs/50124212409) do push terminou failure; API de artefatos retorna lista vazia.
* [Commit documentação](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/commit/0e6d080ee64cf8f2d2543441559a39f0ac3b0ebf): exatamente ATLAS.md; lista de workflows do push vazia.
* Busca adicional de artefatos originais/bundle/hash em biblioteca de entregas não encontrou arquivo acessível. Inspeção por metadados em diretórios de projetos explicitamente delimitados não identificou candidato. Esses resultados não provam inexistência em locais não examinados.

**Gate ainda bloqueado.** Necessário recuperar ZIP exato ou bundle com hashes e refs. Verificar hash literal antes de abrir ZIP, validar caminhos e manifesto, verificar refs/tag no bundle, auditar fonte e executar pequena prova offline determinística de um problema benigno de alocação e de problema inviável, sem executar instaladores. Conector Infinity e MÊTIS restrito não substituem os 14 motores/tipos de ATLAS. Sem teste adicional de motor sem fonte.

## MATÉRIA L1-10

Entrega histórica aponta `MATERIA-v0.6-codigo-local.zip` e `MATERIA-v0.6-codigo-local.sha256`; afirma preservação 0.5, mas não fornece hash literal. Somente entrega original com manifesto/hashes permite confirmação. Busca adicional por pacote de versões anteriores e arquivo de hash não localizou cópia acessível; sem presumir delta íntegro.

* [Commit documentação](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/commit/dcfc6963e12e33ead565b98eab3ed0bfbf30693a): apenas MATERIA.md; não há workflow push registrado nesse commit.
* A matriz registra CAMADA 0.1.1 restrito, não equivalente ao núcleo MATÉRIA. Nenhuma fonte nativa 0.6 foi localizada nos caminhos de projeto examinados por nome.

**Gate ainda bloqueado.** Recuperar pacote e arquivo SHA256 originais, auditá-los e conferir presença da base, fontes dos módulos FEM e dependências. Depois executar prova offline de malha virtual simples com referência analítica, parâmetros inválidos e convergência de malha. Sem simulação física certificada, sem fabricação parciais, sem substituição de CAMADA ou outros cálculos por MATÉRIA. 

## Resultado

0/2 núcleos recuperados; 2/2 checkpoints concretos de recuperação. Nenhum novo teste de núcleo, nenhum produto ou receita promovida. Recuperação exige fonte autoral existente e verificação de origem; alternativa de apoio já testada permanece limitada. As consultas de metadados dos repositórios e das entregas não substituem a recuperação dos bytes. Nenhuma execução de binários, alteração de arquivos de produção ou instalação. 
