# HEUREKA 0.4.0-alpha.1 — Rodada 04 (20/12/2026)
Autor: Douglas Corrêa Cavasso. Candidato em desenvolvimento, não homologado.
  
## Implementação
- Execução isolada em processo spawn com timeout, resultados finitos e validação de entrada.
- Modos auto (fallback apenas para indisponibilidade operacional), native (sem fallback) e fallback (offline).
- Preservação da API antiga benches.run. CLI: python -m heureka.cli dados.json --task symbolic --mode fallback. Para dinâmica: time e states (dois estados); causal: t, z, y e assume_dag=true. Matemática: x, y, iterations opcional.
- Treino 75% / teste 25% ordenados para matemática/dinâmica; diferenciação separada para evitar vazamento.
- Causalidade restrita a DAG explicitamente assumido Z→T, Z→Y, T→Y; efeito linear condicionado a confundidores medidos. Não descobre automaticamente DAGs, não prova causalidade.
- Versão, motor efetivo, razão de fallback, tempo e limitações identificados no retorno.
  
## Evidências
- 23 testes core aprovados; 3 nativos separados (skip deliberado no core).
- PySINDy 2.1.0: teste nativo aprovado; trajetória sintética de oscilador amortecido, RMSE derivada reservada ~5.49e-6.
- DoWhy 0.14: teste nativo aprovado; verdade sintética 3, estimativa 3.0403132151. Nenhuma validação causal externa.
- PySR 2.7.3: teste nativo aprovado; Julia 1.13.5, SymbolicRegression 2.7.2; equação x+x+x+2, RMSE 0 em 20 observações reservadas; primeira inicialização 141,6s.
- Logs reais em docs/logs. Workflow core Windows/Linux e science Linux com testes estritos, resultado remoto desta revisão ainda pendente.
  
## Continuidade
A interface V0.2 (24 telas e ícone) foi recuperada de ZIP da Biblioteca, mas ainda não conectada a este código. Pendentes: integração visual, validação científica real, instalador EXE/atualização/rollback, validação independente e Protocolo Universal. Não é release.
