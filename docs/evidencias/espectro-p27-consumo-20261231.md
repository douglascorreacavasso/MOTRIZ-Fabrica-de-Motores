# ESPECTRO P27 — consumo numérico sintético de MÉTRON

O consumidor utilizou `media` e `desvio_padrao` de motores/metron/0.1.0/p_num.py, blob 237de96fa197bbcf478cb3c847c417d525f180ba, fonte pinada byte a byte. Medidas são descritores, não calibração ou instrumentação real. Unidade explícita preservada, PSD unidade²/Hz, espectro unidade². Nenhuma conversão implícita.

30/30 testes e 9/9 smoke desktop oculto; 36 senos matemáticos com pico conhecido e três métodos × quatro janelas, erro de pico 0 no grid usado. 100 estimativas de ruído (50 seeds ×2), erro Parseval máximo 1,11e−15. Welch reduziu variabilidade PSD no bin testado com custo de resolução. Nenhum dado externo, pessoa, áudio, transmissão, monitoramento ou hardware. MRC e SUTIL não executados por ausência de contrato aplicável verificado. ORFEU agregado foi reutilizado somente em sintéticos normalizados.

Aprendizado: estatísticas de amplitude não verificam escala temporal, janela ou instrumentação. Consumidor deve validar taxa por timestamp, unidade e máscara, manter PSD e espectro distintos, e não tratar interpolação/zero-padding como ganho de resolução. Não inferir causa física/aliasing a partir de amostras.

Manifesto consumidor 7788f3b4637bbb805152cf79c27984f6f8393955c733c43394db1f5fec5fe243. Apenas registro sanitizado, sem fonte do novo programa nem ativos ou dados pessoais.
