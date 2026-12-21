# ÍRIS — Motor de Segmentação e Atenção Visual
**Versão:** 0.6.0, candidato local de desenvolvimento · 17/12/2026  
**Idealização e direção:** Douglas Corrêa Cavasso.  
**Estado:** código não publicado; documentação registrada no DOCUMENTA-O-BASE. Não homologado.

## Começar
Windows (Python 3.10+ e Tk instalado): extrair o ZIP e executar `executar_windows.bat`. A primeira execução instala as dependências do protótipo via pip (internet necessária). O BAT não é um instalador MSI/EXE. Em Linux, com Tk disponível:

```sh
python -m venv .venv
# ativar o ambiente virtual, então:
python -m pip install -r requirements.txt
python -m iris.app
```

Abra uma imagem ou vídeo. Segmentação automática CPU usa Otsu e componentes conectados; arrastar uma caixa e clicar Aplicar seleção usa GrabCut. Pontos positivos (esquerdo) e negativos (direito) refinam sementes. O mapa de atenção mostra contraste local, não semântica. No vídeo, Próximo quadro propaga a máscara com fluxo óptico experimental. Exportar sessão cria pasta nova com máscaras PNG, recortes RGBA, sobreposição e JSON. Sem upload de mídia, sem captura automática, sem telemetria.

## Modelo neural opcional
Instale o SAM 2.1 conforme a documentação oficial (https://github.com/facebookresearch/sam2), em ambiente separado, com PyTorch compatível. O fornecedor recomenda WSL no Windows; não presuma compatibilidade do Tk/Windows nativo com o runtime CUDA. Use checkpoint oficial local de confiança, escolha variante e dispositivo, clique Carregar SAM 2.1. O adaptador de imagem/vídeo está escrito, mas não foi validado com pesos reais. Não há download automático. O modo vídeo da interface usa OpenCV, não SAM. O método `SAM2.track` é uma interface experimental de biblioteca, ainda não ligado à GUI. O carregamento de pesos deve ser autorizado, pois arquivos PyTorch podem ser perigosos se não confiáveis.

## CLI
```sh
python -m iris.cli evidencias/entrada_sintetica.png meu_resultado
python -m iris.cli evidencias/entrada_sintetica.png meu_recorte --box 45 65 250 315
python -m pytest -q
```
Saída deve apontar para pasta inexistente. Não há sobrescrita automática.

## Entrega
- `iris/`: núcleo, adaptador SAM, IO, CLI, interface gráfica.
- `assets/`: ícone original SVG, PNG, ICO multi-resolução.
- `documentos/`: arquitetura, pesquisa, integração, plano de homologação.
- `evidencias/`: testes e capturas reais em Linux/Xvfb com fixture sintética, não fotos reais.
- `scripts/build_windows.ps1`: receita inicial de EXE portátil, não executada.
- `index.html`: apresentação local sem links de instalação fictícios.

Não foram incluídos pesos, dependências de terceiros, instalador compilado ou código copiado dos demais projetos. A licença de distribuição do código próprio aguarda definição do autor. Ver documentos para limitações e decisões.

## V0.2.0 — ÍRIS Studio (prévia local)

Preserva a aplicação Tk e o CLI anteriores, acrescenta interface local em navegador, inspirada no fluxo de CVAT/X-AnyLabeling/napari. Execute `python -m pip install -r requirements.txt` e `python -m iris.studio` a partir da raiz. Windows: `executar_studio_windows.bat` (requer Python; não é instalador compilado). O servidor escuta apenas 127.0.0.1. Não exponha a rede. Sem downloads automáticos de modelos.

25 abas navegáveis, 14 com operações CPU básicas e 11 com estrutura explícita pendente. A bancada de vídeo trabalha com dois quadros, não vídeo completo no Studio; o fluxo anterior continua no Tk. A interface não é um fork de terceiros. O adaptador SAM anterior foi preservado, ainda não homologado. Consulte `documentos/PESQUISA_V02.md`, `evidencias/galeria.html` e `evidencias/navegacao.json`.

Validação: 35 testes pytest aprovados. Capturas Chromium renderizadas pelo código real com ponte de teste para Python `run()` devido ao bloqueio de navegação loopback do ambiente; não são mockups de imagem. Teste da distribuição Windows e GPU pendente. Não representa homologação integral. Nenhum GitHub alterado.

## V0.3.0 — evolução local
- Motor neural selecionável no Studio para Auto/Caixa, sem fallback silencioso. Configure `IRIS_SAM_CHECKPOINT`, `IRIS_SAM_VARIANT` (tiny/small/base_plus/large) e `IRIS_SAM_DEVICE` (cpu/cuda) antes de iniciar. Instale o SAM 2 oficial conforme https://github.com/facebookresearch/sam2 ; somente pesos locais de origem confiável. Nenhum modelo foi baixado ou executado nesta rodada. O teste de adaptador usa um substituto explicitamente identificado.
- Mesa de vídeos: importe clipe local até 20 MB, prévia dos primeiros 24 quadros (API até 48), resolução de entrada até 2,1 MP por quadro; prévia até 640 px. Slider e exportação de trilha JSON. Fluxo óptico experimental com tradução robusta de borda; não é reidentificação nem segmentação neural.
- Lote de até 20 imagens: processamento sequencial com erros por arquivo, relatório JSON; trocar de bancada interrompe a fila após o pedido corrente. Histórico de até 100 operações no armazenamento local do navegador, sem imagens, exportável e apagável. O histórico depende da disponibilidade de localStorage.
- Laboratório de validação: máscara de referência importada (branco >127, preto = fundo), mesma dimensão da entrada. IoU e Dice reais.
- Otimização de componentes conectados: materializa somente máscaras escolhidas. Teste de regressão inicial: 35/35. Teste ampliado: ver evidencias/testes_v03.txt. As capturas são do frontend Chromium com ponte para Python, preservando a metodologia anterior.
- Nenhum envio ao GitHub. Windows, GPU, pesos SAM e integração OTA continuam pendentes. Não é um instalador homologado.

## V0.4.0 — candidato local (17/12/2026)
- Adicionada a bancada de hierarquia geométrica: grafo de contenção com pai de menor área que contenha 95% da máscara, IDs únicos e sem ciclos. Exportação JSON. Não identifica partes semânticas; componentes disjuntos podem resultar apenas em raízes.
- Regressão 45/45 antes e 52/52 depois (7 novos testes), sintaxe JavaScript verificada. Navegação Chromium das 25 bancadas com ponte Python, sem erros JS registrados. Dados sintéticos; não homologado em Windows/GPU nem com pesos reais. Exportação específica do grafo ainda não testada de ponta a ponta.
- Ficha publicada em DOCUMENTA-O-BASE: https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/59%20-%20IRIS.md . Repositório independente IRIS não localizado; criação não disponível no conector. Código deste ZIP não publicado. Os documentos anteriores preservam seus estados históricos; a restrição anterior de publicação foi revogada pelo autor em 17/12/2026.

## V0.5.0 — candidato local (17/12/2026)
Acrescenta associação conservadora entre dois quadros, alfa contínuo aproximado por trimap, estatísticas de profundidade relativa importada, comparação HSV, anotações rotuladas exportáveis, memória local de descritores e contrato de máscaras RLE com hashes. Câmera por permissão e captura manual, ainda não testada em dispositivo físico. Não representa implementação dos modelos neurais externos nem integração ativa com outros programas. Consulte `documentos/RODADA_V05.md` e `evidencias/navegacao.json`. Regressão 52/52; final 80/80. Receita de build Studio em `scripts/build_studio_windows.ps1` (não compilada). Repositório independente ainda não localizado. Preservados ícone, identidade e 25 bancadas. Para execução, `python -m iris.studio`; Windows com Python: `executar_studio_windows.bat`. Sem homologação final.

## V0.6.0 — rodada 1/5

Rastreador experimental de aparência com rejeição de correspondências ambíguas, perda explícita e recuperação candidata. Mantém fluxo óptico anterior. Na Mesa de vídeos escolha recuperação e forneça caixa XYXY do quadro inicial; prévia 24 quadros, 48 no API. Modelo fixo, sem escala/rotação adaptativa e sem identificação semântica.

SAM 2.1: consulte `models/README.md`; exemplo em PowerShell: `$env:IRIS_SAM_VARIANT="tiny"`; `$env:IRIS_SAM_DEVICE="cpu"`; `python -m scripts.benchmark_sam caminho.png --box 10 20 100 150 --out resultados_sam`. Acesso DNS a Meta/GitHub falhou no ambiente, pacote sam2 ausente; nenhum resultado neural real. O benchmark mede inferência de imagem independente com caixa fixa, não propagação temporal.

Validação: 88 testes CPU; foto real de café com anotação manual aproximada; 24 quadros de vídeo **simulado a partir da foto real**, não filmagem. Relatório `documentos/RODADA_V06.md`; métricas `evidencias/v06/metricas.json`. Para reproduzir a foto e a simulação, instale scikit-image em ambiente de teste e execute `python -m scripts.benchmark_v06`.

Publicação candidata em pasta isolada do OTA; sem mesclagem com código ativo e sem instalador homologado.
