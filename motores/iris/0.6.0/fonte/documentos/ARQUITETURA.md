# Arquitetura e plano de produto — ÍRIS

## Missão e limites
Camada de atenção visual e segmentação compartilhada, independente do motor de reconstrução. Recebe RGB, prompts, vídeo e, futuramente, profundidade calibrada. Devolve máscaras, recortes, coordenadas, IDs temporários, evidência e qualidade. Não confunde segmentar com identificar semanticamente, estimar distância, reconstruir geometria ou reconhecer identidade pessoal. Nenhum monitoramento de pessoas sem autorização. Sem acesso remoto por padrão.

**ADR-001:** hospedar futuramente `ota/iris` no OTA; nesta entrega, pacote Python isolado `iris` para teste sem mudar o OTA. Publicação proibida nesta etapa. O OTA já contém `background_v14`, `rastreio3d`, `semantica3d`, `pipeline3d`, `memoria3d`, `surface_observation` e outros; contratos serão conciliados por adaptadores, sem duplicar nem substituir comportamentos. OCROTA já tem estrutura `programa/`, instaladores e scripts. Não foi realizada regressão nesses sistemas.

## Pipeline
Entrada autorizada → decodificação e orientação EXIF → validação de tamanho e coordenadas → seleção de perfil → motor de segmentação → refinamento → identidade temporária e oclusão → atenção visual → avaliação → exportação → memória de sessões. Para vídeo: janela com orçamento de memória, checkpoints, quadro de referência, propagação bidirecional e correções. Para profundidade: sincronização, calibração, projeção e unidade fornecida pelo produtor; nunca inventar escala métrica.

## Camadas
| Camada | Implementação local 0.1 | Meta futura |
|---|---|---|
| Entrada | imagem, vídeo por quadros | lotes, câmera com consentimento, codecs controlados |
| Segmentação | Otsu/componentes, GrabCut | SAM 2.1 validado, SAM 3/3.1 opcional |
| Prompts | caixa, pontos +/− | pincel, máscara, texto e exemplos, com backend explícito |
| Rastreamento | fluxo Farneback, IDs preservados | SAM temporal, reidentificação DINO, oclusão e perda |
| Atenção | contraste local | relevância por tarefa, novidade, movimento e incerteza |
| Contornos | contorno binário e RGBA | matting alfa suave, revisão manual |
| Geometria | bbox e área 2D | relações topológicas, profundidade externa |
| Exportação | PNG/JSON, hash RGB | COCO RLE, CVAT, JSONL por vídeo, integração glTF via MIMESIS |
| Memória | arquivos de sessão | SQLite, versionamento, correções, índices de características |
| Runtime | CLI/GUI CPU, adaptador neural | worker GPU, cancelamento, fila, limites, isolamento de falhas |
| Integrações | contrato de saída local | adapters por consumidor e SDK versionado |
| Avaliação | IoU, Dice | J&F, ID switches, recuperação, latência p50/p95, VRAM |

## Bancadas de produto
1. Imagem (atual): original, sobreposição, caixa, pontos, automático, exportar.
2. Vídeo (parcial): quadro e fluxo óptico, sem timeline ainda.
3. Atenção (parcial): calor por contraste; futura ponderação de pistas auditável.
4. Câmera (planejada): escolha explícita de dispositivo, indicador, parar/captura manual.
5. Contornos (planejada): zoom, pincel, desfazer/refazer, morfologia e alpha matting.
6. Oclusões (planejada): IDs, visibilidade incerta, retorno e confirmação humana.
7. Profundidade (planejada): importar mapa e calibração OTA/VOTRA, segmentar por planos e distância.
8. Comparador (planejada): lado a lado, custo, qualidade e diferenças.
9. Treinamento (planejada): conjunto anotado, divisão por sequência, correções, avaliação e rollback.
10. Experiências (planejada): SQLite, exportação e exclusão explícita.
11. Integrações (planejada): SDK local, contratos, permissões e saúde.
12. Validação (parcial via pytest): relatório, dados sintéticos e benchmark real a incorporar.
13. Aula (planejada): demonstração por etapas, explicação de limites e primeira execução.

## Estratégia de composição (não empilhar todos os modelos)
CPU clássico para preview e diagnóstico; SAM 2.1 para máscara por prompt; SAM 3.x ou Grounding DINO→SAM 2.1 para texto; DINOv2 para comparar descritores de regiões, não confirmar identidade; optical flow para quadros próximos; SAM vídeo para trilhas; matting para bordas translúcidas. Roteador escolhe conforme objetivo, disponibilidade e orçamento. Proposta de qualidade: combinar consenso apenas após teste comparativo contra modelo individual; conflitos permanecem explícitos. Em falha de memória, liberar cache/sessão, reduzir janela ou resolução e repetir com registro; não trocar motor sem avisar. Evitar instalar todos os runtimes juntos.

## Contrato V1
`iris.region-set/1`, dimensões originais (após EXIF), bbox xyxy semiaberto, máscaras binárias no mesmo tamanho, `object_id` local à sessão, `engine`, `model_score` opcional não calibrado, visibilidade, área e hash SHA256 dos bytes RGB. Sem inferência de categoria implícita. Para vídeo futuro: `session_id`, `frame_index`, `timestamp_ms`, `track_status` (observado/previsto/perdido), `prompt_revision`, `depth_source`, `quality_flags`. O contrato atual não representa todas essas extensões.

## Integrações planejadas
| Consumidor | Fornecimento | Retorno desejado |
|---|---|---|
| OTA | máscara, contorno, região válida | mapas espaciais e iluminação |
| OCROTA | silhueta e partes | erro de mimetismo |
| VOTRA | região 2D, tempo e ID | profundidade, calibração e visibilidade |
| CIS | máscara e recorte | correções de borda |
| CAIN/Autotelic | mapas de relevância e formas | prioridade e novidade |
| PLAYER/Studio Games | região e recorte | cenas e máscaras de referência |
| XODÓ | sub-regiões corporais | validação de articulação |
| MIMESIS | contorno e região | projeção e resíduos 3D |
| MRC/MNEMOS | características e correções | padrões e retenção |
| CERBERUS/ARGOS | métricas, evidência e falhas | cenários de regressão |

SDK Python inicial: `iris.core`, `iris.io`, `iris.sam`. Futuro serviço local opcional com loopback, autenticação, limites, isolamento, logs sem conteúdo sensível. Não disponibilizar endpoint público.

## Hardware e UX
Alvo 12 GB VRAM / 32 GB RAM: começar com Tiny/Small; Base+ e Large somente depois de medição; limitar vídeos e imagens, usar janela de quadros e offload. CPU garantida apenas para rotinas clássicas testadas neste ambiente; desempenho neural não medido. Interface atual Tkinter com ciano/violeta e painel escuro. Próxima interface: PySide6, layout redimensionável, atalho acessível, comparação, indicador de progresso, cancelamento, tema. Ícone SVG/ICO/PNG próprio; usar identidade idêntica no executável e portal. Windows: empacotar runtime clássico e runtime neural separado até compatibilidade confirmada; instalador único com upgrade, rollback, persistência e verificação de assinatura. Não disponibilizar BIN não validado.
