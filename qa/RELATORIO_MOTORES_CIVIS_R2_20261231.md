# Segunda rodada civil
Três motores independentes 0.1.0 baseados nos conceitos publicados CHARNEIRA, ROBOFICINA estado-robos e MÉTRON. Não exigem rede, hardware nem bibliotecas externas. Não foram ativados.
* FAIXA DOCUMENTAL: classificação documental de medidas de objetos civis não críticos considerando incerteza declarada; estado dentro, fora ou indeterminado. Não dimensiona nem certifica segurança.
* CADERNO DE EVIDÊNCIAS: requisitos versus metadados de evidências e cobertura, identificação de duplicação e referência órfã. SHA-256 declarado validado apenas sintaticamente; arquivos não são acessados.
* CONTRAPROVA TABULAR: exercícios e simulações não físicas, compara valores declarados com tolerância absoluta/relativa; divergências individuais. Não cria simulações de hardware.

Provas cloud reais: `python -B qa/test_motores_civis_r2_20261231.py`, 22/22 testes, 0.038s. Comparativo: referência ingênua de tolerância aceita medição central 10,9±0,2 perante 10±1; FAIXA DOCUMENTAL corretamente classifica como indeterminada (intervalo observado cruza limite). Isto não é uma comparação com o código oficial dos motores pais.
Contrato MOTRIZ oficial via validar() e rodar(): 3/3 contratos válidos, 6/6 chamadas positivas/negativas. Medições pontuais: FAIXA DOCUMENTAL 0,075ms/267KiB; CADERNO DE EVIDÊNCIAS 0,472ms/291KiB; CONTRAPROVA TABULAR 0,035ms/229KiB. Não são benchmarks de escala.
Promoção somente após revisão por MOTRIZ. Não modificou main, Windows ou projetos.
