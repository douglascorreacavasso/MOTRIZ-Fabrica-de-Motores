# ÂNIMA Studio V0.6 — Rodada 1/5

Prévia experimental com código-fonte HTML/CSS/JavaScript autocontido: [ANIMA-previa.html](ANIMA-previa.html). Baixe o arquivo e abra localmente em navegador de computador. Não é instalador Windows ou release homologado. Licença de produto a definir pelo autor. [Captura dos dois GLB CC0 originais Kenney](captura-kenney.svg), produzida pelo rasterizador CPU da própria V0.6 (não é captura do navegador). A estrutura modular completa está no ZIP local entregue ao autor, não integralmente nesta pasta.

## Resultados
- Node: 46/46, baseline 38/38. Chromium: 13 abas, importação de dois GLB procedurais, retarget, relatório e navmesh; zero exceções finais.
- Importação GLB/glTF, skin, clipes e retarget de rotações; limites genéricos por nome, sem calibração anatômica ou root motion. Proporções diferentes no alvo procedural.
- Kenney Mini Characters CC0: originais de https://github.com/shorepine/kenney/tree/main/3d/mini-characters ; female-c (1322 vértices, 732 faces), male-a (1259, 723); ambos 7 juntas, 32 clipes. Testados com os módulos exatos da prévia no runtime JS do conector; walk, 7 juntas mapeadas, 6 canais de rotação, 22 amostras. Não foram incorporados os arquivos externos ao repositório. Fonte oficial: https://kenney.nl/assets/mini-characters .
- Cruzamentos estritos por quadro: origem procedural 90/121 (max 282 pares), destino 92/121 (max 313); limite x0,10: 92/121 (max 13); x0,03: 0/121 (max 0), 440 amostras limitadas, forte perda de movimento. Não é correção definitiva. Kenney origem 22/22 (max 658), retarget 22/22 (max 906), repouso 458/535 pares. Não passou na certificação; profundidade de autointerseção N/D. Controle de dois sólidos fechados 18/31, profundidade amostrada 0,14 unidade; após deslocamento 0/31, 0 unidade. Detector sem garantia de coplanaridade/CCD.
- Navmesh própria planar, 268 triângulos, corredor 25 triângulos, 14,778174593 unidades, rota verificada sem entrar no interior dos obstáculos. A* preservado, não há Recast nem locomoção contínua validada.

## Migração
Nome do repositório definitivo: ANIMA-Comportamento-e-Animacao. Preservar V0.4 e V0.5. Estrutura no ZIP: src/, assets/, tests/, scripts/, docs/, evidence-v06/, native-godot/ (candidato), index.html, ANIMA-previa.html, studio.html, README, CHANGELOG, manifestos e SHA256SUMS. Não publicar instalador fictício.

Próxima rodada: corrigir geometria e cruzamentos preservando animação, detector mais completo, profundidade/CCD, limites anatômicos por eixo e IK 3D, seguimento da rota. Gate de certificação reprovado.
