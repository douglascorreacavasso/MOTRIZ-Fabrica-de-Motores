# Pesquisa tecnológica ampliada — 17/12/2026

Seleção por complementaridade, não por quantidade de bibliotecas. Fontes primárias públicas consultadas; nenhuma dependência abaixo, exceto o núcleo Python/SQLite já existente, foi incorporada nesta rodada. Verificação de licenças, versões, compatibilidade e dependências transitivas é condição para distribuição futura.

| Fonte | Contribuição | Integração proposta / verificação |
|---|---|---|
| [River — ADWIN](https://riverml.xyz/latest/api/drift/ADWIN/) | Mudanças em fluxo | Adaptador ADWIN comparado com janelas fixas; falso alarme e atraso |
| [River — validação progressiva](https://riverml.xyz/latest/api/evaluate/progressive-val-score/) | Predição antes de aprender, rótulos atrasados | Benchmark cronológico sem vazamento |
| [Avalanche](https://avalanche.continualai.org/getting-started/alpha-version) | Replay, EWC, LwF, GEM, métricas de retenção | Worker neural opcional, comparar estratégias com mesmo orçamento |
| [MOA, University of Waikato](https://moa.cms.waikato.ac.nz/details/) | Árvores adaptativas e avaliação de fluxos | Referência JVM isolada, não dependência obrigatória |
| [Livro Machine Learning for Data Streams](https://book.moa.cms.waikato.ac.nz/chapter_6.html/) | Avaliação por janelas e fluxo | Protocolo de avaliação temporal |
| [scikit-learn](https://scikit-learn.org/stable/computing/scaling_strategies.html) | Estimadores partial_fit | Baseline independente do River |
| [Vowpal Wabbit](https://vowpalwabbit.org/tutorials/contextual_bandits.html) | Bandits contextuais | Seleção de estratégias em sandbox, recompensa e propensão registradas |
| [Flower](https://flower.ai/docs/framework/) | Aprendizado federado | Fase tardia, modelos compatíveis; agregação segura e privacidade avaliadas separadamente |
| [OpenML](https://docs.openml.org/benchmark/) | Tarefas e divisões comparáveis | Benchmark local com versão e licença; nenhum resultado enviado |
| [MLflow](https://mlflow.org/docs/latest/model-registry/) | Registro e ciclo de versões | Adaptador opcional de experimentos locais |
| [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) | Governança de risco | Mapear, medir, gerir e auditar riscos; não constitui certificação |
| [Wang et al., IEEE TPAMI 2024](https://pubmed.ncbi.nlm.nih.gov/38407999/) | Estabilidade/plasticidade, generalização | Avaliar retenção e capacidade de adquirir competências distintas |
| [Dohare et al., Nature 2024](https://www.nature.com/articles/s41586-024-07711-7) | Perda de plasticidade em redes profundas | Experimento isolado com reinicialização seletiva, não ativar em produção |
| [Jiang et al., 2025](https://www.sciencedirect.com/science/article/abs/pii/S0957417425023577) | Taxonomia de métodos de aprendizado contínuo | Matriz de experimentos visual, replay e isolamento de parâmetros |

## Cruzamento e ordem de adoção
1. River + SQLite + avaliação temporal: menor custo e interface estável para dados tabulares.
2. scikit-learn + MOA: competidores independentes, sem duplicar o núcleo; medir desempenho e consumo.
3. Avalanche + PyTorch + Deep River: workers separados para visão, áudio e redes profundas. Replay e EWC como candidatos, nunca promessa de retenção completa.
4. MLflow + OpenML: rastreabilidade e comparações reproduzíveis; armazenamento local por padrão.
5. Flower + mecanismos de privacidade: somente após contratos e testes de isolamento; federar não garante privacidade.
6. Vowpal Wabbit + métricas de recompensa: aprendizado de seleção de estratégias em laboratório, não decisões irreversíveis.

Candidatos herdados para pesquisa adicional: Qdrant/FAISS (memória vetorial), DuckDB/Parquet (analítica), DVC (dados e modelos), PEFT (adaptação), ONNX Runtime (inferência), Optuna (otimização), CORe50 (visão). Não confundir recuperação de memória com treinamento de pesos, nem transferência de registros com transferência neural.
