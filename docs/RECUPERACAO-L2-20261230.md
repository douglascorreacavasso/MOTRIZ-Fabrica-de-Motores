# Recuperação de 14 contratos L2 órfãos

Referência preservada: [candidato/l2-01-visual, commit b9bdef5](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores/tree/b9bdef5eb8a10a147aa27f159ee3961c868ce7de/experiencias). O inventário comparou slug canônico, nome e blob Git exato contra 599 contratos instalados e as dez referências públicas main + PRs #1–#9; sem colisões exactas. Catorze contratos com implementação própria foram recuperados no layout canônico `motores/<slug>/0.1.0`; demais experimentos sem contrato não são contados.

Cada diretório guarda o contrato e motor.py originais por referência ao blob intacto. Os recibos históricos e manifestos de fonte originais estão em evidencias-origem; os demais arquivos de experiências continuam intactos no commit original, identificados pelo SHA em estado_recuperacao.json. Não foram incluídos módulos auxiliares externos sem licença/proveniência confirmada. Nenhuma modificação do catálogo instalado, seeds, allowlist ou código dos consumidores; sem ativação automática.

| Candidato | Categoria | Estado e dependência |
|---|---|---|
| Mapa de calor e bordas (`mapa-de-calor-e-bordas`) | visao | Pendente: `ota.surface_observation`, `ota.qualidade3d`, `nitidez3d`, `iris.core` |
| Mapa de calor do erro (`mapa-de-calor-do-erro`) | visao | Pendente: `comparar_capturas` |
| Rastreio de objeto (`rastreio-de-objeto`) | visao | Pendente: `rastreio3d` |
| Contorno de objeto (`contorno-de-objeto`) | visao | Pendente: `iris.core`, `contorno`, `regioes3d` |
| Rastreio geométrico (`rastreio-geometrico`) | geometria | Pendente: `linhas`, `modelagem`, `metric_rules_v18` |
| Replica 3D por angulos (`replica-3d-por-angulos`) | geometria | Pendente: `contour_observation`, `scan3d.reconstrucao` |
| Filtros em camadas (`filtros-em-camadas`) | visao | Pendente: `iris.core`, `background_v14` |
| Manequim de movimento (`manequim-de-movimento`) | animacao | Pendente: `rastreio3d`, `linked ÂNIMA input as defined in source` |
| Fonemas e entonacao (`fonemas-e-entonacao`) | audio | Pendente: `sinal_fonemas`, `sinal_entonacao` |
| Ritmo da fala (`ritmo-da-fala`) | audio | Pendente: `sinal_entonacao`, `orfeu_sinal` |
| Medidor de audio (`medidor-de-audio`) | audio | Pendente: `orfeu_sinal` |
| Medidor de video (`medidor-de-video`) | video | Pendente: `criticos_puros`, `rastreio3d opcional` |
| Medidor de imagem (`medidor-de-imagem`) | visao | Pendente: `comparar_capturas`, `cis_cor_texto`, `nitidez3d` |
| Tour Guiado (`tour-guiado`) | utilidade | 6/6 fábrica, 10/10 executor EXE instalado |

Treze dependentes possuem contratos e implementações de integração, mas não são executáveis independentes no pacote atual. Recibos históricos aprovados em laboratório não se confundem com prova nativa reproduzida nesta restauração.

Tour Guiado: prova nova no serviço Fabrica.registrar/Fabrica.provar 6/6, dois exemplos 100%, 300 estresse; executável instalado MOTRIZ 0.5.1 (SHA 6d30fcf9519726929e9e5116cfcb3647b2549b22c15c182b65a5739928b13dff) 10/10 fixtures incluindo limites e entradas inválidas. Motor candidato, 0 ativa. Roteiro estático, não controla interface ou sistema.

Delta do instantâneo auditado anterior: +14 slugs únicos na biblioteca canônica, todos candidatos, apenas 1 comprovado independente nesta rodada; não somar aliases, variantes de versão ou provas como motores novos. A união anterior de 587 slugs local/público (pré-recuperação) passa a 601 nessa mesma base, sem contar alterações simultâneas não auditadas.
