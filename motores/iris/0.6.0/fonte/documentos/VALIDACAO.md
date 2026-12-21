# Validação e homologação

## Evidência atual
19 casos pytest executados em Linux, CPU, dados sintéticos. Cobrem GrabCut, segmentação luminância, caixa inválida, atenção, fluxo óptico, overlay, exportação, leitura, ausência de modelo, máscaras uniformes e métricas. Capturas reais geradas via Tk/Xvfb. Não equivalem a 19 ciclos PTSA nem provam robustez em fotos. Nenhum teste CUDA, Windows, SAM com pesos, vídeo real, câmera, regressão OTA/OCROTA ou auditor independente. Nenhum instalador compilado. O arquivo `evidencias/testes.txt` contém o resultado.

## Plano de benchmark antes da homologação
- 12 categorias × 1.000 casos alvo (não executados): objetos simples, complexos, sobreposição, transparência, iluminação baixa, reflexos/sombra, movimento, oclusão, múltiplos objetos, contornos finos, perspectiva, integração/regressão. Definir fontes e licenças; evitar duplicação e vazamento entre treino e teste. Separar por vídeo/cena, não apenas quadros.
- Dados sintéticos com ground truth para invariantes; DAVIS e LVOS para vídeo; fotos autorizadas para domínio do usuário. Desempenho por condição, não só média.
- Critérios propostos a calibrar: IoU mediana ≥0,85 em conjunto de referência simples; J&F ≥0,75 em vídeo de referência; zero sobrescrita e quebra de contrato; nenhuma regressão estatisticamente relevante frente ao baseline por categoria; relatar p50/p95, peak RAM/VRAM e throughput. Não constituem resultados.
- Casos extremos: EXIF, imagem vazia, arquivos corrompidos, caixa degenerada, todos os pixels iguais, queda de quadro, mudança de resolução, ausência de CUDA, falta de pesos, OOM, interrupção, dados privados, limite de disco, sessão concorrente. Testar Windows 10/11 limpo e atualização/reparo/rollback.
- PTSA: registrar identificador de caso, hipótese, seed, versão, ambiente, resultado, saída/hash, achado, correção, regressão e revisão independente. Sem contabilizar testes como ciclos automaticamente. Publicação bloqueada por ordem do autor.

## Rodadas futuras
R1 — robustez local, workers assíncronos, cancelamento, resize, testes UI e limites. R2 — SAM2.1 real Tiny/Small, compatibilidade Windows/WSL e métricas. R3 — vídeo multiobjeto, oclusão, benchmark e memória. R4 — conceitos e refinamento, profundidade, avaliação comparativa. R5 — adaptadores OTA/OCROTA/VOTRA e demais, regressão dos anfitriões. R6 — instalador único, migração, rollback, QA independente, licenças e homologação. Só publicar mediante autorização explícita.

## Limitações conhecidas
Rotinas da GUI bloqueiam durante inferência, não há cancelamento nem processamento em lote. Atenção é apenas contraste; Otsu pode errar com fundos/texturas; fluxo óptico não identifica oclusão nem reentrada. GrabCut pressupõe fundo e sementes adequadas. Sem estado persistente de vídeo, histórico de correções, máscara suave, API HTTP ou integração executada com outros programas. O adapter SAM não foi verificado em runtime. Não há autotreinamento. Exportação não é transacional diante de falha de disco. A pasta de saída é nova para evitar sobrescrita. Não foram revisadas todas as 25 seções do protocolo para homologação; este pacote é uma etapa local autorizada.
