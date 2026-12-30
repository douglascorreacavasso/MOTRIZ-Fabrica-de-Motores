# Capacidades externas e motor local — rodada adicional

**Não são sete novas instalações.** Seis modos de transformação/intercâmbio são reunidos num fornecedor reutilizável; as variantes de assentamento por normal, ponto e maior face contam como uma família. Não há redistribuição de binário ou fonte AGPL, ativação de produção, conexão a máquina ou geração de G-code.

## Orca real (2.5.5)

`ferramentas/orca_geometry_worker.py`: biblioteca para consumidor externo com `Provider(appimage)`, que valida tamanho e SHA do pacote oficial, extrai em pasta temporária, aceita somente STL binário em memória de até 50.000 triângulos e um conjunto fechado de operações geométricas. Não afrouxa o executor MOTRIZ nem invoca o fatiador/serial. Retorna bytes do STL ou 3MF e relatório de auditoria; sem gravação permanente. Provas em `qa/PROVA-ORCA-GEOMETRIA-20261230.json`.

- Escala: cuboide 10×5×4→20×10×8 mm, volume 200→1600 mm³.
- Rotação: 90° no X→10×4×5, volume 200 mm³. Escala/rotação sem `--ensure-on-bed` deixavam Z parcialmente abaixo de zero; o worker inclui a operação de repouso e os testes confirmam a base.
- Assentamento: via normal e via ponto da face→4×5×10; maior face após rotação→10×5×4, Z na base; ponto fora de face recusado. São variantes do mesmo motor.
- Reparo: cubo aberto 10 triângulos e quatro arestas de fronteira; exportação sem reparo conservou o defeito. Reparo real produziu 12 triângulos e zero arestas de fronteira, volume assinado 8000 mm³.
- Intercâmbio STL/3MF: exporta projeto, relê 3MF, reexporta STL e audita a geometria real; cuboide preservou dimensões, 12 faces, volume 200.
- 14/14 controles (oito operações/controles positivos e seis recusas de entrada/ação), outputs temporários; não prova todas as geometrias.

## MOTRIZ nativo

`motores/malha-auditoria-topologica/0.1.0` é um motor próprio usado pelo worker. Calcula arestas de fronteira, não manifold, conflitos de orientação, faces degeneradas/duplicadas, volume assinado apenas em fechamento combinatório e dimensões. Arredondamento geométrico a 1 µm; não demonstra ausência de auto-interseções, cavidades sobrepostas ou aptidão física. 6/6 portões PTSA, 300 chamadas de estresse, candidato registrado e prova gravada via API assíncrona real em banco temporário; zero ativa.

## Prusa nativo (2.9.8 e 2.9.5)

`qa/provar_prusa_papeis.py` usa exatamente quatro arquivos oficiais de cada commit, compila o classificador nativo ExtrusionRole.cpp com C++17 em temporário e testa conversões de papéis sem gerar ou interpretar movimentos. Ambas passaram 21/21 controles (roundtrip de enum, compatibilidade Skirt, papel desconhecido, conversões de perímetro/ponte/preenchimento/suporte), e duas rodadas de labels foram idênticas. Prova do componente original, não do fatiador completo. Fonte/binários não copiados ao repositório. Funcionalidade separada do executor puro, sem promoção.

## Reexecutar

`python qa/provar_orca_geometria.py --appimage <cópia oficial hash-pinned> --report <arquivo temporário>`

`python qa/provar_prusa_papeis.py --current <checkout 2.9.8> --embedded <checkout 2.9.5> --report <arquivo temporário>`

Estas operações são somente de bancada: não integram a instalação atual Mesa3D, cuja atualização depende da homologação e aprovação. Nenhum resultado encaminha dados à máquina física.
