# -*- coding: utf-8 -*-
"""BANCADA FORA DO PROGRAMA (Claude, 16/11/2026): gera ALVOS de imitação para o IMAGINE com o SD-Turbo que já está no PC.

Regra do doug: modelo de fora nunca entra no programa nem vira conhecimento. Este script NÃO é importado pelo IMAGINE e roda
em outro Python (o do motor ACE-Step do Orfeu, que tem diffusers). Ele só grava arquivos-alvo em E:\\IMAGINE_BANCADA_ALVOS e
um manifesto com prompt, semente, modelo e sha256. O IMAGINE depois aprende (no processador, sem o modelo) a desenhar
parecido, pelo grafo de regiões, e grava a linhagem (`derivado_de` = sha do alvo, origem modelo_externo_alvo) no GEP.

Híbrido: usa a placa de vídeo se tiver memória livre; senão roda no processador (mais lento, mesmo resultado).
Retoma sozinho: pula o que já existe. Escreve FIM.txt quando termina.
Uso: python gerar_alvos.py [--n 6] [--so conceito1,conceito2] [--cpu]
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

PASTA = Path(r'E:\IMAGINE_BANCADA_ALVOS')
MODELO = r'E:\MODELOS_AI\sd-turbo'
VOCAB = Path(__file__).resolve().parent.parent / 'nucleo' / 'vocabulario_inicial.json'
SUF_OBJ = ', isolated on a solid flat {fundo} background, chroma key, full view, centered, sharp focus, highly detailed, professional photo'
# fundo de recorte (bancada de 16/11: branco falha com objeto branco e sombra; chroma key verde, e magenta para coisa verde)
VERDES = {'arvore', 'palmeira', 'pinheiro', 'cacto', 'girassol', 'flor', 'rosa', 'cogumelo', 'dragao', 'maca', 'peixe', 'tartaruga'}
SUF_CEN = ', wide view, no people, no text, highly detailed, professional photo, beautiful light'
NEG = 'text, watermark, logo, letters, blurry, deformed, cropped'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def vram_livre_gb():
    try:
        import torch
        if not torch.cuda.is_available():
            return 0.0
        livre, _ = torch.cuda.mem_get_info()
        return livre / 1e9
    except Exception:
        return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=6)
    ap.add_argument('--so', default='')
    ap.add_argument('--cpu', action='store_true')
    # (16/11 tarde) o chroma key verde TINGE o objeto (pedra do castelo, lua, copa da árvore viraram verdes e o recorte comia
    # essas partes). Fundo cinza neutro não tinge; o recorte usa GrabCut pela cor local do fundo. Sementes 2000+.
    ap.add_argument('--fundo', default='chroma', choices=['chroma', 'cinza'])
    a = ap.parse_args()
    voc = json.loads(VOCAB.read_text(encoding='utf-8'))
    so = {s.strip() for s in a.so.split(',') if s.strip()}
    tarefas = []
    for tipo in (('objeto',) if a.fundo == 'cinza' else ('objeto', 'cenario')):
        for pt, en in voc[tipo].items():
            if so and pt not in so:
                continue
            for k in range(a.n):
                semente = (2000 if a.fundo == 'cinza' else 1000) + k
                arq = PASTA / tipo / pt.replace(' ', '_') / f'{semente}.png'
                if not arq.exists():
                    tarefas.append((tipo, pt, en, semente, arq))
    print(f'faltam {len(tarefas)} alvos', flush=True)
    if not tarefas:
        (PASTA / ('FIM_CINZA.txt' if a.fundo == 'cinza' else 'FIM.txt')).write_text(time.strftime('%d/%m/%Y %H:%M'), encoding='utf-8')
        return 0
    import torch
    from diffusers import AutoPipelineForText2Image
    usar_gpu = (not a.cpu) and vram_livre_gb() >= 4.0
    disp = 'cuda' if usar_gpu else 'cpu'
    dt = torch.float16 if usar_gpu else torch.float32
    if not usar_gpu:
        torch.set_num_threads(max(2, (os.cpu_count() or 8) // 2))      # metade dos núcleos: o PC continua usável
    print(f'carregando SD-Turbo em {disp}', flush=True)
    # os pesos no disco são só a variante fp16 (model.fp16.safetensors); no processador converte para float32
    pipe = AutoPipelineForText2Image.from_pretrained(MODELO, torch_dtype=torch.float16, variant='fp16', local_files_only=True)
    pipe.to(disp, dt)
    pipe.set_progress_bar_config(disable=True)
    man = PASTA / 'manifesto.jsonl'
    PASTA.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for i, (tipo, pt, en, semente, arq) in enumerate(tarefas):
        if (PASTA / 'PARAR.txt').exists():
            print('PARAR.txt achado: parando com calma', flush=True)
            return 0
        if a.fundo == 'cinza':
            fundo = 'cinza'
            prompt = en + ', isolated on a plain light gray seamless studio background, soft even light, full view, centered, whole object visible, sharp focus, highly detailed, professional photo'
        else:
            fundo = ('bright magenta' if pt in VERDES else 'bright green') if tipo == 'objeto' else ''
            prompt = en + (SUF_OBJ.format(fundo=fundo) if tipo == 'objeto' else SUF_CEN)
        g = torch.Generator(device=disp).manual_seed(semente)
        im = pipe(prompt=prompt, num_inference_steps=1, guidance_scale=0.0, width=512, height=512, generator=g).images[0]
        arq.parent.mkdir(parents=True, exist_ok=True)
        tmp = arq.with_suffix('.tmp.png')
        im.save(tmp)
        os.replace(tmp, arq)
        reg = {'arquivo': str(arq), 'sha256': sha(arq), 'conceito': pt, 'tipo': tipo, 'prompt': prompt, 'semente': semente, 'fundo_recorte': fundo,
               'modelo': 'sd-turbo (E:\\MODELOS_AI\\sd-turbo)', 'origem': 'modelo_externo_alvo', 'dispositivo': disp,
               'quando': time.strftime('%Y-%m-%dT%H:%M:%S')}
        with open(man, 'a', encoding='utf-8') as f:
            f.write(json.dumps(reg, ensure_ascii=False) + '\n')
        if i % 20 == 0:
            print(f'{i + 1}/{len(tarefas)} ({time.time() - t0:.0f} s) {tipo} {pt}', flush=True)
    (PASTA / ('FIM_CINZA.txt' if a.fundo == 'cinza' else 'FIM.txt')).write_text(time.strftime('%d/%m/%Y %H:%M'), encoding='utf-8')
    print('TERMINOU', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
