# HEUREKA 0.5.0-alpha.1 — Rodada 05 (20/12/2026)
Autor e idealizador: Douglas Corrêa Cavasso. Candidato alpha; não release.
 
## Interface e operações
Recuperado o protótipo original V0.2 da Biblioteca (24 bancadas, identidade/ícone). Interface em heureka/ui; index.html raiz permanece página de distribuição. Servidor local: `python -m heureka.server` (NumPy obrigatório). A interface apresenta motor efetivo, limitações e ID de evidência; modo offline é padrão. Os modos auto/nativo pedem autorização na interface para inicializar dependências.
 
24/24 bancadas conectadas a operações do backend no escopo alpha:
 
| Bancada | Operação executada |
|---|---|
| Central | Índice de investigações |
| Observatório | Resumo de observações |
| Dados | Validação e hash |
| Hipóteses | Hipóteses constante/linear |
| Matemática | PySR/fallback quadrático |
| Causalidade | DoWhy/OLS, DAG explícito |
| Temporal | PySINDy/biblioteca quadrática, série de dois estados |
| Experimentos | Plano fatorial randomizado |
| Física | Simulação ideal de queda livre |
| Contrafactuais | Contraste linear condicionado a DAG |
| Estatística | Estatística descritiva |
| Refutação | Resíduos e comparação com baseline |
| Reprodução | Reexecução interna offline e hash |
| Anomalias | MAD, sem exclusão automática |
| Generalização | Erros treino/teste |
| Vida Artificial | Wright–Fisher haploide simplificado |
| Inteligência | Benchmark de três modelos |
| Biblioteca Científica | Catálogo inicial de referências |
| Biblioteca de Falhas | Registro local de erros |
| Grafo | Proveniência dataset/evidência |
| Integrações | Presença de adaptadores |
| Metacognição | Checklist mínimo |
| Aula | Exercício de regressão |
| Relatórios | Exporta últimos 50 registros completos |
 
## Verificação
- 28 testes core aprovados, 3 nativos em suíte própria.
- Smoke real Playwright/Chromium: 24 de 24 operações via interface aprovadas, 24 registros exportados. Capturas reais de cada bancada, com dados de referência sintéticos, no pacote separado de evidências.
- HTTP local com token e restrição de origem, SQLite persistente; sem rede externa no backend HTTP.
- PySR, PySINDy e DoWhy executados diretamente na R04. Matriz de conectividade não equivale à implementação integral dos 28 motores previstos.
 
## Limitações
A interface é local (browser padrão), não aplicativo desktop empacotado. Bibliotecas científica e de falhas, contrafactuais, metacognição, vida artificial, inteligência e integrações têm escopo inicial. Não há descoberta causal automática, integração certificada com programas vizinhos, validação externa, instalador Windows homologado, updater ou rollback certificado. Dados SQLite não são sincronizados com terceiros.
