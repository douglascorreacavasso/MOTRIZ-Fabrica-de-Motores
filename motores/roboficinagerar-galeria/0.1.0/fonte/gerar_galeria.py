# -*- coding: utf-8 -*-
"""Galeria numerada: ORIGINAL (foto do doug ou quadro do vídeo) ao lado da RÉPLICA da ROBOFICINA.

Escrito pelo Claude em 16/11/2026; v2 em 17/11/2026 (15 robôs, expressões pedidas pelo doug item a item,
nota de fidelidade medida pelo SCAN3D e a sobreposição do contorno quando existe).
Precisa da ROBOFICINA rodando (main.py --sem-janela, porta 47871).
Tira a foto de cada réplica com o Edge sem janela (headless) e monta GALERIA_ORIGINAL_X_REPLICA.html.
Uso: python gerar_galeria.py
"""
import html
import json
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
SCAN = os.path.join(os.path.dirname(AQUI), 'PROGRAMA', 'modelagem', 'saida_scan3d')
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
URL = os.environ.get('ROBOFICINA_URL', 'http://127.0.0.1:47871/')
PERFIL = os.path.join(os.environ.get('LOCALAPPDATA', AQUI), 'NucleoRobos', 'galeria_edge')
PASTA_SCAN = {'emo': 'emo_original', 'eilik': 'eilik_branco'}   # robô → pasta da medição do SCAN3D

# (nome, robô, vista, modo, expressão, original, de onde veio, o que o doug pediu)
PARES = [
    ('EMO Go Home (branco)', 'emo', 'frente', 'montado', 'neutro', 'quadros/v02_emo_gohome/q_0111.jpg', 'vídeo 2 (Edcriptotech) ~9:15', 'fone com curva perfeita; tela embutida curva atrás do vidro; câmera na tela'),
    ('EMO Go Home (branco) — lado', 'emo', 'tres4', 'montado', 'neutro', 'quadros/v02_emo_gohome/q_0126.jpg', 'vídeo 2 ~10:30', 'pernas = base reta com estrutura, não pezinhos'),
    ('EMO original (com skate)', 'emo_original', 'tres4', 'montado', 'neutro', 'fotos_doug/emo_original_skate.png', 'foto enviada pelo doug', 'pés presos por ímã no skate; skate feito'),
    ('EMO original — baleado', 'emo_original', 'perto', 'montado', 'baleado', 'fotos_doug/emo_tiktok.png', 'foto enviada pelo doug (TikTok)', 'triste, olhos para baixo, marca de tiro'),
    ('Eilik', 'eilik', 'frente', 'montado', 'feliz', 'fotos_doug/eilik_branco.png', 'foto enviada pelo doug', '2 braços curvos que só giram na base; corpo e rosto refeitos'),
    ('Eilik — rindo', 'eilik', 'perto', 'montado', 'rindo', 'fotos_doug/eilik_dupla_rindo.png', 'foto enviada pelo doug', 'boca aberta e olhos quase fechados'),
    ('Eilik DQ (laranja) — bravo', 'eilik_dq', 'frente', 'montado', 'bravo', 'fotos_doug/eilik_dq_laranja.png', 'foto enviada pelo doug', 'bravo, furadeira numa mão e espátula na outra'),
    ('AIBI Pocket', 'aibi', 'tres4', 'montado', 'neutro', 'quadros/v05_top5_pets/q_0065.jpg', 'vídeo 5 (Tech 5) ~2:40', 'design refeito'),
    ('Loona — carregando', 'loona', 'tres4', 'montado', 'rindo', 'quadros/v05_top5_pets/q_0097.jpg', 'vídeo 5 ~4:50', 'orelhas giram; sensor da frente e dos lados; inclina para carregar; não é carrinho'),
    ('Loona — em pé', 'loona', 'frente', 'montado', 'feliz', 'quadros/v05_top5_pets/q_0073.jpg', 'vídeo 5 ~3:35', 'em pé; olhos de círculo fechado; orelhas giram'),
    ('LOOI', 'looi', 'frente', 'montado', 'neutro', 'quadros/v05_top5_pets/q_0013.jpg', 'vídeo 5 ~0:39', 'plataforma atrás onde o celular encaixa; não parecer TV'),
    ('LOOI — base', 'looi', 'tres4', 'montado', 'neutro', 'quadros/v05_top5_pets/q_0037.jpg', 'vídeo 5 ~1:50', 'camada azul por baixo; esteiras modernas; suporte se mexe'),
    ('BMO caseiro (Bren Poly)', 'bmo', 'tres4', 'montado', 'neutro', 'quadros/v07_bmo_build/q_0253.jpg', 'vídeo 7 ~16:50', 'carcaça grande com tampa encaixada; olhos abertos'),
    ('BMO — peças por dentro', 'bmo', 'tres4', 'explodido', 'neutro', 'quadros/v07_bmo_build/q_0050.jpg', 'vídeo 7 ~3:20 (Blender do autor)', 'letras BMO por fora; ver de longe e girar'),
    ('Mini WALL-E (HVT Lab)', 'walle', 'tres4', 'montado', 'neutro', 'quadros/v06_walle_diy/q_0206.jpg', 'vídeo 6 ~13:40', 'ângulo da câmera; 1 pilha; rodas de corrente de bicicleta; texto no LCD'),
    ('Mini WALL-E — de trás (placa e pilha)', 'walle', 'tras', 'montado', 'neutro', 'quadros/v06_walle_diy/q_0196.jpg', 'vídeo 6 ~13:00', 'estrutura só de fio; placa e pilha à vista'),
    ('BMO portátil do Brux (mini PC)', 'bmo_brux', 'frente', 'montado', 'neutro', 'quadros/v09_bmo_handheld/q_0058.jpg', 'vídeo 9 (Brux)', 'novo: caixa funda e tela quase quadrada'),
    ('BMO portátil do Brux — lado', 'bmo_brux', 'lado', 'montado', 'neutro', 'quadros/v09_bmo_handheld/q_0053.jpg', 'vídeo 9 (Brux)', 'novo'),
    ('Casio Moflin', 'moflin', 'tres4', 'montado', 'neutro', 'quadros/v10_top10_pets/q_0032.jpg', 'vídeo 10 ~0:40', 'novo'),
    ('Ortomi Umi', 'ortomi_umi', 'tres4', 'montado', 'neutro', 'quadros/v10_top10_pets/q_0124.jpg', 'vídeo 10 ~3:50', 'novo'),
    ('Linkiki', 'linkiki', 'frente', 'montado', 'neutro', 'quadros/v10_top10_pets/q_0156.jpg', 'vídeo 10 ~5:10', 'novo'),
    ('SwitchBot KATA Friends', 'kata', 'tres4', 'montado', 'neutro', 'quadros/v10_top10_pets/q_0184.jpg', 'vídeo 10 ~5:55', 'novo (ovo de pelo sobre rodas)'),
    ('SwitchBot KATA Friends — rosto', 'kata', 'perto', 'montado', 'neutro', 'quadros/v10_top10_pets/q_0194.jpg', 'vídeo 10 ~6:05', 'novo'),
    ('Pophie', 'pophie', 'frente', 'montado', 'feliz', 'quadros/v10_top10_pets/q_0220.jpg', 'vídeo 10 ~7:15', 'novo'),
]


# 30/11: o que o Claude corrigiu em cada item depois das notas do doug (aparece embaixo do pedido, para ele conferir o item certo)
CORRECOES = {
    1: 'REFEITO PELO STL REAL que você achou (EMO.stl, medido e na escala 2,3): cabeça quase cúbica de 69 × 65 × 63,5 mm com cantos grandes; painel de vidro PRETO de 53,4 × 45,1 mm que SALTA 4,1 mm da frente (no meu havia aro cinza grosso e "área redonda"); moldura fina; câmera só um pontinho. Silhueta igual ao STL real: de 74,5% para 92,7% (frente 89,0 · lado 92,7 · cima 96,5).',
    2: 'REFEITO PELO STL REAL: as pernas são PLACAS EM PÉ (13,8 mm de largura × 35 mm de fundo × 44 mm de altura) com uma JANELA vazada de lado, saindo de um bloco de pé (31 × 35 mm) que fica mais para fora que a perna, sobre uma sola de 37 × 39 × 4,6 mm; antes eram colunas inclinadas e curtas (33 mm) e as pernas ficam agora com 44 mm. O "Y" que você descreveu aparece de lado como o arco da janela.',
    3: 'REFEITO PELO STL REAL: cabeça mais redonda e maior; fone com as conchas ACIMA do meio da cabeça (centro a 80,5 mm; antes abaixo), cada uma com disco de Ø31,6 e cúpula de Ø21,6 que sai 11,3 mm (a parte larga fica por dentro); arco do fone medido no real (topo a 121 mm); pés grandes como no real. O skate foi refeito antes (pré-camada menor, borda prateada, pontas curvas); o STL do EMO não tem skate, então ele ainda é estimado pela foto.',
    4: 'Expressão mantida (quase perfeita, nas palavras do doug); a cabeça, o fone, o rosto e o skate novos valem aqui também. O "designer arquitetônico" ainda precisa da sua revisão.',
    5: 'Pose igual à foto (braço esquerdo de quem olha levantado, o outro caído e curvo); gola e gota viraram PINTURA CHAPADA (sem relevo) como no original; sumiu o pingente que eu tinha posto no peito; servos dos braços ficaram dentro do corpo.',
    6: 'Expressão refeita: olhos em linhas finas inclinadas para o centro e boca grande cheia (feijão largo) na metade de baixo da viseira, como na foto.',
    7: 'Mesmos consertos do Eilik (pintura chapada, servos dentro); pose com o braço esquerdo levantado segurando a parafusadeira (agora grande), visto de frente como na foto. Ainda falta afinar as alças marrons e a espátula.',
    8: 'As "mãos" viraram RECORTES fundos no corpo (bolsos), não placas coladas; a câmera virou só um pontinho na borda de cima do vidro (antes um ressalto grande confundido com a câmera).',
}


# 30/11 (doug: "a pose do robô da imagem deve ser replicada exatamente igual"): junta:graus que o programa aplica antes da foto
POSES = {5: 'braco_e:128,braco_d:14', 6: 'braco_d:80,braco_e:35', 7: 'braco_e:-55,braco_d:-12'}


def foto(robo, vista, modo, expr, saida, pose=''):
    url = f'{URL}?foto=1&robo={robo}&vista={vista}&modo={modo}&expr={expr}' + (f'&pose={pose}' if pose else '')
    cmd = [EDGE, '--headless=new', f'--user-data-dir={PERFIL}', '--hide-scrollbars', '--window-size=900,700',
           '--virtual-time-budget=25000', '--enable-unsafe-swiftshader', f'--screenshot={saida}', url]
    subprocess.run(cmd, capture_output=True, timeout=120)
    return os.path.exists(saida) and os.path.getsize(saida) > 10000


def medicao(robo, original):
    """nota do SCAN3D (IoU do contorno) para a vista que usou esta mesma imagem; senão a melhor do robô."""
    c = os.path.join(SCAN, PASTA_SCAN.get(robo, robo), 'fidelidade.json')
    if not os.path.exists(c):
        return None, None
    try:
        vs = [v for v in json.load(open(c, encoding='utf-8')) if 'nota_pct' in v]
    except (OSError, ValueError):
        return None, None
    if not vs:
        return None, None
    nome_img = os.path.basename(original)
    mesma = [v for v in vs if os.path.basename(v.get('imagem', '')) == nome_img]
    v = (mesma or sorted(vs, key=lambda x: -x['nota_pct']))[0]
    sob = os.path.join(SCAN, PASTA_SCAN.get(robo, robo), f"vista_{v['nome']}_sobreposicao.png")
    return v, (sob if os.path.exists(sob) else None)


def main():
    os.makedirs(os.path.join(AQUI, 'replicas'), exist_ok=True)
    so = set(sys.argv[1:])
    linhas, notas = [], []
    for i, (nome, robo, vista, modo, expr, orig, fonte, pedido) in enumerate(PARES, 1):
        saida = os.path.join(AQUI, 'replicas', f'{i:02d}_{robo}_{vista}_{modo}.png')
        if not so or str(i) in so or robo in so:
            ok = foto(robo, vista, modo, expr, saida, POSES.get(i, ''))
            print(f'{i:02d} {nome}: {"ok" if ok else "FALHOU"}', flush=True)
            time.sleep(0.5)
        v, sob = medicao(robo, orig)
        if v and os.path.basename(v.get('imagem', '')) == os.path.basename(orig):
            notas.append(v['nota_pct'])
        nota = (f'<b>{v["nota_pct"]:.1f}%</b> de contorno igual (vista "{html.escape(v["nome"])}"; faltou {v.get("faltou_pct", 0):.1f}%, sobrou {v.get("sobrou_pct", 0):.1f}%)'
                if v else 'sem medição automática para esta vista')
        rel_sob = os.path.relpath(sob, AQUI).replace(os.sep, '/') if sob else ''
        linhas.append(f'''<section><h2>{i:02d}. {html.escape(nome)}</h2>
<p class="pedido">Pedido do doug: {html.escape(pedido)}</p>
{('<p class="pedido" style="border-left:4px solid #8ad98f;padding-left:8px"><b>Correção do Claude (30/11, depois das suas notas):</b> ' + html.escape(CORRECOES[i]) + '</p>') if i in CORRECOES else ''}
<div class="par">
<figure><img src="{html.escape(orig)}" loading="lazy"><figcaption>ORIGINAL — {html.escape(fonte)}</figcaption></figure>
<figure><img src="replicas/{os.path.basename(saida)}" loading="lazy"><figcaption>RÉPLICA ROBOFICINA — robô "{robo}", vista {vista}, {modo}, expressão {expr}</figcaption></figure>
</div>
<p class="nota">Medição do SCAN3D: {nota}</p>
{f'<details><summary>ver a sobreposição do contorno (cinza = igual, vermelho = sobrou na réplica, verde = faltou)</summary><img src="{html.escape(rel_sob)}" loading="lazy" class="sob"></details>' if rel_sob else ''}
</section>''')
    media = sum(notas) / len(notas) if notas else 0
    doc = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>ROBOFICINA — original × réplica</title>
<style>body{{font-family:Segoe UI,sans-serif;background:#1b1e2a;color:#e9ebf2;margin:0;padding:24px;font-size:15px}}h1{{margin:0 0 6px}}p{{color:#b3b9c9}}
section{{margin:26px 0;padding:16px;border:1px solid #3a3f50;border-radius:14px;background:#232736}}h2{{margin:0 0 6px;font-size:18px}}
.pedido{{margin:0 0 10px;color:#e3b673}}.nota{{margin:8px 0 0}}.par{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0}}
img{{width:100%;border-radius:10px;background:#000;aspect-ratio:9/7;object-fit:contain}}img.sob{{aspect-ratio:auto;margin-top:8px}}
figcaption{{font-size:13px;color:#b3b9c9;margin-top:6px}}summary{{cursor:pointer;color:#93c4cf;margin-top:6px}}
@media (max-width:700px){{.par{{grid-template-columns:1fr}}}}</style></head><body>
<h1>ROBOFICINA — original ao lado da réplica (v2)</h1>
<p>Gerado em {time.strftime('%d/%m/%Y %H:%M')} pelo gerar_galeria.py. Esquerda: foto do doug ou quadro dos vídeos. Direita: a réplica 3D montada peça por peça.
Embaixo de cada par: a nota medida pelo SCAN3D (quanto o contorno da réplica cobre o contorno do original, na melhor posição). Média das vistas medidas: <b>{media:.1f}%</b>.
A nota cai quando a foto tem mão, mesa ou outro objeto colado no robô (o recorte pega junto); isso está dito em cada caso no relatório.</p>
{''.join(linhas)}</body></html>'''
    with open(os.path.join(AQUI, 'GALERIA_ORIGINAL_X_REPLICA.html'), 'w', encoding='utf-8') as f:
        f.write(doc)
    print('galeria:', os.path.join(AQUI, 'GALERIA_ORIGINAL_X_REPLICA.html'), f'média {media:.1f}%')


if __name__ == '__main__':
    sys.exit(main())
