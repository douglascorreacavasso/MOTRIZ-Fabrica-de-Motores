# -*- coding: utf-8 -*-
"""gerar_galeria_bmo.py — GALERIA_BMO_COMPLETA.html: o BMO (Bimo, de Hora de Aventura) do Bren Poly, completo: fotos do original de vários ângulos de um lado,
o 3D que gira (feito dos STL do criador) do outro; rostos do agente; lógica do agente (diagramas do vídeo + máquina de estados); hardware, CAD, medidas e fontes.
Reaproveita o visor 3D e o estilo de gerar_galeria_3d.py (mesmo CSS/JS). Claude, 01/12/2026 (pedido do doug: "cadê o Bimo?... eu quero tudo").
Antes: o programa aberto + web/exportar3d.js grava PROGRAMA\\SAIDA\\galeria3d\\bmo.json. Depois: Feedbacks\\_montar\\padronizar.py (salvar-sozinho)."""
import html
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(os.path.dirname(AQUI), 'PROGRAMA')
THREE = r'E:\PROJETOS\_COMUM\_NUCLEO_ROBOS\web\vendor\three\three.module.min.js'
SAIDA = os.path.join(AQUI, 'GALERIA_BMO_COMPLETA.html')
src = open(os.path.join(AQUI, 'gerar_galeria_3d.py'), encoding='utf-8').read()
CSS = re.search(r"css = '''(.*?)'''", src, re.S).group(1)
JS = re.search(r"js = r'''(.*?)'''", src, re.S).group(1)
VISTAS = re.search(r"VISTAS = '''(.*?)'''", src, re.S).group(1)
CSS += '''
table.t{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0}table.t th,table.t td{border:1px solid var(--bd);padding:5px 8px;text-align:left;vertical-align:top}table.t th{background:rgba(120,130,150,.15)}
.faces{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px}.faces figure{margin:0}.faces img{width:100%;border-radius:8px;border:1px solid var(--bd)}.faces figcaption{font-size:12px;margin-top:2px}
.fotos.g img{height:150px}.nota{background:rgba(80,160,120,.12);border:1px solid var(--bd);border-radius:10px;padding:8px 12px;margin:8px 0;font-size:14px}
code{background:rgba(120,130,150,.18);padding:1px 5px;border-radius:5px}
'''


def fotos(lista, classe=''):
    return '<div class="fotos %s">' % classe + ''.join(f'<a href="{html.escape(f)}" class="foto" title="{html.escape(t)}"><img src="{html.escape(f)}" loading="lazy" alt="{html.escape(t)}"></a>' for f, t in lista if os.path.exists(os.path.join(AQUI, f))) + '</div>'


Qv7, Qv8 = 'quadros/v07_bmo_build/q_%04d.jpg', 'quadros/v08_bmo_upgrade/q_%04d.jpg'
ANGULOS = [('bmo_fotos/printables_bren_1.jpg', 'Frente, 3/4 (Printables, Bren Poly)'), ('bmo_fotos/printables_bren_2.jpg', 'Traseira: 5 ventilações e a escotilha (Printables)'),
           (Qv7 % 1, 'Frente (vídeo 7, quadro 1)'), (Qv7 % 241, 'Lado e ventilações nas mãos (v07 q_0241)'), (Qv7 % 229, 'Montagem: placa da frente aberta (v07)'), (Qv7 % 232, 'Placa da frente e interior (v07)'),
           (Qv7 % 235, 'Braço com pino (v07)'), (Qv7 % 238, 'Perna com pino (v07)'), (Qv7 % 250, 'Demo de frente (v07)'), (Qv7 % 289, 'Jogando com os botões (v07)'), (Qv7 % 301, 'Jogando, mais perto (v07)'),
           (Qv8 % 13, 'Mexendo na tela (vídeo 8)'), (Qv8 % 16, 'Nas mãos (vídeo 8)'), (Qv8 % 166, 'Com o novo cérebro (vídeo 8)'), (Qv8 % 70, 'Rosto de perto (vídeo 8)'),
           (Qv7 % 169, 'O BMO original, desenho da série (vídeo 7, quadro 169)')]
LOGICA = [(Qv7 % 85, 'Diagrama: esperar → ouvir → pensar → falar (v07)'), (Qv7 % 97, 'Os quatro estados com os rostos (v07)'), (Qv7 % 124, 'Laço com ferramentas (v07)'),
          (Qv7 % 151, 'Laço: texto → LLM → ferramenta? (v07)'), (Qv7 % 172, 'Estados e saídas (v07)'), (Qv7 % 181, 'Agente com ferramentas (v07)'), (Qv7 % 190, 'Ferramentas: busca, câmera (v07)'), (Qv7 % 196, 'RAG: busca na internet (v07)')]
HARD = [(Qv7 % 10, 'Raspberry Pi 5 (v07)'), (Qv7 % 16, 'Tela Freenove 5" (v07)'), (Qv7 % 22, 'Placa com câmera (v07)'), (Qv7 % 28, 'Feather 32u4 (v07)'),
        (Qv7 % 40, 'Mock-up 2D dos botões (v07)'), (Qv7 % 43, 'PCB no KiCad (v07)'), (Qv7 % 46, 'Botões no Blender (v07)'), (Qv7 % 52, 'Caixa no Blender (v07)'), (Qv7 % 64, 'Corpo no Blender (v07)'),
          (Qv7 % 73, 'Pintura (v07)'), (Qv7 % 76, 'Peça impressa (v07)'), (Qv7 % 217, 'Placa da frente impressa (v07)'), (Qv7 % 223, 'Corpo aberto com a eletrônica (v07)')]
FACES = [('idle_01', 'idle: esperando (olhinhos fechados)'), ('listen_01', 'listening 1: ouvindo'), ('listen_02', 'listening 2: ouvindo (sorriso)'), ('thinking_01', 'thinking 1'), ('thinking_02', 'thinking 2'),
         ('thinking_03', 'thinking 3'), ('thinking_04', 'thinking 4'), ('speaking_01', 'speaking 1: falando'), ('speaking_02', 'speaking 2'), ('speaking_03', 'speaking 3'),
         ('capturing_01', 'capturing: olhando (foto)'), ('error_01', 'error: erro'), ('warmup_01', 'warmup: carregando')]

dados = open(os.path.join(PROG, 'SAIDA', 'galeria3d', 'bmo.json'), encoding='utf-8').read()
lib = open(THREE, encoding='utf-8').read()
assert '</script' not in lib

MEDIDAS = '''<table class="t"><tr><th>Peça</th><th>Antes (eu estimava pelos quadros do vídeo)</th><th>STL real do criador (Printables)</th><th>No programa agora</th></tr>
<tr><td>Corpo</td><td>150 × 190 × 66 mm (7% maior)</td><td>140 × 178 × 60 mm; com a placa da frente 64 mm de fundo</td><td>os próprios STL: 140 × 178 × 64 mm (187 mm com as pernas)</td></tr>
<tr><td>Janela da tela</td><td>114 × 68 mm</td><td>109,3 × 65,3 mm (tela Freenove 5" = 108 × 64,8 mm)</td><td>igual</td></tr>
<tr><td>Direcional (centro, a partir do fundo do corpo)</td><td>(−38 ; 56)</td><td>(−34,9 ; 50,1), 26 × 26 mm</td><td>igual</td></tr>
<tr><td>Botão triângulo</td><td>(22 ; 63)</td><td>(18,0 ; 54,9), 16 × 14 mm</td><td>igual</td></tr>
<tr><td>Botão verde</td><td>(48 ; 56), Ø11</td><td>(47,4 ; 47,1), Ø12,5 mm (furo Ø10,2)</td><td>igual</td></tr>
<tr><td>Botão vermelho</td><td>(32 ; 32), Ø22 (furo Ø24)</td><td>(24,2 ; 27,8), Ø20 mm</td><td>igual</td></tr>
<tr><td>Fenda do cartucho e LED</td><td>fenda 72 × 6; LED Ø7,6</td><td>fenda 66,8 × 7,8 em (−16,9 ; 77,1); LED Ø7,2 em (38,6 ; 77,1)</td><td>igual</td></tr>
<tr><td>2 portas USB</td><td>(−46 ; 18) e (−26 ; 18)</td><td>(−41,5 ; 16) e (−21,5 ; 16), 15,5 × 8,5 mm</td><td>igual</td></tr>
<tr><td>Braços</td><td>presos no meio do corpo, cor do corpo</td><td>pino Ø5 na lateral (x ±70 ; y 39 do fundo), peças azuis de 46 × 45 × 24 mm</td><td>igual (+ servo)</td></tr>
<tr><td>Pernas</td><td>pernas retas</td><td>pé curvo para a frente de 22 × 23 × 69 mm, azul</td><td>igual (+ servo)</td></tr>
<tr><td>Letras BMO, ventilação, escotilha</td><td>letras e tampa traseira</td><td>5 ventilações na traseira, furos do alto-falante, moldura 112 × 72 mm + porta deslizante</td><td>igual</td></tr></table>'''

LOGICA_HTML = '''<p>Fonte: vídeo <a href="https://youtu.be/l5ggH-YhuAw">l5ggH-YhuAw</a> (Bren Poly, 7:15–15:49 e 17:00–19:00) e <code>agent.py</code> (1081 linhas, MIT) em <a href="https://github.com/brenpoly/be-more-agent">github.com/brenpoly/be-more-agent</a>. O porte para o programa está em <code>PROGRAMA\\web\\bmo_agente.js</code> (69 testes em <code>PROGRAMA\\testes\\bmo_agente_teste.mjs</code>).</p>
<table class="t"><tr><th>Estado</th><th>O que faz no original</th><th>No programa</th></tr>
<tr><td><b>warmup</b></td><td>carrega o modelo de texto na memória (<code>keep_alive -1</code>) e toca uma saudação</td><td>rosto "Loading…", <code>aquecer()</code></td></tr>
<tr><td><b>idle</b></td><td>fica esperando a palavra de despertar (OpenWakeWord, "Hey BMO", limiar 0,5) ou o botão Enter (PTT, trava de 0,5 s)</td><td>rosto idle; <code>BotaoPTT</code>; "Ei, BMO" no chat</td></tr>
<tr><td><b>listening</b></td><td>grava até 1,5 s de silêncio (limiar 0,006, blocos de 50 ms, máx. 30 s) e transcreve com Whisper</td><td><code>detectarSilencio()</code> e rosto ouvindo</td></tr>
<tr><td><b>thinking</b></td><td>manda a conversa (prompt de sistema + últimas 10 mensagens) para o Gemma 3 (1B) via Ollama; toca sons de espera ("Computing…")</td><td>frase de espera sorteada e rosto pensando</td></tr>
<tr><td><b>capturing</b></td><td>se o modelo pediu <code>capture_image</code>: foto da câmera e a pergunta volta ao laço com a imagem para o Moondream (modelo de visão)</td><td>rosto "olhando"; resposta de visão simulada</td></tr>
<tr><td><b>speaking</b></td><td>cada sentença pronta (termina em . ! ? ou quebra de linha) entra na fila do Piper TTS enquanto o texto ainda chega</td><td><code>DivisorSentencas</code>; fala do programa</td></tr>
<tr><td><b>error</b></td><td>"Brain Freeze!" quando o LLM falha</td><td>rosto de erro</td></tr></table>
<table class="t"><tr><th>Ferramenta (JSON do LLM)</th><th>Apelidos aceitos</th><th>O que acontece</th></tr>
<tr><td><code>{"action":"get_time"}</code></td><td>check_time</td><td>devolve a hora; o LLM resume em uma frase</td></tr>
<tr><td><code>{"action":"search_web","value":"…"}</code></td><td>google, browser, news, search_news</td><td>DuckDuckGo (notícias; se vazio, texto); resultado cortado em 300 caracteres; resume. No programa: sempre "sem internet" (o programa não usa a internet)</td></tr>
<tr><td><code>{"action":"capture_image"}</code></td><td>look, see</td><td>tira foto e responde com o modelo de visão</td></tr>
<tr><td>qualquer outra coisa</td><td>—</td><td>com valor de várias palavras vira fala (<code>CHAT_FALLBACK</code>); senão "I am not sure how to do that."</td></tr></table>
<div class="nota"><b>Peculiaridade do original mantida:</b> a mensagem do usuário não é guardada na memória (só as respostas do robô). <b>"forget everything"</b> ou <b>"reset memory"</b> apaga a memória. O botão vermelho do programa acorda o BMO como o Enter do original.</div>
<div class="nota"><b>Oficina de Programação:</b> exemplo novo "BMO: botão de gravar (PTT) com trava de 0,5 s" (aba Oficinas): o Arduino simulado liga e desliga o LED de gravação e ignora toques em meio segundo, como o <code>agent.py</code>; no BMO real o Feather 32u4 manda a tecla Enter (e as outras teclas do controle).</div>'''

FONTES = '''<table class="t"><tr><th>O quê</th><th>Onde</th><th>Licença</th></tr>
<tr><td>Vídeo de construção (hardware, CAD, software, montagem, demo)</td><td><a href="https://youtu.be/l5ggH-YhuAw">youtu.be/l5ggH-YhuAw</a> (Bren Poly)</td><td>vídeo do autor; só referência</td></tr>
<tr><td>Vídeo do novo cérebro e da voz (Piper, Hailo-10H, LLM-8850)</td><td><a href="https://youtu.be/W5bdM9yIEiY">youtu.be/W5bdM9yIEiY</a></td><td>vídeo do autor; só referência</td></tr>
<tr><td>Código do agente</td><td><a href="https://github.com/brenpoly/be-more-agent">github.com/brenpoly/be-more-agent</a></td><td>MIT (brenpoly, 2026)</td></tr>
<tr><td>STL (corpo, placa da frente, botões, letras, escotilha, braços, pernas, extras) e a placa dos botões (Gerber)</td><td><a href="https://www.printables.com/model/1582055-bmo-from-adventure-time-local-ai-agent-project">Printables 1582055</a></td><td>CC BY-NC (README do GitHub: BY-NC-SA 4.0): só uso não comercial, com crédito</td></tr>
<tr><td>Voz BMO afinada (Piper)</td><td><a href="https://github.com/brenpoly/be-more-agent/releases/tag/v1.0-voice">release v1.0-voice</a></td><td>não baixada (o programa não usa modelo de voz de fora)</td></tr>
<tr><td>Cérebro alternativo com acelerador Hailo</td><td><a href="https://github.com/moorew/be-more-hailo/">moorew/be-more-hailo</a></td><td>citado no vídeo 2; não baixado</td></tr>
<tr><td>Outros modelos abertos de BMO (não usados)</td><td>cyrcaleb/BMO (16 STL, tela de 8"); Cults3D, Thangs e Thingiverse: caixas de Raspberry Pi em forma de BMO</td><td>ver cada um</td></tr>
<tr><td>Fotos de todos os ângulos</td><td>as 2 do Printables + quadros dos vídeos 7, 8 e 9 do doug. As folhas de modelo do site Adventure Time Wiki (Fandom) bloqueiam download automático; ficam como link: <a href="https://adventuretime.fandom.com/wiki/BMO">adventuretime.fandom.com/wiki/BMO</a></td><td>personagem © Cartoon Network / Warner Bros. Discovery; projeto de fã, não comercial</td></tr></table>
<p class="obs">Peças baixadas ficam em <code>E:\\PROJETOS\\ROBOFICINA\\MATERIAL_BASE\\bmo_brenpoly</code> (STL originais, código, fotos e FONTES.txt). STL em milímetros prontos para imprimir: <code>PROGRAMA\\SAIDA\\STL_impressao\\bmo_oficial</code> (o arquivo original vem em metros: 0,14 = 140 mm).</p>'''

secoes = []
faces_html = '<div class="faces">' + ''.join(f'<figure><img src="bmo_fotos/faces/{n}.png" alt="{html.escape(t)}"><figcaption>{html.escape(t)}</figcaption></figure>' for n, t in FACES) + '</div>'
secoes.append(f'''<section class="item" id="s_bmo"><h2>01. BMO do Bren Poly — fotos do original × 3D que gira</h2>
<p class="obs">O 3D é feito dos STL do próprio criador (modelo aberto do Printables), não mais estimado pelos quadros do vídeo. {len(ANGULOS)} fotos.</p>
<div class="par"><figure class="lado"><figcaption>FOTOS DO ORIGINAL (clique para ampliar)</figcaption>{fotos(ANGULOS)}</figure>
<figure class="lado"><figcaption>RÉPLICA EM 3D — arraste para girar, roda do mouse ou pinça para aproximar, duplo clique volta</figcaption>
<div class="v3d" data-robo="bmo"><canvas></canvas><div class="carregando">3D aparece quando esta parte da página entra na tela…</div></div>{VISTAS}</figure></div>
<script type="application/json" id="d_bmo">{dados}</script></section>''')
secoes.append(f'''<section class="item" id="s_faces"><h2>02. Rostos e estados do agente (os PNG do criador)</h2>
<p class="obs">Na tela do BMO do programa aparece o rosto do estado em que o agente está. Fonte: pasta <code>faces/</code> do be-more-agent (MIT).</p>{faces_html}
<p class="obs">Mapeamento: esperando → idle · ouvindo → listening · pensando → thinking · falando → speaking · erro → error · foto → capturing · carregando → warmup · feliz → listening 2 · rindo → speaking 3.</p></section>''')
secoes.append(f'''<section class="item" id="s_logica"><h2>03. A lógica do agente: vídeo e código</h2>{LOGICA_HTML}<figure><figcaption>DIAGRAMAS DO VÍDEO (clique para ampliar)</figcaption>{fotos(LOGICA, 'g')}</figure></section>''')
secoes.append(f'''<section class="item" id="s_hardware"><h2>04. Hardware, CAD, medidas e fontes</h2>
<p class="obs">Lista de materiais do vídeo e do Printables: Raspberry Pi 5 (16 GB) · câmera v2 · Pimoroni NVMe Base Duo · UPS Geekworm X1203 · tela Freenove 5" 800×480 · Feather 32u4 Basic Proto · microfone e alto-falante USB mini · 7 chaves de 6 mm · 16 ímãs 5×2 mm · bateria de lítio 3,7 V · placa dos botões feita no KiCad.</p>
<figure><figcaption>HARDWARE E COMO O CRIADOR MODELOU (quadros do vídeo)</figcaption>{fotos(HARD, 'g')}</figure>
<h3>Medidas: STL real × o que eu tinha estimado</h3>{MEDIDAS}<h3>Fontes e licenças</h3>{FONTES}</section>''')

pagina = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ROBOFICINA — BMO completo</title><style>{CSS}</style></head><body>
<header><h1>ROBOFICINA — o BMO (Hora de Aventura) completo</h1>
<p>Gerada em 01/12/2026. 3D dos STL do criador, rostos do agente, lógica do vídeo e do código, hardware e fontes. Marque cada bloco (✅ ❌ 🟡) e escreva o que está diferente: tudo é salvo sozinho.</p></header>
{''.join(secoes)}
<div id="luz"><img alt=""></div>
<script id="lib" type="text/plain">{lib}</script>
<script type="module">{JS}</script></body></html>'''
open(SAIDA, 'w', encoding='utf-8').write(pagina)
print(SAIDA, round(len(pagina) / 1e6, 1), 'MB')
