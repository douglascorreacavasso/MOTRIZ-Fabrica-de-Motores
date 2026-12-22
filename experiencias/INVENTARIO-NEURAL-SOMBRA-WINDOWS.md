# MOTRIZ — inventário incremental e triagem neural em sombra

Candidato de bancada derivado de `74c2aba`. Os modos nativos de classificar, registrar, comprovar, executar e extrair continuam com as regras existentes; nenhum motor é ativado automaticamente. O histórico está em SQLite e serve de referência: não apague, não reimporte a base sobre ela mesma e não rode uma extração total como migração. Este candidato não muda a versão instalada.

## Modelo
Redes do MNEMOS (`d647f302`, arquivo `mlp_reference.py` com blob `4129a041542d25306bed1f1905f0b5781dfb7869`, cópia exata): retropropagação com camada oculta tanh, saída logística, 8 unidades iniciais e máximo 32. Só o erro recente do treino pode liberar expansão, quatro unidades por janela, com novos pesos de saída inicialmente nulos. Treino em memória, sem serializar pesos ou incorporar uma rede que reprove.
A triagem usa somente veredito da prova, idade da versão à época da prova e quantidade de versões existentes naquela época. Projeto é chave de separação, não entrada; exclui os demais domínios. Um par motor/versão só entra uma vez e a reserva mantém grupos de projetos inteiros. A avaliação devolve só contagens/erros agregados e nunca decide se um motor passou ou roda. Com classe ou suporte insuficiente, não treina.

`python -B -m motriz.prioridade_neural --experimental CAMINHO_DE_BACKUP.sqlite3` abre a cópia somente para consulta; omitir o comando significa não usar o candidato. `python -B -m unittest discover -s testes -p test_prioridade_neural.py -v` reproduz os testes sintéticos. O CLI é opção de bancada; não foi integrado ao botão da interface.

## Resultados verificados no Windows em cópia isolada
- Modelo/controle: 3/3 testes. Em 12 grupos sintéticos, 160 exemplos de treino e 80 de reserva, 1.920 ajustes reais (8 unidades, nenhuma expansão por erro nesse ensaio). Brier do baseline empírico contextual: 0,0005668934; MLP: 0,0000014993. O fixture simples apenas verifica a mecânica de treino e não prevê qualidade real.
- Nas duas cópias Windows, o recorte civil aprovado só tinha três observações admissíveis, todas aprovadas, e o MLP registrou zero atualizações. Sem promoção ou ajuste de pesos na base do usuário.
- Comparação estática em cinco arquivos Git reais e autorizados (NexSQL e MNEMOS), sobre duas cópias descartáveis de bancos: nativo reanalisou 5/5 em cada passagem; índice 5/5 na primeira e 0/5 na segunda, com cinco reaproveitamentos. Editar um arquivo só na cópia refez uma análise; restaurar o conteúdo conhecido não refez nenhuma. Nenhum motor encontrado foi executado.
- As dez tabelas legadas foram protegidas contra escrita durante o ensaio; contagens e integridade ficaram iguais. Os backups e os originais foram conferidos e não foram publicados. No checkout Windows, o leitor por bytes foi adaptado apenas em cópia de teste para preservar o extrator local, que difere do GitHub. O ensaio não cobriu todos os programas, nem a interface ou o instalador.
