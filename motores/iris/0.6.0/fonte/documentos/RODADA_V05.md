# ÍRIS Studio V0.5.0 — rodada de desenvolvimento 17/12/2026

## Continuidade e PTSA
Base: ZIP V0.4.0 preservado. Regressão inicial: 52/52. Implementação incremental em cópia isolada, sem alterar OTA/OCROTA/VOTRA. Falha reproduzida durante o desenvolvimento: variável do trimap sobrescrevia o cronômetro e causava TypeError na API; corrigida e coberta por teste. Novo teste de PNG de profundidade rejeita RGB/16 bits (evita conversão silenciosa); RLE limita fragmentação a 250.000 transições por região. Associação rejeita ambiguidades. Final: 80/80 testes pytest, sintaxe JS válida. 25 abas visitadas, sem erros JS registrados, 10 verificações de interação descritas no JSON. HTTP loopback testado separadamente via Python. Chromium bloqueou navegação loopback (ERR_BLOCKED_BY_ADMINISTRATOR); capturas e interações usam ponte Python `run()`, não teste integral da distribuição. Sem revisão independente, sem homologação final PTSA.

## Mudanças e limites
- Bancada 04: câmera via getUserMedia, permissão explícita, captura manual de um quadro e desligamento; cancela ao sair. Código conectado, não testado com câmera física nem permissão real.
- Bancada 08: associação geométrica/HSV/área entre dois quadros, margem de ambiguidade e IDs candidatos; ausência de correspondência não prova oclusão. Não substitui rastreamento de vídeo ou reidentificação após oclusão prolongada.
- Bancada 09: recorte anterior preservado; alfa contínuo aproximado por projeção RGB a partir de trimap de cinza PNG 8 bits (0/128/255) importado ou estimado. RGB do recorte é o RGB observado; não recupera a cor de fundo/figura em vidro ou cabelo. Sem PyMatting/ViTMatte.
- Bancada 10: mapa relativo PNG 8 bits alinhado pelo usuário, estatísticas por máscara, sem metros, calibração ou estimativa neural. Não há integração ativa OTA/VOTRA.
- Bancada 14: comparação de histogramas HSV com referência importada; não classifica conceitos, pessoas ou identidade.
- Bancada 17: rótulos revisados manualmente e exportação iris.annotation/1, sem treinamento.
- Bancada 20: até 100 descritores HSV rotulados e armazenados pelo navegador por ação explícita; consulta e exportação JSON e limpeza. API e renderização testadas; persistência efetiva não comprovada na ponte Chromium. Não há aprendizado neural.
- Bancada 23: contrato iris.regions/1 com dimensões, coordenadas XYXY half-open, RGB SHA-256, RLE alternado iniciando em zero e SHA-256 de máscara uint8. Exportação e leitura testadas. Sem consumidor externo conectado.
- Receita separada de build portátil Studio para Windows (scripts/build_studio_windows.ps1), não compilada. Não é instalador.

## Homologação pendente
SAM 2.1 real (pacote e pesos ausentes), CUDA, SAM 3/Grounding DINO, Cutie, PyMatting/ViTMatte, benchmarks reais DAVIS/LVOS, câmera física, oclusões longas, memória/treinamento neural, integração ativa com OTA/OCROTA/VOTRA e demais programas, testes em Windows limpo, instalador único, rollback e revisão independente. Não declarar V1.0. Nenhuma publicação de código nesta rodada: busca de IRIS sem resultados; criação de repositório indisponível no conector.
