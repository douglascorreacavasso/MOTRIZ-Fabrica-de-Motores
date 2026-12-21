# HEUREKA — Rodada 06 (20/12/2026)
## Benchmark histórico real
Manchas solares anuais, NOAA/NGDC (redistribuição statsmodels, domínio público conforme metadados), 309 observações 1700–2008. Pré-registro computacional: treino/desenvolvimento 231, teste cronológico 78 (1931–2008). Lag/regularização escolhidos apenas na validação interna. Previsão a um passo com passado observado, sem atualização dos coeficientes no teste.
 
| Método | RMSE teste |
|---|---:|
| AR ridge (lag 5, penalidade 10) | 22.8474 |
| Persistência | 31.7820 |
| Média de treino | 56.8461 |
 
Resultado: ~28,1% menor RMSE que persistência neste único benchmark. Não comprova previsão futura multi-passo, descoberta simbólica nem causalidade.
 
## Ruído sintético em trajetórias
Derivadas locais quadráticas com janela opcional 21, estimadas separadamente em treino/teste. 3 seeds por nível, avaliação contra derivada verdadeira em estados limpos reservados (não confundir com erro contra derivadas estimadas).
| Desvio do ruído | RMSE médio bruto | Suavizado |
|---:|---:|---:|
| 0 | 0.00002023 | 0.00128023 |
| 0.002 | 0.00171231 | 0.00131378 |
| 0.01 | 0.00861599 | 0.00235611 |
| 0.03 | 0.02725945 | 0.00600565 |
 
A suavização introduz viés sem ruído; mantida opcional. O método não garante melhora universal.
 
## Confundimento sintético
3 seeds cada com efeito nulo e efeito 3; OLS ajustado errou menos de 0,05 em todas; sem ajuste, erro ~1. Isso pressupõe confundidor medido e DAG fornecido.
 
## Estresse
100.000 pontos em regressão quadrática, erro de teste ~1e-15, 0,269s na execução registrada (tempo depende do ambiente). Logs JSON completos em docs/logs/R06-benchmark.json e dataset reproduzível em examples/real.
