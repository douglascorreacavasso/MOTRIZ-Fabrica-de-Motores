# ÍRIS Studio — levantamento e decisão de integração (17/12/2026)

Pesquisa pública, sem publicação, sem clone de terceiros nesta rodada. A interface implementada é própria, baseada nos padrões de trabalho observados na documentação dos programas, não uma cópia de código. O objetivo é um único produto com motores intercambiáveis, não uma coleção de aplicativos inteiros.

## Repositórios selecionados

| Projeto / fonte | Aproveitamento | Estratégia e prioridade |
|---|---|---|
| [CVAT Community](https://github.com/cvat-ai/cvat) | Editor, objetos, máscaras, QA, formatos | P0: referência principal de layout; avaliar SDK e componentes comunitários; verificar licença de cada componente, não incluir Enterprise |
| [X-AnyLabeling](https://github.com/CVHub520/X-AnyLabeling) | Desktop, prompts, modelos, vídeo | P0: referência funcional; GPL-3.0 ou licença comercial, não copiar código sem decisão de licença |
| [napari](https://github.com/napari/napari) | Camadas, visualização científica | P1: biblioteca/plugin opcional; BSD-3-Clause |
| [Labelme](https://github.com/wkentaro/labelme) | Polígonos, pontos, exportação | P1: interoperar por arquivos; GPL-3.0; API interna não estável |
| [SAM 2.1](https://github.com/facebookresearch/sam2) | Máscaras por pontos/caixa e vídeo | P0: adaptador existente ainda sem pesos reais; Apache 2.0 para código/pesos principais |
| [SAM 3/3.1](https://github.com/facebookresearch/sam3) | Conceitos, texto, exemplares e vídeo | P1: adaptador opcional, licença SAM própria e acesso aos pesos condicionado |
| [Grounded SAM 2](https://github.com/IDEA-Research/Grounded-SAM-2) | Fluxo detecção textual → máscara → tracking | P1: aproveitar integração local; serviços cloud não habilitados por padrão |
| [Grounding DINO](https://github.com/IDEA-Research/GroundingDINO) | Caixas por descrição | P1: detecção complementar; verificar pesos/versão |
| [Cutie](https://github.com/hkchengrex/Cutie) | Memória de objetos e vídeo | P1: backend alternativo para oclusão; confirmar licença de subcomponentes |
| [XMem](https://github.com/hkchengrex/XMem) | Memória temporal longa | P2: baseline de comparação, não executar junto automaticamente |
| [CoTracker](https://github.com/facebookresearch/co-tracker) | Rastreamento de pontos | P1: pistas de movimento, não máscaras por si; revisar licença de código/pesos |
| [DINOv2](https://github.com/facebookresearch/dinov2) | Embeddings visuais | P1: similaridade e memória; validar limiares por domínio |
| [Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2) | Profundidade monocular relativa | P1: receber preferencialmente do OTA/VOTRA; conferir licenças por variante; não afirmar distância métrica |
| [PyMatting](https://github.com/pymatting/pymatting) | Alfa contínuo com trimap | P1: refinamento de transparência; não confundir com máscara binária |
| [ViTMatte](https://github.com/hustvl/ViTMatte) | Matting neural | P2: comparar com PyMatting; requer trimap e pesos |
| [micro-sam](https://github.com/computational-cell-analytics/micro-sam) | Anotação SAM com napari | P2: referência científica e plugin opcional |
| [OpenCV](https://github.com/opencv/opencv) | Otsu, GrabCut, fluxo, morfologia | P0: já utilizado e testado nesta rodada |
| [scikit-image](https://github.com/scikit-image/scikit-image) | Watershed, Random Walker, bordas | P1: comparar com baseline; candidato |
| [Datumaro](https://github.com/open-edge-platform/datumaro) | Conversão de datasets | P2: validar formatos/licença; candidato a confirmar |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | Inferência por providers | P1: só após validar equivalência de modelo exportado |

## Fontes fora do GitHub

| Fonte oficial | Uso |
|---|---|
| [CVAT workspace](https://docs.cvat.ai/docs/annotation/annotation-editor/main-screen/) | Organização de tela, controles e inspetor |
| [napari](https://napari.org/stable/getting_started/quick_start.html) | Modelo de camadas e visualização |
| [ilastik](https://www.ilastik.org/documentation/) | Anotação por sementes, classificação interativa e aprendizagem |
| [Fiji / ImageJ](https://imagej.net/imaging/segmentation) | Bancada de segmentação, máscaras e validação científica |
| [GIMP](https://docs.gimp.org/3.0/en/gimp-tool-foreground-select.html) | Seleção de primeiro plano, refinamento e fluxo de edição |
| [3D Slicer](https://slicer.org/) / [Segment Editor](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmenteditor.html) | Camadas e regiões volumétricas; referência não clínica |
| [Meta SAM 2](https://ai.meta.com/blog/segment-anything-2/) | Documentação dos modelos e licença |
| [Meta SAM 3](https://ai.meta.com/blog/segment-anything-model-3/) | Segmentação por conceitos |
| [Hugging Face SAM 3.1](https://huggingface.co/facebook/sam3.1) | Pesos opcionais; verificar condições de acesso e distribuição |
| [Cutie – projeto científico](https://hkchengrex.com/Cutie/) | Memória em segmentação temporal |
| [PyMatting](https://pymatting.github.io/) | Algoritmos de alfa por trimap |
| [OpenCV docs](https://docs.opencv.org/4.6.0/d3/d47/group__imgproc__segmentation.html) | API de GrabCut e Watershed |
| [ONNX Runtime](https://onnxruntime.ai/docs/execution-providers/) | Providers CPU/CUDA/OpenVINO |
| [OpenVINO](https://docs.openvino.ai/) | Candidato para otimização em CPU/GPU Intel |
| [NVIDIA TensorRT](https://docs.nvidia.com/deeplearning/tensorrt/) | Otimização NVIDIA, termos próprios |
| [DAVIS](https://davischallenge.org/) / [LVOS](https://pubmed.ncbi.nlm.nih.gov/40960968/) | Avaliar rastreamento de curta e longa duração; conferir licenças dos dados |

## Cruzamento e plano de incorporação

1. Tela: CVAT como referência de workspace, X-AnyLabeling como referência desktop, napari para camadas. ÍRIS tem identidade e código próprios. Não há código dessas interfaces incorporado ainda.
2. Núcleo: manter OpenCV e contrato Region; testar SAM 2.1 small com pesos reais; promover somente após comparação com baseline; não mascarar erro de modelo com fallback silencioso.
3. Texto: SAM 3.x opcional ou Grounding DINO + SAM 2.1; manter separação de detecção e segmentação.
4. Vídeo: comparar SAM 2.1 vídeo e Cutie; CoTracker para pontos; registrar oclusão, IDs e estados perdidos. XMem como comparação.
5. Matting: máscara → trimap → PyMatting/ViTMatte → alfa contínuo. Profundidade fornecida por OTA/VOTRA com escala explícita.
6. Memória: descritores DINOv2, armazenamento local SQLite, chaves de versão e recuperação testada. Nenhuma adaptação de pesos sem avaliação separada.
7. Exportar PNG, JSON e futuramente COCO/RLE; não confundir export de metadados do Studio com o contrato completo da biblioteca anterior.
8. Um produto, backends isolados, um gerenciador de recursos. Para GPU de 12 GB começar com um modelo residente e lotes pequenos; medir pico e latência, não prometer desempenho.
9. Antes de copiar código: fixar commits, hashes, licenças, avisos e pesos; elaborar SBOM. GPL e licença SAM exigem decisão explícita; não empacotar por padrão. Os demais candidatos também precisam de revisão específica.
10. Validar Windows, instalador único e rollback conforme Protocolo Universal e PTSA. Publicação permanece proibida.
