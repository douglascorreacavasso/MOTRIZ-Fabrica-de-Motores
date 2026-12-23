# REFERENCIAL 0.1.0 — candidato Nível 0
Núcleo próprio, somente dados declarativos, sem processamento de sensor real, comando robótico, rede, arquivos ou integração Unity. Não é um calibrador físico, estimador de pose, fusão sensorial, reconstrutor de objetos ou validador de movimento real.

**Estado:** candidato fora da pasta de motores embarcados. Nível 0. Sem registro/ativação/instalação. Compare os contratos próximos antes de qualquer promoção. Nomes/IDs normalizados consultados nos 610 metadados federados sem colisão exata. PRISMA CORE observa sensores, BÚSSOLA trata orientação, ENCAIXE alinha geometria, BABEL traduz dados: este contrato transforma referenciais com covariância e verifica fechamento geométrico, de forma isolada; não reivindica invenção matemática mundial.

## Convenção
A aresta `origem → destino` recebe matriz de rotação 3×3 válida, translação 3 e covariância 6×6, unidade m ou mm explícita. Transformação `x_destino = R*x_origem + t`, mão direita, rotação própria det +1. Vetor de perturbação à esquerda na ordem [tx,ty,tz,rx,ry,rz], radianos e unidade de comprimento declarada da aresta. Normaliza covariância pela matriz diagonal de unidades. Covariância propagada a partir de arestas independentes via adjunto de SE(3), no caminho determinístico de menor número de arestas, sem combinar ciclos. A inversa usa o adjunto inverso. As matrizes devem ser simétricas PSD; não corrige entradas arbitrárias. Prova de fechamento geométrico compara cada aresta não selecionada à previsão do caminho em metros e radianos, com limiares declarados. Não é teste qui-quadrado porque os caminhos compartilham arestas. O grafo inteiro deve estar conectado, inconsistências resultam `resultado.aprovado=false`. Caminho reprovado não deve ser utilizado. Ponto transformado é nominal; a saída covariância é da pose, não covariância do ponto.

## Provas (somente sintéticas)
- Banco MOTRIZ real, commit b7d5206a0f1d61c960220101b72b2efe4ba90fc2, 6/6, 4 exemplos manuais, 300 chamadas, 3,35 ms média e 1 MB pico em exemplos pequenos.
- 200 geometrias planas verificadas por funções escalares independentes SE(2), além de checks analíticos de adjunto e unidade 3D; erro nominal máximo 1,33e-15 m na amostra (erro numérico de ponto flutuante, não precisão de sensor). 1.007 grupos de asserções e 23 negativas.
- Monte Carlo: 4.000 perturbações planares pequenas, residual transformado independentemente; cobertura nominal 95% esteve entre 94,325% e 95,1%; erro relativo da variância de 0,24% a 4,21%. Isso não certifica grande ruído nem todas as direções tridimensionais.
- Grafo limite de 64 nós/128 arestas/65 ciclos aprovados, 44,561 ms no cloud e heap Python 830.600 bytes. A leitura de tracemalloc não cobre RSS de todo processo.

`python -B benchmark.py`. Para repetir prova de fábrica, usar fonte oficial pinada em checkout isolado e `motriz.provas.rodar_provas(pasta)` sem abrir serviço/DB. Blobs verificados contrato 978752af4898415cc0e3d9a3db6a1899247edd1c, provas 0a3ffb1267024fb11fe751497df16eec16d40f1f, executor 158f395244927d7bbe4307f9152867607b27f71a, __init__ df43a8751fde231fc9c19b8b153064313dec7ca8. O executor original isola o processo, não é uma sandbox completa de FS; este código não usa I/O.

## Próximos gates
Revisar a independência/compatibilidade da covariância e o sentido do referencial na aplicação que consumir. Teste com pontos e referências autorizadas, medir cobertura e desvio em ambiente de laboratório, não inferir acurácia física das fixtures. Windows, integração L1, hardware e Unity ainda não comprovados. Nenhuma promoção automática.
