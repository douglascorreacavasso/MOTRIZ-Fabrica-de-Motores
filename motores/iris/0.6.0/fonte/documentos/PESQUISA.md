# Pesquisa técnica — fontes e seleção
Consulta em 17/12/2026. As tecnologias abaixo são candidatas, não dependências já instaladas. Avaliar licença específica de código, pesos, datasets e redistribuição antes de empacotar. Fontes externas incluem documentação oficial, artigos e benchmarks, não apenas GitHub.

| Tecnologia | Função e decisão | Fonte |
|---|---|---|
| SAM 2.1 | Núcleo neural por prompts visual e vídeo. Código/pesos Apache 2.0 segundo fornecedor. Adaptador escrito, teste real pendente. | https://ai.meta.com/research/sam2/ ; https://ai.meta.com/blog/segment-anything-2/ ; https://github.com/facebookresearch/sam2 |
| SAM 3/3.1 | Conceitos em texto e exemplos. Evolução opcional; licença diferente pode exigir revisão. API comercial remota não habilitada. | https://ai.meta.com/research/publications/sam-3-segment-anything-with-concepts/ ; https://ai.meta.com/blog/segment-anything-model-3/ ; https://dev.meta.ai/docs/sam/overview |
| OpenCV | GrabCut, Otsu, contornos e fluxo óptico; baseline local testado. Não é detector semântico. | https://docs.opencv.org/4.5.3/d8/d83/tutorial_py_grabcut.html |
| scikit-image | Watershed e random walker para separar regiões em contato; candidato para comparação. | https://scikit-image.org/docs/stable/api/skimage.segmentation.html |
| Grounding DINO | Detecção aberta guiada por texto, caixas para SAM; opção se SAM 3 não for adequado. | https://arxiv.org/abs/2303.05499 |
| DINOv2 | Descritores visuais para similaridade, memória e proposta de recuperação; validar falsos vínculos. | https://dinov2.metademolab.com/ ; https://ai.meta.com/blog/dino-v2-computer-vision-self-supervised-learning |
| Depth Anything V2 | Estimativa de profundidade auxiliar, preferir integração OTA/VOTRA. Variantes/licenças diferentes; escala relativa não equivale à métrica. | https://arxiv.org/abs/2406.09414 |
| OpenVINO | Referência de conversão SAM2 imagem/vídeo, possível perfil CPU/Intel após paridade. | https://docs.openvino.ai/2024/notebooks/segment-anything-2-image-with-output.html ; https://docs.openvino.ai/2024/notebooks/segment-anything-2-video-with-output.html |
| ONNX Runtime + CUDA/TensorRT | Otimização após exportação validada, controle de versões e tolerâncias. Não presumir conversão integral do estado temporal. | https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html ; https://onnxruntime.ai/docs/execution-providers/TensorRT-ExecutionProvider.html ; https://docs.nvidia.com/deeplearning/tensorrt/latest/getting-started/quick-start-guide.html |
| Hugging Face Transformers | Alternativa para distribuição e inferência SAM2, pin de revisão, hash de pesos. | https://huggingface.co/docs/transformers/model_doc/sam2 |
| CVAT | Referência de correções, anotação e tracking; importar/exportar formato depois de validar. | https://docs.cvat.ai/docs/annotation/auto-annotation/segment-anything-2-tracker/ |
| Qt/PySide6 | Interface desktop futura, empacotamento e acessibilidade; revisar LGPL/GPL/comercial conforme módulos. | https://doc.qt.io/qtforpython-6/ ; https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html |
| DAVIS | Benchmark de vídeo J&F, sequências curtas. | https://davischallenge.org/ |
| LVOS | Teste de vídeo longo, oclusões e retorno. | https://pubmed.ncbi.nlm.nih.gov/40960968/ |
| SA-V | Dados de segmentação vídeo do projeto SAM2; revisar termos antes de baixar/redistribuir. | https://ai.meta.com/datasets/segment-anything-video/ |

## Priorização
A: OpenCV + SAM2.1, formatos de dados, correções e benchmarks. B: DINOv2, Grounding DINO/SAM3.x, CVAT, scikit-image, atenção por tarefa. C: OpenVINO/ONNX/TensorRT e interface Qt após paridade e licença. Não instalar ferramentas redundantes por padrão. Não há evidência de superioridade no cenário específico do usuário antes da avaliação.

## Pesquisa de arquitetura interna
Leitura autorizada, sem escrita: https://github.com/douglascorreacavasso/OTA ; https://github.com/douglascorreacavasso/OCROTA ; https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PROTOCOLO.md ; https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PTSA_PROTOCOLO_V1.0.md. Não foi clonada nem executada a base existente. Não foi feita auditoria de todos os arquivos nem verificação independente.
