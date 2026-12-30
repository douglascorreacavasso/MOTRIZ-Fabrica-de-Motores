# ResShift v3 difusão x4 — candidato experimental, NÃO ativo

Fonte oficial [ResShift](https://github.com/zsyOAOA/ResShift), branch journal, configuração `realsr_swinunet_realesrgan256_journal.yaml`, 4 passos, S-Lab License 1.0 (somente uso não comercial). **Não há pesos, fontes de terceiros completas, runtime nem imagens do usuário neste pacote.** O arquivo de licença está preservado. Consulte `source-provenance.json` para fontes e hashes.

Recriação condicional de novos pixels, não recuperação óptica. Os testes de dois recortes reais reprovaram fidelidade estrutural: ResShift criou malhas/placas/riscos, PSNR 28,46/25,94 dB contra HAT-L 42,50/36,94 dB na referência atual; a fusão residual também reprovou por ganho imperceptível. Não ativar automaticamente, não tratar 4K como autorização para ampliar 4x e não aplicar a fundos. O motor é ensaio privado não comercial, apenas CPU no contrato.

Interface `executar({"dados":{"grade": RGB inteiros 0..255 retangular 33..64 px por eixo, "aceita_recriacao_experimental": true, "aceita_uso_nao_comercial": true, "device":"cpu", "seed":12345}})` retorna grade RGB x4 e metadados. A semente é recolocada após carregar pesos, antes da amostragem. A saída bruta não finita, fora da faixa [-1,1] em mais de 0,5% dos valores, ou fora do intervalo de tolerância [-1,25,1,25] é recusada, sem clamp silencioso. Só depois de passar a auditoria aplica-se clamp oficial explícito. As duas autorizações são obrigatórias.

Configuração externa local, sem download automático:

- `MOTRIZ_RESSHIFT_SOURCE`: diretório fonte oficial journal preparado com alteração mínima descrita no manifesto (timm import substituído por primitivas torch equivalentes; eval DropPath é identidade).
- `MOTRIZ_RESSHIFT_WEIGHTS_DIR`: os dois checkpoints das releases oficiais v2.0 — `resshift_realsrx4_s4_v3.pth` 477.917.058 bytes SHA256 878da888bbbe10b8b0d4ff179c2de3059fd8a4cf2c705942a77a7f3b23ea1efd; `autoencoder_vq_f4.pth` 221.364.711 bytes SHA256 e967eaa2c380152811c53e312990d6967a8a957c4f7590f19490ec72110b2889. Pesos externos não redistribuídos.
- `MOTRIZ_RESSHIFT_DEPS`: extração de loralib 0.1.2 oficial; `MOTRIZ_RESSHIFT_EINOPS`: biblioteca einops 0.8.1 oficial, conforme hashes.
- `MOTRIZ_RESSHIFT_PIL_SITE`: site-packages local com Pillow. `MOTRIZ_RESSHIFT_PYTHON`: runtime Python3.12 torch 2.11+cu128/numpy/PyYAML, já existente; `MOTRIZ_RESSHIFT_SCRATCH`: diretório temporário existente.

O executor chama Python externo em modo isolado, sem shell e com CUDA oculta, limite 180 segundos, verifica todos os arquivos fonte/deps manifestados, rejeita arquivos inesperados, loads `weights_only=True` e strict, guarda tudo temporariamente no scratch autorizado, não usa rede. Teste GPU anterior é prova experimental separada e não ativa CUDA neste contrato. Não há garantia de compatibilidade com executável MOTRIZ congelado sem runtime externo.
