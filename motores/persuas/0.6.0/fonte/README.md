# PERSUAS 0.6.0 — código incremental (Rodada 1/5)
Autor: Douglas Corrêa Cavasso. Registro em 17/12/2026.
Esta pasta contém o módulo novo e o patch de integração com a versão 0.5.0; não é o projeto integral nem release Windows. O ZIP integral está na entrega local do ChatGPT. Para reproduzir: extrair a base 0.5.0, copiar persuas/round06.py à pasta persuas e aplicar git apply INTEGRACAO_06.patch a partir da raiz da base. Os hashes Git dos dois arquivos foram conferidos com a fonte local. O pacote completo inclui também testes, exemplos, imagens e documentação.

- A/B próprio: Fisher/SRM exatos (SciPy), posterior Beta, Bonferroni, guardrails, horizonte fixo. Mapeamento de configuração key/variations/weights do SDK GrowthBook para contrato agregado próprio; sem API/SDK homologados.
- Causalidade: DAG fixo sintético C→T, C→Y, T→Y; estratificação e placebo. Adaptador DoWhy não executado: dependência indisponível.
- Online: replay cronológico automático em transação de importação, SQLite, previsão antes de aprender; River.stats.Mean opcional não executado; fallback média incremental local comprovado. Sem pickle nem promoção automática.
- Comparação de criativos e auditoria do grafo; análise multimídia e otimização anteriores testadas.

## Resultados reais (dados sintéticos)
89/89 testes unitários aprovados (75 antigos + 14 novos); 27/27 telas renderizadas em Linux/Xvfb, novos fluxos gravados. A/B: 400/4000 vs 520/4000, diferença 0,03, p=0,0000297559721, SRM p=1, IC Newcombe ajustado [0,0140215,0,0460029]; posterior Monte Carlo 12000/12000 acima de zero, não certeza absoluta. Guardrail satisfação: 3600/4000 vs 3620/4000, diferença 0,005, limite -0,025, IC [-0,009888,0,019895], passou; decisão candidate_review, não aprovação de campanha. Causal: n=1600, verdade 5, ingênuo 10,21385, ajustado 5,14416, média 60 placebos 0,00403. Online: 336 linhas treinadas, 330 avaliadas, 6 cold starts; MAE 0,0364508 (3,64508 pontos percentuais). Tudo E0 sintético. Sem homologação Windows, SDK oficial, River, DoWhy, Meridian, Robyn, PyMC-Marketing ou licença integral homologada.

## Repositório próprio a criar
PERSUAS-Eficiencia-Comercial: raiz main.py, index.html, README.md, requirements-science.txt, requirements-optional-06.txt; persuas/, assets/, docs/, examples/, tests/, packaging/, evidencias/; futuros .github/workflows/ e Releases. Não subir dados reais, credenciais, DB, venv ou cache. Sem publicar instalador até homologação.
