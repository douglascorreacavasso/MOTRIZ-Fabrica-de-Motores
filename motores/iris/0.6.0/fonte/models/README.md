# Pesos locais SAM 2.1
Coloque os pesos oficiais aqui, por exemplo `sam2.1_hiera_tiny.pt`.
Fonte: https://github.com/facebookresearch/sam2 e https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_tiny.pt
Instale o pacote oficial SAM2 em ambiente Python compatível (Windows: WSL recomendado pelo upstream), PyTorch e torchvision conforme README oficial. Não instale pesos não confiáveis. Defina IRIS_SAM_VARIANT=tiny, IRIS_SAM_DEVICE=cpu; IRIS_SAM_CHECKPOINT é opcional e substitui o caminho padrão. Sem fallback silencioso. Pesos não incluídos.
