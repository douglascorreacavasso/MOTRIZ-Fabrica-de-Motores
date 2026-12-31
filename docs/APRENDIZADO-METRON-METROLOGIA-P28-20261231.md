# Aprendizado P28 — metrologia educacional / MÉTRON normalizador

O motor existente MÉTRON (slug metron 0.1.0, número/texto/grafo) é distinto da aplicação candidata METRON METROLOGIA. Não renomear, substituir ou publicar uma versão duplicada desse motor.

**Reuso comprovado:** `p_num.py:media/desvio_padrao` da instalação verificada SHA-256 `bdc9e1558b82b4bbddf2140ded58c7a3eea8ed59daa2efadd11923d2b74be026`, executado apenas em memória após pin. Fixture [1,2,3] → média 2, desvio amostral 1 e u tipo A da média 1/√3 ≈ 0,57735 sob pressuposto explícito de repetições independentes e mesmas condições. O normalizador não implementa unidade, calibração, rastreabilidade ou incerteza completa; não alegar que seu desvio padrão é incerteza total.

Consumidor P28: 24/24 testes em registros fictícios. Se há correlação, propagação linear de duas entradas exige covariância válida; ausente/contraditória → inconclusivo. Temperatura usa offset só no valor, não no u padrão. Validade/calibração, unidades, faixa com incerteza e conflitos temporais são verificações separadas. Nenhum valor medido real, certificação física, laboratório, diagnóstico ou segurança comprovados.

Fixture QA SHA-256 `5e820c228c5f4b951197c7c3cb7a3df23953e104eacbfc02d127ba136477d158`: 3 instrumentos fictícios, 2 declarações de referência, 6 leituras (3 calculadas declaradas, 3 inconclusivas). O candidato TÁTIL forneceu 4 canais virtuais pendentes unicamente de referência de tempo/calibração; não foram promovidos a leituras metrológicas datadas. 
Referências [JCGM GUM](https://www.bipm.org/documents/20126/2071204/JCGM_100_2008_E.pdf) e [VIM rastreabilidade](https://jcgm.bipm.org/vim/en/2.41.html); hash de documento não prova cadeia física de calibração. 
Nota de aprendizado somente; nenhum código, versão, registro ou perfil MOTRIZ alterado; nenhum instrumento acionado. A equivalência automática entre fonte local pinada e branch remota não foi alegada.
