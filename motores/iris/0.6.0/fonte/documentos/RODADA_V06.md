# ÍRIS V0.6.0 — Rodada 1/5 (17/12/2026)

- Base V0.5.0: 80/80 testes reproduzidos. Candidato: 88/88, 8 casos novos.
- Recuperação por aparência: template de escala fixa, máscara inicial GrabCut, score NCC, margem ao segundo candidato, abstém-se quando ambíguo, expira após lacuna configurável. IDs candidatos, não identificação semântica.
- SAM2.1 Tiny: download oficial falhou com curl (6) Could not resolve host: dl.fbaipublicfiles.com; pacote sam2 ausente; torch 2.10.0+cpu; CUDA False. Carregador padrão models/sam2.1_hiera_tiny.pt com IRIS_SAM_VARIANT=tiny. Benchmark real disponível, nenhum peso/inferência obtido.
- Vídeo de pedestres vtest.avi: download falhou com curl (6) Could not resolve host: raw.githubusercontent.com. Não houve vídeo filmado ou oclusão natural validada.
- Foto real: skimage.data.coffee, referência manual aproximada da xícara e pires. GrabCut, não SAM.
- Vídeo de controle: foto real transladada, cobertura opaca artificial nos quadros 8–13, retorno no 14 (índices 0-based); verdade aproximada derivada da anotação manual e translação conhecida. Métrica IoU, não DAVIS J&F.
- Capturas do Studio em Chromium com ponte Python run(), não HTTP ponta a ponta; 0 erros JS na execução focal. Capturas anteriores preservadas e identificadas como históricas.
- Próxima rodada: Cutie para propagação com memória e PyMatting para alfa contínuo; validar pesos e vídeos filmados quando acesso aos arquivos permitir. Grounding DINO não implementado.

## Resultados
```json
{
  "photograph": {
    "source": "skimage.data.coffee (real photo)",
    "box": [
      48,
      3,
      409,
      331
    ],
    "ms": 493.4664749998774,
    "area": 85844,
    "approx_reference": {
      "iou": 0.8815533551410132,
      "dice": 0.9370484793666083
    }
  },
  "video_type": "controlled simulation from real photograph; NOT filmed video",
  "summary": {
    "frames": 24,
    "visible_iou_mean_approx": 0.9182625478189943,
    "occluded_false_mask_frames": 0,
    "mean_ms": 7.756125,
    "median_ms": 7.3454999999999995,
    "recovery_frames": [
      14
    ],
    "video_sha256": "accc89d0321aa45fa157d0731d6e23bc255cf195bb86894a4b5670f9d865dbbd"
  }
}
```
