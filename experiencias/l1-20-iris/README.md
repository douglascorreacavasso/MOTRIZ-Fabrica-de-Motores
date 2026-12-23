# L1-20 ÍRIS — módulo CPU real, candidato de visibilidade
Fonte OTA pin 0e9af15531e237f4c58d2c7091f22c24a159bd4a, modulos/iris/iris/core.py e __init__.py, hashes no recibo. OpenCV sistema 4.13.0, 89 arquivos RECORD com SHA conferidos, NumPy 2.5.5 auditado em E. Nenhuma instalação ou pesos SAM2. Apenas quadrados geométricos 64x64 próprios, sem fotos/pessoas.

Segmentação inicial IoU/Dice 1. Cinco quadros com objeto: IoU 1 com fluxo base e candidato; SEGUIDOR N0 1→0,984375. No quadro sem objeto, fluxo original deixou 196 pixels fantasma, IoU 0; SEGUIDOR indicou ausente, candidato zerou máscara, IoU vazio 1. Entrada RGB inválida rejeitada. Gate positivo do microcenário; não prova reidentificação, generalização a cenas reais ou interface. Nenhuma ativação.
