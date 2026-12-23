# L1 — checkpoint de revisão ordenada, não homologação integral

N0: 36/36 candidatos nativos, 216/216 testes, sem promoção. L1: 20/20 receitas examinadas em ordem, oito fontes insuficientes/bloqueadas, três alternativas rejeitadas por contraprovas, nove provas com módulos/consumidores reais em escopo limitado. Nenhuma integração produtiva ou ativação. Os gates positivos de fixture não implicam homologação, nem desbloqueiam automaticamente receita dependente. Para L2, verificar cada dependência e preservar status pendente/parcial se a fonte ou capacidade requerida não estiver validada.

| ID | Receita | Fonte | Decisão | Evidência |
|---|---|---|---|---|
| L1-01 | GÊNESIS | real | rejeitado | queda holdout -0,07445m; preservar V0.7 |
| L1-02 | ONÍRIA | ausente | bloqueado | fixture PROFETA passou, não consumidor |
| L1-03 | MORFOGÊNESE | ausente | bloqueado | fixture BIOMA passou |
| L1-04 | MNEMOS | real | advisory | mesma latência; River indisponível |
| L1-05 | HEUREKA | real fallback | candidato parcial | 3 causal +2 simbólica e negativas; sem PySR/DoWhy |
| L1-06 | CINÉTICA | ausente | bloqueado | contraprova IMPACTO; 0.1.1 candidato 9+6 checks |
| L1-07 | DÉDALO | delta sem base | bloqueado | fixture GARRA passou |
| L1-08 | PRÁXIS | real | rejeitado runtime | rotas iguais, latência muito maior |
| L1-09 | HEFESTO | ausente | bloqueado | fixture ESFORCO 7/7 |
| L1-10 | MATÉRIA | ausente | bloqueado | CAMADA primeiro plano; 0.1.1 42+6 checks |
| L1-11 | MIMESIS | parcial insuficiente | bloqueado | fixture LAPIDADOR 3/3 |
| L1-12 | ÂNIMA | Rig extraído HTML | candidato restrito | eixo único compressão 180→46, erro <3mm |
| L1-13 | ARGOS | real | candidato fixture | 8/8 toy, replay contraexemplo |
| L1-14 | MERCÚRIO | núcleo parcial | advisory não promover | 6/6 igual, SOSIA só agrupou três errados |
| L1-15 | PERSUAS estatística | módulo parcial | rejeitado | AND com VIGÍLIA perdeu deriva de contagens QA |
| L1-16 | ÁGORA | Book parcial | candidato fixture | mercado fictício, conservação e contraexemplo |
| L1-17 | TÊMIS | módulo parcial | advisory | teste flags sintéticas, baseline igual |
| L1-18 | ATLAS | só conector | bloqueado | fixture ESCALA 4/4 |
| L1-19 | CERBERUS | validadores parcial | candidato fixture | offline sintético, saudável inconclusivo |
| L1-20 | ÍRIS | CPU real | candidato restrito | fantasma 196→0 pixels; 5 quadros IoU=1 |

Correções N0 encontradas após provas originais: IMPACTO 0.1.1 candidato e CAMADA 0.1.1 candidato (branch candidate/l1-10-camada-011); nenhuma ativa. Evidências e código próprio em experiências; fontes-base originais de consumidores e catálogos privados não republicados. Não equivale a finalizar os níveis 1 a 7.
