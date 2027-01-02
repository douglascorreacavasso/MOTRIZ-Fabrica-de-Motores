# Detector de deriva de esquema tabular R1

Lacuna verificada: o catálogo já contém FABRICADE-REGRAS-INGEST, que faz ingestão segura XLSX/CSV/JSONL/JSON; a proposta consultiva E de ingestão não foi contada como outro motor nem teve código reutilizado. Este motor próprio independente opera **após** ingestão sobre linhas em memória: infere obrigatoriedade de campo sobre todas as linhas, identifica campos novos, ausências, nulos novos e tipos inesperados, aceita variações de número inteiro/float e campos opcionais, abstém-se de base insuficiente. Não lê, grava, baixa ou altera dados. 

Provas reais: 6/6 gates MOTRIZ, 5 exemplos, 300 stress, exemplo no executor congelado instalado, 100 cenários independentes correctos; baseline ingênuo (comparar primeira linha) errou 40/100. Comparação limitada a cenários sintéticos de deriva, não homologação universal. Sem ativação nem código legado/privado. 
