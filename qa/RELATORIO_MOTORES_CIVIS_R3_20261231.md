# Terceira rodada: qualidade documental civil
- UNIDADE DECLARADA 0.1.0: normaliza dimensões explícitas de medidas documentais, sem operações mecânicas ou controle. Não dimensiona, não interpreta unidades desconhecidas.
- CATÁLOGO VERSIONADO 0.1.0: identifica retrocesso, remoção e mudança descritiva sem alteração de versão. Compara SemVer X.Y.Z estável numericamente.
- INTERFACE DOCUMENTADA 0.1.0: verifica correspondência documental de campos, tipos e obrigatoriedade e existência de descrição/exemplo para software civil. Não inspeciona implementação.

Inspirados em contratos de MÉTRON e fichas de identidades ROBOFICINA estado-robos. Implementações originais, sem dependência externa, sem integração automática.

## Evidência real
Cloud recuperado. `python -B qa/test_motores_civis_r3_20261231.py`: 24/24 testes, 0.027 s. Controle comparativo: baseline lexicográfico classifica incorretamente 1.10.0 versus 1.9.0; motor novo compara numericamente. Não é benchmark frente a motor pai.

Contrato e executor publicados no MOTRIZ: 3/3 validações, 6/6 chamadas (positivo e negativo por motor); medição pontual UNIDADE 0.085ms/278KiB, CATÁLOGO 0.248ms/251KiB, INTERFACE 0.153ms/260KiB. Sem validação física, instalação ou promoção.
