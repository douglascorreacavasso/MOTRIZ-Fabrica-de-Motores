# Aprendizado P06: cena 3D sincronizada a eventos discretos

Separar simulação de apresentação. Um observador opcional recebe transições do mesmo DES, sem alterar o digest original. Replay conserva itens e capacidades e respeita eventos de mesmo instante; identidade de layout/chegadas/resultado vinculada ao stream. Visualização usa malhas XYZ e câmera, marcadores para itens ativos e fila, interpolação apenas de transferência no intervalo real do DES. A representação destacada não é colisão/oclusão física. Exportação OBJ com entidades identificáveis mais JSON de tempo/estado; não aciona impressora, CAD ou equipamento.

Prova exclusivamente sintética: 53 testes unitários (37 regressões), 14 smoke de interface (9 regressões), 200 digests de cenário iguais ao histórico, 250 resultados de comparação iguais, 44.705 transições e estado final conferido. O Canvas projeta geometria 3D, não motor OpenGL. Nenhum sistema físico, dados privados ou código de terceiros. 

SENTINELA de esteiras: DAG e contratos de fluxo declarados são precondições do modelo; não executor nem controlador físico.
