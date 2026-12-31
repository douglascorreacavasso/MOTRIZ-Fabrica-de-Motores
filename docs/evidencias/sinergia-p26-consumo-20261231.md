# Consumo estatístico SINERGIA P26: evidência sintética

O consumidor civil independente reutilizou três funções fixadas em fontes do MOTRIZ: MÉTRON p_num.py blob 237de96fa197bbcf478cb3c847c417d525f180ba (média/desvio amostral); VEREDITO p_estat.py blob 62b775bc07ae8f6c42b323d2b34e5ce82078e119 (BH exploratório); HEUREKA core.py blob cacaf1463a0ffb0fa3306f3d52ec59297a867fdc (RMSE de holdout). Reuso efetivo testado, arquivos originais permanecem sem alteração.

Contraste AB contínuo por bloco completo: 11−10−01+00. Bloqueio para unidade distinta, célula ou observação duplicada, NaN e combinação ausente; exclusão explícita e denominadores publicados. Holm confirmatório foi aplicado pelo consumidor, pois BH não é garantia de controle FWER. Intervalos t Bonferroni simultâneos sob pressupostos de independência e normalidade aproximada; teste Holm e intervalo Bonferroni têm limiares distintos. Variância zero só descritiva, sem p fictício. Inconclusivo não é equivalência.

QA consumidor: 30/30 unitários, 9/9 smoke desktop oculto; 4 cenários ×50 seeds comuns ×64 blocos. Oráculos NumPy OLS e SciPy ttest_1samp independentes bateram com implementação. AB nulo/aditivo: 1/50 falso positivo e 49 inconclusivos; positivo verdadeiro +3: 50 positivos, média +3,01033; negativo verdadeiro -3: 50 negativos, média -2,98967. IC Bonferroni incluiu verdade em 50/50 de cada cenário; isso não prova cobertura universal. Mesmas sementes não são provas independentes entre cenários. Nenhum dado real; nenhuma intervenção, controle de equipamento ou alegação causal. MRC e ATLAS não chamados.

Manifesto do consumidor: c6da1545c385f1bfac075166c5acb9705b6f425814d415a5089e145ff2c78cb2. Este commit contém somente aprendizado sanitizado, não fonte do programa novo nem dados, perfis ou ativos.
