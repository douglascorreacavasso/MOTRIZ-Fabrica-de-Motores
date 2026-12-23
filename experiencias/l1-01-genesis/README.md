# L1-01 GÊNESIS — contraprova e decisão

Status: candidato rejeitado, não ativado. Fonte do consumidor existente GÊNESIS V0.7, origem registrada DOCUMENTA-O-BASE 02ed77a; SHA256 physics.py 22FE01AA7301D0A0713EACFC84666698AE509B83A9F8A19340E51E35BA812673. Arquivo original não redistribuído. CARDUME 0.1.0 motor.py SHA256 DADE930C93C32DB189DE13B24B679B27DF91A0FB33B1196A1B23E6AC38E6CCAA; ESCADA 0.1.0 motor.py SHA256 948A8F2A5ABC1D4DF86A5FF4B30B96874618B1FEEA77D7C37821C4681ECB6F25. N0 Windows 36 candidatos, provas isoladas, nenhum ativo.

## Variante 1
Duas sementes observadas em console antes da interrupção: seed11 baseline 0.6780591331909571 m, candidato 0.28588172686436364 m, delta holdout -0.3518274334102157 m; seed29 baseline 0.5581087835362988 m, candidato 0.5425084861094713 m, delta holdout -0.05322759068648453 m. Terceira não registrada, recibo não concluído. Não usar parcial como homologação. Candidato perdia metade do orçamento de seleção na análise de atrito.

## Variante 2: contraprova completa
Sementes pré-fixadas 113,137,173. 56 avaliações primárias +24 diagnósticas por braço e seed; baseline verificado bit a bit com rotina evolve existente; 4 avaliações de holdout por braço com atritos novos. 36 chamadas nativas ao MOTRIZ; CARDUME altera apenas 2/8 propostas, ESCADA seleciona atritos e escala limitada. Não implementa POET integral; referência estudada estaticamente no N0. Gate pré-fixado: média de holdout positiva, >=2 seeds sem regressão e média primária não-negativa. Não houve tuning retrospectivo.

| Seed | Delta primário m | Delta holdout m |
|---|---:|---:|
| 113 | 0.0013283491115122503 | 0.007869004826847659 |
| 137 | 0 | 0 |
| 173 | 0.0025021068455323148 | -0.23121994431782167 |

Média primária 0.0012768186523481884m; holdout -0.07445031316365801m; gate **REPROVADO**. Preservada V0.7. O pequeno ganho de treino não generalizou. Teste em física sintética CPU do consumidor, não interface nem instalador. Nenhum código externo executado ou pacote instalado.

Reprodução isolada: fornecer os três arquivos de origem pinados e o runtime MOTRIZ N0 previamente auditado/isolado, NumPy já verificado, Python -I sem rede; posicionar as pastas relativas segundo o adaptador. Não executar contra o perfil de produção. Este diretório contém somente os adaptadores próprios e dados sintéticos da experiência.
