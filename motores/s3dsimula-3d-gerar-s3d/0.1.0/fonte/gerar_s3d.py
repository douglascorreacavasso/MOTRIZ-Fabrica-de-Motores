# Gera as telas V2 do S3D · Simula 3D (Claude, 16/11/2026). Escreve só em TELAS_V2.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from s3d_pecas import *

SAIDA = r'E:\PROJETOS NERAEL\21 - S3D – Simula 3D\TELAS_V2'

FITA = [('tela_01_inicio.html', 'Início', 'cubo'), ('tela_02_circuito.html', 'Circuito', 'chip'),
        ('tela_03_mundo3d.html', 'Mundo 3D', 'robo'), ('tela_04_celulares.html', 'Celulares', 'tela'),
        ('tela_05_rastreio.html', 'Rastrear placas', 'sonar'), ('tela_07_comparar.html', 'Simulação × placa', 'alvo'),
        ('tela_08_moldes.html', 'Moldes', 'livro'), ('tela_09_grafo.html', 'Grafo', 'grafo'),
        ('tela_10_recursos.html', 'Motores e RAM', 'raio'), ('tela_13_relatorio.html', 'Relatórios', 'nota')]

STATUS_PADRAO = ('<span class="motor"><i class="p"></i>Motor pesado ativo: <b>simavr (Uno R3)</b></span>'
                 '<span>Relógio único: <b class="mono">00:01:12,480</b> · <b>0,62×</b> do tempo real</span>'
                 '<span>RAM reservada 3,4 de 16 GB</span><span>Porta COM3: dono S3D</span>'
                 '<span>Grafo: s3d.gep.sqlite · 1.284 nós · 3.912 arestas</span><span style="margin-left:auto">Processador (placa de vídeo: opcional, desligada)</span>')

def pagina(arq, titulo, ativa, corpo, classe='c2', status=STATUS_PADRAO, extra_css='', fora=''):
    abas = []
    for a, nome, ic in FITA:
        on = ' on' if a == ativa else ''
        abas.append(f'<a href="{a}" class="b{on}" data-ico="{ic}" data-t="16">{nome}</a>')
    aj = ' on' if ativa == 'tela_12_ajuda.html' else ''
    cf = ' on' if ativa == 'tela_11_config.html' else ''
    html = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>S3D · Simula 3D — {titulo}</title>
<link rel="stylesheet" href="../../_MOLDURA_WINDOWS/moldura.css"><script src="../../_MOLDURA_WINDOWS/icones.js"></script>
<link rel="stylesheet" href="s3d.css"><script src="s3d.js"></script>
<style>{extra_css}</style></head><body><div class="janela">
<div class="titulo"><span class="app" data-ico="cubo" data-t="12"></span><b>S3D · Simula 3D</b> — {titulo}<div class="ctrl"><span>—</span><span>☐</span><span>✕</span></div></div>
<div class="fita">{''.join(abas)}<span class="sep"></span><a href="tela_12_ajuda.html" class="b{aj}" data-ico="livro" data-t="16">Modo instrução</a><a href="tela_11_config.html" class="b{cf}" data-ico="engrenagem" data-t="16">Configurações</a></div>
<div class="corpo {classe}">{corpo}</div>
<div class="status">{status}</div></div>
{fora}
<div class="selo">Tela proposta pelo Claude · 16/11/2026 · protótipo V2 (não é o programa pronto)</div></body></html>'''
    with open(os.path.join(SAIDA, arq), 'w', encoding='utf-8') as f:
        f.write(html)

def lateral(itens, on):
    return '<div class="vidro barra-lateral">' + ''.join(
        f'<div class="ferr{" on" if n == on else ""}" data-ico="{ic}" data-t="20">{n}</div>' for n, ic in itens) + '</div>'

# ======================================================================================
# Cena do circuito (usada na tela 02 e na 12)
def cena_circuito(escala=0.84, rot='rotateX(56deg) rotateZ(-27deg)', larg=940, alt=730, desloc=(0, 0)):
    pecas_pb = (resistor(150, 64) + led(222, 70, '#ef4444', True) + resistor(280, 64, ('#c0392b', '#c0392b', '#7b3f00', '#c9a227'))
                + led(352, 70, '#22c55e', False) + botao(430, 120) + capacitor(520, 70) + pot(360, 136))
    fios = f'''<svg width="1040" height="660" style="position:absolute;left:0;top:0;overflow:visible;transform:translateZ(17px)">
<defs><filter id="sf" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="2"/></filter></defs>
<g fill="none" stroke-linecap="round" opacity=".55" filter="url(#sf)" stroke="#000" stroke-width="6" transform="translate(4,6)">
<path d="M197 580 C197 650 380 650 392 552"/><path d="M207 580 C212 630 400 628 406 536"/><path d="M217 391 C235 250 690 300 828 196"/>
<path d="M239 391 C250 300 470 300 480 232"/><path d="M154 391 C150 120 600 70 686 140"/><path d="M275 391 C300 470 500 470 572 430"/></g>
<g fill="none" stroke-linecap="round">
<path d="M197 580 C197 650 380 650 392 552" stroke="#ef4444" stroke-width="5"/>
<path d="M207 580 C212 630 400 628 406 536" stroke="#111827" stroke-width="5"/><path d="M207 580 C212 630 400 628 406 536" stroke="#9ca3af" stroke-width="1.5" stroke-dasharray="6 6"/>
<path d="M217 391 C235 250 690 300 828 196" stroke="#f97316" stroke-width="4"/>
<path d="M239 391 C250 300 470 300 480 232" stroke="#22c55e" stroke-width="4"/>
<path d="M248 391 C262 310 480 310 490 232" stroke="#eab308" stroke-width="4"/>
<path d="M154 391 C150 120 600 70 686 140" stroke="#38bdf8" stroke-width="4"/>
<path d="M145 391 C138 100 590 60 674 140" stroke="#a78bfa" stroke-width="4"/>
<path d="M275 391 C300 470 500 470 572 430" stroke="#f472b6" stroke-width="4"/>
<path d="M249 580 C260 640 700 640 720 500" stroke="#2dd4bf" stroke-width="4"/>
<path d="M944 368 C990 330 980 230 846 196" stroke="#ef4444" stroke-width="4"/>
<path d="M944 384 C1000 340 990 220 838 196" stroke="#111827" stroke-width="4"/><path d="M944 384 C1000 340 990 220 838 196" stroke="#9ca3af" stroke-width="1.3" stroke-dasharray="5 5"/>
<path d="M600 368 C580 300 480 270 470 232" stroke="#ef4444" stroke-width="3.5"/>
<path d="M620 384 C610 320 510 280 500 232" stroke="#111827" stroke-width="3.5"/>
</g>
<g class="fiotxt"><text x="186" y="606" fill="#fca5a5">5V</text><text x="214" y="606" fill="#e5e7eb">GND</text><text x="205" y="378" fill="#fdba74">D9</text>
<text x="232" y="378" fill="#86efac">D7</text><text x="252" y="370" fill="#fde047">D6</text><text x="140" y="378" fill="#7dd3fc">SDA</text><text x="118" y="366" fill="#c4b5fd">SCL</text>
<text x="270" y="378" fill="#f9a8d4">D3</text><text x="240" y="606" fill="#5eead4">A0</text><text x="835" y="186" fill="#fdba74">SINAL</text><text x="470" y="246" fill="#86efac">TRIG</text>
<text x="694" y="134" fill="#7dd3fc">SDA</text><text x="384" y="566" fill="#fca5a5">+5V</text><text x="410" y="530" fill="#e5e7eb">GND</text></g></svg>'''
    pecas = (uno(40, 380) + protoboard(360, 360, pecas_pb) + ultrassom(400, 150) + oled(620, 140) + servo(800, 150, 52))
    sombra = '<div class="sombra" style="left:46px;top:392px;width:276px;height:212px;transform:translateZ(-1px)"></div><div class="sombra" style="left:368px;top:372px;width:600px;height:200px"></div>'
    tampo = '<div style="position:absolute;left:-60px;top:-40px;width:1160px;height:760px;border-radius:30px;background:radial-gradient(ellipse at 40% 40%,#1c3d35,#0b1d19 70%);box-shadow:inset 0 0 80px rgba(0,0,0,.6)"></div>'
    tampo += '<div style="position:absolute;left:-60px;top:-40px;width:1160px;height:760px;border-radius:30px;background:linear-gradient(rgba(16,185,129,.09) 1px,transparent 1px) 0 0/40px 40px,linear-gradient(90deg,rgba(16,185,129,.09) 1px,transparent 1px) 0 0/40px 40px"></div>'
    dx, dy = desloc
    return (f'<div class="mesa" style="left:50%;top:50%;width:1040px;height:660px;margin:{-330+dy}px 0 0 {-520+dx}px;'
            f'transform:{rot} scale({escala})">{tampo}{sombra}{pecas}{fios}</div>')

# ======================================================================================
# 01 INÍCIO
def tela01():
    mini_uno = f'<div class="cena" style="height:230px;background:transparent"><div class="mesa" style="left:50%;top:50%;width:300px;height:220px;margin:-110px 0 0 -150px;transform:rotateX(55deg) rotateZ(-30deg) scale(.8)">{uno(10, 4)}</div></div>'
    carro = (cx(0, 0, 50, 230, 150, 6, 'rgba(186,230,253,.30)', nano(20, 20) + l298n(120, 30) + bateria(14, 84), 'rgba(125,211,252,.25)')
             + roda(-6, 40, -1) + roda(236, 40, 1) + roda(-6, 112, -1) + roda(236, 112, 1))
    mini_carro = f'<div class="cena" style="height:230px;background:transparent"><div class="mesa" style="left:50%;top:50%;width:240px;height:160px;margin:-80px 0 0 -120px;transform:rotateX(58deg) rotateZ(-34deg) scale(.78)"><div class="chao" style="left:-120px;top:-100px;width:480px;height:360px;border-radius:20px"></div>{carro}</div></div>'
    cels = ''.join(f'<div class="cel mini" style="position:absolute;left:{70+i*62}px;top:{14+i*8}px;width:96px;height:{150-i*8}px;padding:5px;border-radius:18px;transform:perspective(700px) rotateY(-22deg) rotateX(8deg) translateZ({-i*20}px)"><div class="tela" style="border-radius:14px;background:linear-gradient(160deg,{c},#0b1020)"><div style="padding:22px 8px;font-size:9px;color:#fff;font-weight:700">{n}</div></div></div>'
                   for i, (c, n) in enumerate([('#047857', 'Perfil A'), ('#1d4ed8', 'Perfil B'), ('#7c3aed', 'Perfil C')]))
    mini_cel = f'<div style="position:relative;height:230px;transform:scale(1.3);transform-origin:30% 10%">{cels}</div>'
    def cartao(link, ic, tit, txt, ferr, cena, etapa, tag):
        return f'''<a href="{link}" class="vidro" style="display:flex;flex-direction:column;padding:14px;position:relative;overflow:hidden">
<div class="entre"><h3 style="font-size:18px;display:flex;gap:8px;align-items:center" data-ico="{ic}" data-t="22">{tit}</h3><span class="tag {tag}">{etapa}</span></div>
{cena}<p class="sub" style="font-size:13px;line-height:1.45">{txt}</p>
<div class="peq mt" style="color:#a7f3d0">Ferramentas só deste modo: {ferr}</div>
<div class="btn" style="width:100%;justify-content:center;margin-top:auto" data-ico="play" data-t="16">Abrir</div></a>'''
    c1 = cartao('tela_02_circuito.html', 'chip', 'Testar um circuito', 'Monta o Arduino na protoboard, escreve o código e roda no simulador do chip (simavr). Avisa na hora de ligar errado: LED sem resistor, curto no 5V, pino trocado.', 'placa, fios, componentes, multímetro, osciloscópio, saída serial', mini_uno, 'Versão 1', 'ok')
    c2 = cartao('tela_03_mundo3d.html', 'robo', 'Testar um robô em 3D', 'O mesmo código do circuito move o robô num mundo com física: o sinal PWM do pino vira força no motor, o eco do sensor vira distância real até o obstáculo.', 'chão, peças 3D, motores, sensores, câmera, cenas de referência', mini_carro, 'Etapa 3', 'av')
    c3 = cartao('tela_04_celulares.html', 'tela', 'Testar um app em celulares', 'Liga celulares Android de perfis diferentes (tela, versão) para testar o mesmo app seu em grupo, com localização de teste. Só contas de teste.', 'perfis, instalar APK, localização, print, toque, zerar', mini_cel, 'Etapa 4', 'av')
    corpo = f'''<div style="display:grid;grid-template-rows:auto 1fr auto;gap:12px;min-height:0">
<div class="entre"><div><div style="font-size:30px;font-weight:700;letter-spacing:-.5px">O que você quer testar hoje?</div>
<div class="sub" style="font-size:14px">Cada modo abre só as próprias ferramentas e liga só o próprio motor pesado. O que roda em um modo fica pausado e salvo quando você troca.</div></div>
<a href="tela_05_rastreio.html" class="vidro" style="padding:12px 16px;display:flex;gap:12px;align-items:center;border-color:rgba(245,158,11,.5)"><span data-ico="sonar" data-t="30" style="color:#fbbf24"></span>
<div><b>Rastrear placas ligadas</b><div class="peq sub">2 placas na USB agora · leitura passiva, nenhuma porta aberta</div></div></a></div>
<div class="grade3" style="min-height:0">{c1}{c2}{c3}</div>
<div class="grade4">
<div class="vidro" style="padding:12px"><h3 data-ico="relogio" data-t="14" style="font-size:12px;color:var(--sub);text-transform:uppercase;letter-spacing:.8px;display:flex;gap:6px">Projetos recentes</h3>
<table><tr><td><a href="tela_02_circuito.html"><b>robo_sonar.ino</b></a></td><td class="sub">hoje 14:02</td><td><span class="tag ok">7/8 na bateria</span></td></tr>
<tr><td><a href="tela_03_mundo3d.html"><b>carrinho_desvia</b></a></td><td class="sub">ontem</td><td><span class="tag av">física 2,1%</span></td></tr>
<tr><td><a href="tela_04_celulares.html"><b>corrida_perguntas.apk</b></a></td><td class="sub">13/11</td><td><span class="tag ci">2 celulares</span></td></tr></table></div>
<div class="vidro" style="padding:12px"><h3 data-ico="raio" data-t="14" style="font-size:12px;color:var(--sub);text-transform:uppercase;letter-spacing:.8px;display:flex;gap:6px">Agora no PC</h3>
<div class="motor"><i class="p"></i>simavr (circuito) · 0,62×</div><div class="motor mt"><i class="p off"></i>Física 3D: pausada, estado salvo</div><div class="motor mt"><i class="p off"></i>Celulares: desligados (0 restos)</div>
<a href="tela_10_recursos.html" class="peq" style="display:block;margin-top:8px;color:#6ee7b7">Ver motores e RAM →</a></div>
<div class="vidro" style="padding:12px"><h3 data-ico="grafo" data-t="14" style="font-size:12px;color:var(--sub);text-transform:uppercase;letter-spacing:.8px;display:flex;gap:6px">Aprendido hoje (grafo)</h3>
<div class="peq">• <b>LED em 5V sem resistor</b> → <i>causa</i> → corrente ≈ 60 mA, LED queima <span class="tag ok">placa real 3×</span></div>
<div class="peq mt">• <b>millis() no Uno R3</b> atrasa 0,035% → ajuste só desta placa <span class="tag az">medido</span></div>
<a href="tela_09_grafo.html" class="peq" style="display:block;margin-top:8px;color:#6ee7b7">Abrir o grafo →</a></div>
<div class="vidro" style="padding:12px"><h3 data-ico="meta" data-t="14" style="font-size:12px;color:var(--sub);text-transform:uppercase;letter-spacing:.8px;display:flex;gap:6px">Ordem de construção</h3>
<div class="peq"><span class="tag ok">V1</span> Uno (simavr) + serial + rastreio USB</div><div class="peq mt"><span class="tag ci">Etapa 2</span> ESP32 (QEMU da Espressif)</div>
<div class="peq mt"><span class="tag ci">Etapa 3</span> Mundo 3D com física</div><div class="peq mt"><span class="tag ci">Etapa 4</span> Celulares (depois do teste de 1 dia no PC)</div></div>
</div></div>'''
    pagina('tela_01_inicio.html', 'Início', 'tela_01_inicio.html', corpo, 'c1',
           status='<span class="motor"><i class="p"></i>simavr pronto</span><span>Nada pesado rodando sem você pedir</span><span>Portas: COM3 livre · COM4 reservada pela 22 · Impressora 3D</span><span style="margin-left:auto">S3D V2 · protótipo</span>')

# ======================================================================================
# 02 CIRCUITO
def tela02():
    ferr = [('Selecionar', 'mao'), ('Fios', 'fio'), ('Peças', 'chip'), ('Placa', 'cubo'), ('Multímetro', 'regua'), ('Osciloscópio', 'onda'), ('Câmera', 'camera'), ('Rodar', 'play')]
    hud = '''<div style="position:absolute;left:14px;top:12px;display:flex;gap:8px;z-index:5">
<span class="btn" data-ico="play" data-t="15">Rodar</span><span class="btn s" data-ico="pausa" data-t="15">Pausar</span><span class="btn s" data-ico="mais" data-t="15">Passo 1 ms</span>
<span class="pill mono" style="background:rgba(2,15,11,.8)">t = 00:01:12,480</span><span class="pill" style="background:rgba(2,15,11,.8);color:#fcd34d" title="o circuito e o 3D andam juntos neste relógio">0,62× do tempo real</span></div>
<div style="position:absolute;right:14px;top:12px;display:flex;gap:6px;z-index:5"><span class="btn s">Cima</span><span class="btn s" style="box-shadow:inset 0 -2px 0 #10b981">Isométrica</span><span class="btn s">Lado</span></div>
<div class="rot3d" style="left:398px;top:332px;z-index:6;border-color:#ef4444">LED D3 · <b style="color:#fca5a5">ON</b> · 13,6 mA</div>
<div class="rot3d" style="left:520px;top:300px;z-index:6">LED D4 · <b style="color:#94a3b8">OFF</b></div>
<div class="rot3d" style="left:704px;top:120px;z-index:6;border-color:#f97316">Servo D9 · 1.520 µs · 92°</div>
<div class="rot3d" style="left:300px;top:150px;z-index:6;border-color:#22c55e">HC-SR04 · eco 2.432 µs → 41,7 cm</div>
<div class="rot3d" style="left:540px;top:96px;z-index:6;border-color:#38bdf8">OLED I²C 0x3C</div>
<div class="vidro" style="position:absolute;left:14px;bottom:14px;width:410px;padding:12px;z-index:6;border-color:rgba(251,191,36,.6);background:rgba(30,20,0,.75)">
<div class="linha" style="color:#fcd34d;font-weight:700" data-ico="escudo" data-t="16">Ligação perigosa no LED verde (D4)</div>
<div class="peq mt" style="line-height:1.45">Este LED está ligado direto no pino D4 sem resistor. Na placa real passariam cerca de <b>60 mA</b> e o LED queimaria (o pino aguenta 40 mA).</div>
<div class="linha mt"><a href="tela_02_circuito.html" class="btn" style="padding:6px 10px">Colocar resistor de 220 Ω</a><span class="btn s" style="padding:6px 10px">Ignorar desta vez</span><a href="tela_09_grafo.html" class="peq" style="color:#6ee7b7">por que? →</a></div></div>
<div class="vidro" style="position:absolute;right:14px;bottom:14px;padding:10px 12px;z-index:6;background:rgba(2,15,11,.8)"><div class="peq sub">Multímetro (ponta em D3 e GND)</div><div class="mono" style="font-size:22px;color:#6ee7b7">4,98 V</div></div>'''
    cena = f'<div class="vidro cena" style="padding:0">{hud}{cena_circuito(.8, desloc=(70,-95))}</div>'
    codigo = '''<div class="c">// robo_sonar.ino — desvia de obstáculo e mostra a distância</div><div><span class="k">#include</span> <span class="s">&lt;Servo.h&gt;</span></div><div><span class="k">#include</span> <span class="s">&lt;Wire.h&gt;</span></div>
<div><span class="k">const int</span> TRIG = <span class="n">7</span>, ECHO = <span class="n">6</span>, LED = <span class="n">3</span>;</div><div>Servo cabeca;</div>
<div><span class="k">void</span> <span class="fn">setup</span>() {</div><div>  Serial.<span class="fn">begin</span>(<span class="n">115200</span>);</div><div>  cabeca.<span class="fn">attach</span>(<span class="n">9</span>);</div><div>  <span class="fn">pinMode</span>(TRIG, OUTPUT); <span class="fn">pinMode</span>(ECHO, INPUT);</div><div>}</div>
<div><span class="k">void</span> <span class="fn">loop</span>() {</div><div class="hl">  <span class="k">long</span> us = <span class="fn">pulseIn</span>(ECHO, HIGH, <span class="n">30000</span>);</div><div>  <span class="k">float</span> cm = us / <span class="n">58.3</span>;</div><div>  <span class="fn">digitalWrite</span>(LED, cm &lt; <span class="n">50</span>);</div>
<div>  cabeca.<span class="fn">write</span>(cm &lt; <span class="n">50</span> ? <span class="n">150</span> : <span class="n">92</span>);</div><div>  Serial.<span class="fn">print</span>(<span class="s">"dist="</span>); Serial.<span class="fn">println</span>(cm, <span class="n">1</span>);</div><div>}</div>'''
    direita = f'''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="api" data-t="14">Código · robo_sonar.ino</h3><div class="codigo">{codigo}</div>
<div class="aviso az peq">Compilado uma vez (avr-gcc 7.3, congelado) → <b class="mono">robo_sonar.hex</b> · SHA-256 <span class="mono">3f9a…c21e</span>. O projeto estava em <span class="mono">Área de Trabalho\\Projetos Doug</span>: copiado para <span class="mono">C:\\S3D_OBRA\\p0147</span> e convertido para UTF-8 (2 acentos em comentários).</div>
<div class="entre"><h3 data-ico="chat" data-t="14" style="margin:0">Saída serial · 115200</h3><span class="peq sub">A− A+ · <span data-ico="busca" data-t="12"></span> buscar</span></div>
<div class="term" style="height:150px"><div class="h">[rodada 0147 · registro_0147.log · mostra as últimas 200 linhas]</div><div>dist=63.2</div><div>dist=58.9</div><div>dist=52.4</div><div class="w">dist=47.1   ← LED D3 ON, servo 150°</div><div>dist=44.0</div><div>dist=41.7</div></div>
<div class="grade2"><a href="tela_06_gravar.html" class="btn am" style="justify-content:center" data-ico="raio" data-t="15">Gravar na placa…</a><a href="tela_07_comparar.html" class="btn s" style="justify-content:center" data-ico="alvo" data-t="15">Comparar com a placa</a></div>
<div class="grade2"><a href="tela_08_moldes.html" class="btn s" style="justify-content:center" data-ico="livro" data-t="15">Abrir molde</a><a href="tela_03_mundo3d.html" class="btn s" style="justify-content:center" data-ico="robo" data-t="15">Levar para o 3D</a></div></div>'''
    pagina('tela_02_circuito.html', 'Bancada de circuito', 'tela_02_circuito.html', lateral(ferr, 'Fios') + cena + direita)

# ======================================================================================
# 03 MUNDO 3D
def tela03():
    ferr = [('Mover', 'mao'), ('Peças 3D', 'cubo'), ('Motores', 'engrenagem'), ('Sensores', 'sonar'), ('Medir', 'regua'), ('Cenas ref.', 'alvo'), ('Câmera', 'camera'), ('Rodar', 'play')]
    carro_topo = (nano(24, 96) + l298n(130, 70) + bateria(20, 30) + cx(76, -20, 0, 120, 8, 52, '#1663c7', silk(30, 4, 'HC-SR04', 7), '#0f4a96')
                  + cil(106, -24, 30, 16, 18, '#c7ccd2', 'radial-gradient(circle,#e5e7eb,#9ca3af)', t='rotateX(90deg)')
                  + cil(166, -24, 30, 16, 18, '#c7ccd2', 'radial-gradient(circle,#e5e7eb,#9ca3af)', t='rotateX(90deg)'))
    carro = (f'<div style="position:absolute;left:360px;top:330px;width:270px;height:180px;transform-style:preserve-3d">'
             + '<div class="sombra" style="left:-10px;top:10px;width:290px;height:180px"></div>'
             + cx(0, 0, 50, 270, 180, 6, 'rgba(186,230,253,.30)', carro_topo, 'rgba(125,211,252,.25)')
             + cx(18, 26, 26, 70, 24, 24, '#facc15', '', '#ca8a04') + cx(182, 26, 26, 70, 24, 24, '#facc15', '', '#ca8a04')
             + roda(-28, 38, -1) + roda(274, 38, 1) + cil(135, 150, 0, 14, 50, '#9ca3af', '#d1d5db') + '</div>')
    # braço robótico em 3 juntas
    garra = (cx(0, 0, 0, 34, 34, 10, '#f97316', '', '#c2410c') + cx(2, 6, 10, 8, 22, 40, '#e5e7eb', '', '#9ca3af') + cx(24, 6, 10, 8, 22, 40, '#e5e7eb', '', '#9ca3af'))
    seg2 = cx(0, 0, 0, 34, 34, 120, '#f4f4f5', cil(17, 17, 0, 18, 10, '#f97316', '#fb923c') + garra, '#a1a1aa', t='rotateX(-58deg)', extra='transform-origin:17px 17px 0')
    seg1 = cx(33, 33, 0, 34, 34, 150, '#f4f4f5', cil(17, 17, 0, 19, 10, '#f97316', '#fb923c') + seg2, '#a1a1aa')
    braco = (f'<div style="position:absolute;left:820px;top:200px;width:100px;height:100px;transform-style:preserve-3d">'
             + cil(50, 50, 0, 50, 30, '#27272a', 'radial-gradient(circle,#3f3f46,#18181b)', cil(50, 50, 0, 36, 14, '#e4e4e7', '#f4f4f5', seg1) ) + '</div>')
    obst = cx(380, 40, 0, 150, 70, 90, '#b45309', silk(30, 26, 'CAIXA 30×14×18 cm', 9, 'rgba(255,255,255,.75)'), '#78350f')
    alvo = cx(880, 470, 0, 34, 34, 34, '#dc2626', '', '#991b1b') + cx(700, 520, 0, 120, 26, 40, '#475569', '', '#334155', t='rotateZ(18deg)')
    rampa = cx(80, 120, 0, 200, 140, 24, 'linear-gradient(135deg,#334155,#1e293b)', silk(40, 60, 'RAMPA 12°', 10, 'rgba(255,255,255,.5)'), '#0f172a')
    cone = '''<svg width="1100" height="720" style="position:absolute;left:0;top:0;overflow:visible;transform:translateZ(2px)">
<defs><linearGradient id="cn" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#10b981" stop-opacity=".55"/><stop offset="1" stop-color="#10b981" stop-opacity=".04"/></linearGradient></defs>
<polygon points="470,312 360,110 580,110" fill="url(#cn)" stroke="#34d399" stroke-opacity=".5"/>
<path d="M410 170 Q470 150 530 170" stroke="#6ee7b7" fill="none" stroke-width="2" opacity=".8"/><path d="M425 215 Q470 200 515 215" stroke="#6ee7b7" fill="none" stroke-width="2" opacity=".6"/><path d="M440 260 Q470 250 500 260" stroke="#6ee7b7" fill="none" stroke-width="2" opacity=".4"/>
<path d="M495 520 C560 640 760 640 870 500" stroke="#fbbf24" stroke-width="3" stroke-dasharray="8 8" fill="none"/>
<circle cx="897" cy="487" r="30" stroke="#f87171" stroke-width="2" fill="none" stroke-dasharray="4 4"/></svg>'''
    mesa = (f'<div class="mesa" style="left:50%;top:50%;width:1100px;height:720px;margin:-360px 0 0 -550px;transform:rotateX(60deg) rotateZ(-30deg) scale(.78)">'
            f'<div class="chao" style="left:-80px;top:-60px;width:1260px;height:840px;border-radius:30px"></div>{cone}{rampa}{obst}{alvo}{carro}{braco}</div>')
    hud = '''<div style="position:absolute;left:14px;top:12px;display:flex;gap:8px;z-index:5"><span class="btn" data-ico="play" data-t="15">Rodar</span><span class="btn s" data-ico="pausa" data-t="15">Pausar</span>
<span class="pill mono" style="background:rgba(2,15,11,.8)">t = 00:00:18,240 · passo 2 ms</span><span class="pill" style="background:rgba(2,15,11,.8);color:#fcd34d">0,48× (circuito + física no mesmo relógio)</span></div>
<div class="rot3d" style="left:360px;top:120px;z-index:6;border-color:#34d399">Eco simulado: 41,7 cm · distância real na cena: 42,0 cm</div>
<div class="rot3d" style="left:330px;top:470px;z-index:6;border-color:#facc15">Motor esq. D5 PWM 178/255 → 0,052 N·m · 118 rpm</div>
<div class="rot3d" style="left:640px;top:190px;z-index:6;border-color:#f97316">Braço: base 34° · ombro 0° · cotovelo 58° (servos D10, D11, D12)</div>
<div class="rot3d" style="left:640px;top:560px;z-index:6;border-color:#f87171">Alvo: cubo 3 cm, 12 g</div>'''
    cena = f'<div class="vidro cena" style="padding:0">{hud}{mesa}</div>'
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="fio" data-t="14">Ponte pino → força (mesmo relógio)</h3>
<table><tr><th>Pino simulado</th><th>Sinal</th><th>Vira no 3D</th></tr>
<tr><td class="mono">D5 / D6</td><td>PWM 178</td><td>torque 0,052 N·m (motor TT 1:48)</td></tr><tr><td class="mono">D9</td><td>1.520 µs</td><td>servo cabeça 92°</td></tr>
<tr><td class="mono">D7 → D6</td><td>TRIG/ECHO</td><td>raio do sensor até a caixa</td></tr><tr><td class="mono">A0</td><td>0–1023</td><td>giroscópio simulado</td></tr></table>
<h3 data-ico="alvo" data-t="14" class="mt">Cenas de referência (física certa?)</h3>
<table><tr><td>Queda livre 1 m</td><td>erro 0,4%</td><td><span class="tag ok">passa</span></td></tr><tr><td>Pêndulo 50 cm</td><td>período erro 0,9%</td><td><span class="tag ok">passa</span></td></tr>
<tr><td>Colisão caixa × carro</td><td>erro 2,1% (limite 3%)</td><td><span class="tag ok">passa</span></td></tr><tr><td>12 movimentos do EMOTION</td><td>12/12 iguais</td><td><span class="tag ok">passa</span></td></tr></table>
<div class="aviso ok peq">Motor de física no processador (MuJoCo, Apache-2.0), rodando como processo separado. 14 peças paradas estão "dormindo" e não gastam cálculo. Máximo de 3 robôs ativos.</div>
<div class="aviso peq">Peça importada <b>suporte_sonar.stl</b>: malha fechada ✓ · tamanho 1,65 × 0,71 × 1,18 parecia polegadas → você confirmou <b>mm</b> e ficou 42 × 18 × 30 mm.</div>
<div class="caixa"><h4 data-ico="sonar" data-t="14">Modo sensor simulado</h4><div class="peq sub">Eco e distância para a 29 · Olha Sonar testar antes de montar o equipamento.</div></div>
<div class="grade2"><a href="tela_02_circuito.html" class="btn s" style="justify-content:center">Voltar ao circuito</a><a href="tela_13_relatorio.html" class="btn" style="justify-content:center">Ver relatório</a></div></div>'''
    pagina('tela_03_mundo3d.html', 'Mundo 3D mecânico', 'tela_03_mundo3d.html', lateral(ferr, 'Sensores') + cena + direita,
           status='<span class="motor"><i class="p"></i>Motor pesado ativo: <b>física 3D + simavr</b> (um conjunto só)</span><span>Celulares: desligados</span><span>Relógio único 0,48×</span><span>RAM reservada 4,9 de 16 GB</span><span style="margin-left:auto">Placa de vídeo: opcional (desligada → processador)</span>')

# ======================================================================================
# 04 CELULARES
def tela_app(grande=True, nome='T-01'):
    esc = 1 if grande else .5
    jog = ''.join(f'<div style="display:flex;align-items:center;gap:8px;padding:8px 10px;margin:6px 0;border-radius:12px;background:rgba(255,255,255,.08)"><span style="width:26px;height:26px;border-radius:50%;background:{c};display:grid;place-items:center;font-size:11px;font-weight:700">{j[-2:]}</span><span style="font-size:13px">Jogador {j}</span><span style="margin-left:auto;font-size:11px;color:{e}">{s}</span></div>'
                  for j, c, s, e in [('T-01', '#10b981', 'pronto', '#6ee7b7'), ('T-02', '#3b82f6', 'pronto', '#6ee7b7'), ('T-03', '#a855f7', 'na fila de RAM', '#fcd34d')])
    return f'''<div style="padding:14px 16px;color:#fff"><div style="font-size:11px;color:#a7f3d0;letter-spacing:1px">CORRIDA DAS PERGUNTAS · v0.3</div>
<div style="font-size:22px;font-weight:800;margin:6px 0 2px">Sala 4821</div><div style="font-size:12px;color:#cbd5e1">Você é <b>{nome}</b> · tema: Geografia</div>
<div style="margin:14px 0;padding:12px;border-radius:16px;background:linear-gradient(135deg,#047857,#065f46)"><div style="font-size:11px;opacity:.8">Local de teste do aparelho</div><div style="font-size:14px;font-weight:700">São Paulo · Av. Paulista</div><div style="font-size:11px;opacity:.8">−23,5614 · −46,6559 (falso, só teste)</div></div>
{jog}<div style="margin-top:14px;padding:12px;border-radius:14px;text-align:center;background:#10b981;font-weight:800">COMEÇAR (2 de 3 prontos)</div></div>'''

def tela04():
    esquerda = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:9px">
<h3 data-ico="escudo" data-t="14">Verificador do PC (antes de ligar)</h3>
<div class="peq"><span class="tag ok">ok</span> Virtualização ligada no BIOS</div><div class="peq"><span class="tag ok">ok</span> Plataforma de Hipervisor do Windows ligada</div>
<div class="peq"><span class="tag ok">ok</span> Emulador oficial do Android 35.x (pasta do S3D, versão congelada)</div>
<div class="peq"><span class="tag er">não dá</span> Android em contêiner (redroid): o núcleo do WSL2 deste PC não tem <i>binder</i>. Caminho usado: emulador oficial, um por vez na fila.</div>
<div class="peq"><span class="tag ok">ok</span> Imagem base x86_64 com tradução de apps ARM (só para desenvolvimento e teste)</div>
<h3 data-ico="raio" data-t="14" class="mt">Fila de RAM</h3>
<div class="peq">Medido: <b>2,3 GB por celular</b> · RAM livre agora: 6,1 GB (já contando a que a máquina virtual segura)</div>
<div class="peq mt">Perfil A · Pixel 7 <span class="tag ok">rodando 2,3 GB</span></div><div class="barra mt"><i style="width:100%"></i></div>
<div class="peq mt">Perfil B · tela tipo Galaxy A54 <span class="tag ok">rodando 2,3 GB</span></div><div class="barra mt"><i style="width:100%"></i></div>
<div class="peq mt">Perfil C · tela pequena 720×1600 <span class="tag av">espera 2,3 GB</span></div><div class="barra mt"><i class="am" style="width:35%"></i></div>
<div class="aviso peq mt">O circuito e a física ficam pausados (estado salvo) enquanto os celulares estão ligados: um motor pesado por vez.</div>
<h3 data-ico="relogio" data-t="14" class="mt">Desligar sozinho</h3><div class="peq">Sem uso por 20 min → desliga e zera. Restos de queda anterior: 0 (etiqueta <span class="mono">s3d-cel-*</span>).</div></div>'''
    foco = f'''<div class="vidro" style="padding:14px;display:grid;grid-template-columns:auto 1fr;gap:18px;min-height:0">
<div><div class="peq sub" style="margin-bottom:6px">Em foco · tamanho real · <b style="color:#fff">Perfil A · Pixel 7 · Android 14 · 1080×2400</b></div>
<div class="cel" style="width:330px;height:680px"><div class="tela" style="background:linear-gradient(170deg,#0f2a24,#0b1020 60%)"><div class="ilha" style="width:14px;height:14px;border-radius:50%"></div><div class="sb"><span>14:06</span><span>5G ▮▮▮ 82%</span></div>{tela_app(True, 'T-01')}</div></div></div>
<div style="display:flex;flex-direction:column;gap:12px">
<div class="peq sub">Outros celulares (clique troca o foco)</div>
<div class="linha" style="gap:16px;align-items:flex-start">
<div><div class="cel mini" style="width:150px;height:300px;padding:6px;border-radius:22px"><div class="tela" style="border-radius:17px;background:linear-gradient(170deg,#0f2550,#0b1020)"><div class="furo" style="width:8px;height:8px"></div><div style="transform:scale(.45);transform-origin:top left;width:222%">{tela_app(False, 'T-02')}</div></div></div><div class="peq mt"><b>Perfil B</b> · Android 13<br><span class="tag ok">rodando</span></div></div>
<div><div class="cel mini" style="width:136px;height:290px;padding:6px;border-radius:20px;filter:grayscale(.8) brightness(.6)"><div class="tela" style="border-radius:15px;display:grid;place-items:center"><div style="text-align:center;font-size:11px;color:#cbd5e1;padding:10px">Na fila de RAM<br>aguarda 2,3 GB</div></div></div><div class="peq mt"><b>Perfil C</b> · Android 12<br><span class="tag av">na fila</span></div></div></div>
<div class="caixa"><h4 data-ico="globo" data-t="14">Localização de teste</h4>
<svg viewBox="0 0 300 110" width="100%" height="70" preserveAspectRatio="xMidYMid slice" style="border-radius:8px;background:#0b1f1a"><path d="M0 70 L300 40 M40 0 L80 110 M150 0 L170 110 M230 0 L210 110 M0 20 L300 95" stroke="#1f4d43" stroke-width="7"/><path d="M0 70 L300 40" stroke="#2b6b5d" stroke-width="10"/><circle cx="168" cy="55" r="8" fill="#10b981"/><circle cx="168" cy="55" r="18" fill="none" stroke="#10b981" stroke-opacity=".5"/><text x="182" y="50" fill="#d1fae5" font-size="11">Av. Paulista (teste)</text></svg>
<div class="term mt" style="font-size:11.5px">adb -s emulator-5554 emu geo fix -46.6559 -23.5614</div>
</div>
<div class="caixa"><h4 data-ico="api" data-t="14">Comando único para outros programas</h4><div class="term" style="font-size:11.5px">s3d celular subir|instalar|print|tocar|zerar</div>
<div class="peq sub mt">Usado pelo 19 · CMP, 20 · VA e 26 · Chatbot. O print sai no mesmo formato de quadro do OTA.</div></div></div></div>'''
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="mais" data-t="14">App em teste</h3>
<div class="caixa"><b>corrida_perguntas_v0.3.apk</b><div class="peq sub">seu APK · 18,4 MB · assinado por você</div><div class="peq mt">Processadores: <span class="tag ok">x86_64</span> <span class="tag ok">arm64-v8a</span> → instala em todos os perfis</div></div>
<div class="grade2"><span class="btn" style="justify-content:center" data-ico="mais" data-t="15">Instalar nos 3</span><span class="btn s" style="justify-content:center" data-ico="camera" data-t="15">Tirar print</span></div>
<div class="grade2"><span class="btn s" style="justify-content:center" data-ico="mao" data-t="15">Roteiro de toques</span><a href="tela_13_relatorio.html" class="btn s" style="justify-content:center" data-ico="nota" data-t="15">Relatório</a></div>
<h3 data-ico="escudo" data-t="14" class="mt">Contas e segurança</h3>
<div class="aviso ok peq">Só contas de teste (T-01, T-02, T-03). Login com contas reais conhecidas do doug: <b>bloqueado</b>.</div>
<div class="aviso peq">Lojas, bancos e WhatsApp: <b>não simulável aqui</b>. Esses apps detectam emulador, podem banir a conta e proíbem várias contas no mesmo IP.</div>
<div class="aviso az peq">Depuração (adb) só em 127.0.0.1 · rede dos celulares isolada da rede da casa · APK só de origem conferida (seu ou F-Droid, licença anotada).</div>
<h3 data-ico="relogio" data-t="14" class="mt">Ao terminar</h3>
<span class="btn ver" style="justify-content:center" data-ico="mais" data-t="15">Zerar celulares (apaga tudo)</span>
<div class="peq sub">Imagem base compartilhada + só as diferenças por celular. Estados de teste com mais de 14 dias são limpos (hoje: 3,8 GB no disco).</div></div>'''
    pagina('tela_04_celulares.html', 'Celulares simulados', 'tela_04_celulares.html', esquerda + foco + direita, 'c5',
           status='<span class="motor"><i class="p"></i>Motor pesado ativo: <b>2 emuladores Android</b></span><span>Circuito e física: pausados, estado salvo</span><span>RAM reservada 4,6 + 1,2 (S3D) de 16 GB</span><span>Desliga sozinho em 18 min sem uso</span><span style="margin-left:auto">adb: só 127.0.0.1</span>')

# ======================================================================================
# 05 RASTREIO
def tela05():
    esquerda = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="sonar" data-t="14">Aparelhos USB que são placas</h3>
<div class="caixa" style="border-color:rgba(16,185,129,.6);box-shadow:0 0 0 1px rgba(16,185,129,.3)"><div class="entre"><b>Arduino Uno R3</b><span class="tag ok">reconhecida</span></div>
<div class="peq sub mono">COM3 · USB 2341:0043 · série 75833…D1 · chip USB ATmega16U2</div><div class="peq">Programa: robo_sonar.hex (conferido 14:02)</div></div>
<div class="caixa"><div class="entre"><b>Placa desconhecida</b><span class="tag av">escolha</span></div>
<div class="peq sub mono">COM5 · USB 1A86:7523 · chip USB CH340 (clone)</div><div class="peq">O CH340 não diz qual placa é. Escolha:</div>
<div class="linha mt" style="flex-wrap:wrap;gap:5px"><span class="pill">Nano (ATmega328P)</span><span class="pill">Uno clone</span><span class="pill">Mega 2560</span><span class="pill">outra…</span></div>
<div class="peq sub mt">A escolha fica presa à identidade da placa (USB + série + assinatura do chip), não à porta.</div></div>
<div class="caixa"><div class="entre"><b>ESP32 DevKit</b><span class="tag er">sem programa válido</span></div>
<div class="peq sub mono">COM8 · USB 10C4:EA60 · chip USB CP2102</div><div class="peq">A última gravação foi interrompida (queda às 11:40). Nada foi marcado como gravado.</div>
<a href="tela_06_gravar.html" class="btn am mt" style="padding:6px 10px">Regravar…</a></div>
<div class="peq sub">5 aparelhos USB que não são placa (teclado, mouse, pendrive, celular, câmera): ignorados e <b>não guardados</b>.</div></div>'''
    cena = f'''<div class="vidro cena" style="padding:0"><div style="position:absolute;left:16px;top:14px;z-index:5"><div style="font-size:20px;font-weight:700">Arduino Uno R3 · COM3</div><div class="peq sub">Leitura passiva: só o que o Windows informa. Nenhuma porta foi aberta, a placa não reiniciou.</div></div>
<div class="mesa" style="left:50%;top:50%;width:300px;height:220px;margin:-150px 0 0 -150px;transform:rotateX(52deg) rotateZ(-24deg) scale(1.55)"><div class="sombra" style="left:8px;top:14px;width:276px;height:212px"></div>{uno(0, 0)}</div>
<div class="rot3d" style="left:70px;top:330px;z-index:6">USB 2341:0043 → Arduino (fabricante oficial)</div><div class="rot3d" style="left:520px;top:180px;z-index:6">ATmega328P · assinatura 1E 95 0F <span class="tag ci">lida na última gravação</span></div>
<div class="rot3d" style="left:470px;top:520px;z-index:6">I²C / SPI: <b>não sabemos</b> sem sondar</div>
<div class="vidro" style="position:absolute;left:16px;right:16px;bottom:14px;padding:12px;z-index:6;background:rgba(2,15,11,.85)"><div class="entre"><div><b>O que tem ligado nos pinos?</b><div class="peq sub">Pela USB o PC só enxerga o chip conversor. Para ver sensores no I²C/SPI, a placa precisa rodar um programa de varredura, que troca o programa atual (guardamos uma cópia antes).</div></div>
<a href="tela_06_gravar.html" class="btn am" style="white-space:nowrap" data-ico="sonar" data-t="15">Sondar com autorização…</a></div></div></div>'''
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="lista" data-t="14">Registro único de portas</h3>
<table><tr><th>Porta</th><th>Dono agora</th><th></th></tr><tr><td class="mono">COM3</td><td>S3D</td><td><span class="tag ok">livre p/ S3D</span></td></tr>
<tr><td class="mono">COM4</td><td>22 · Impressora 3D (imprimindo 63%)</td><td><span class="tag er">travada</span></td></tr><tr><td class="mono">COM6</td><td>14 · EMOTION (corpo)</td><td><span class="tag er">reservada</span></td></tr>
<tr><td class="mono">COM5</td><td>ninguém</td><td><span class="tag ci">livre</span></td></tr><tr><td class="mono">COM8</td><td>ninguém</td><td><span class="tag ci">livre</span></td></tr></table>
<div class="aviso vr peq">O rastreio nunca abre COM4 nem COM6: abrir a porta reiniciaria a impressora no meio da peça ou o corpo do EMOTION.</div>
<div class="peq"><b>Serial COM3:</b> testadas 9600 · 57600 · <b>115200</b> → legível em 115200.</div><div class="peq"><b>Sem reiniciar:</b> para só ler, abre com DTR/RTS desligados; para comparar, reinicia simulação e placa juntas.</div>
<h3 data-ico="alvo" data-t="14" class="mt">Teste do rastreio</h3>
<table><tr><td>Tabela das placas do doug (6)</td><td><span class="tag ok">6/6</span></td></tr><tr><td>Desligar no meio da leitura</td><td><span class="tag ok">"sumiu"</span></td></tr><tr><td>COM3 virou COM7 (driver)</td><td><span class="tag ok">achou pela série</span></td></tr></table>
<div class="grade2 mt"><a href="tela_02_circuito.html" class="btn s" style="justify-content:center">Usar no circuito</a><a href="tela_07_comparar.html" class="btn" style="justify-content:center">Comparar</a></div></div>'''
    pagina('tela_05_rastreio.html', 'Rastrear placas', 'tela_05_rastreio.html', esquerda + cena + direita, 'c5',
           status='<span class="motor"><i class="p am"></i>Rastreio passivo (sem abrir portas)</span><span>Serviço único de portas: compartilhado com 14 · EMOTION, 22 · Impressora 3D, 29 · Sonar</span><span style="margin-left:auto">Guardado só o que é placa</span>')

# ======================================================================================
# 06 GRAVAR / SONDAR (diálogo)
def tela06():
    fundo = f'<div class="vidro cena" style="padding:0;filter:blur(3px) brightness(.45)">{cena_circuito(.8, desloc=(70,-95))}</div>'
    lat = lateral([('Selecionar', 'mao'), ('Fios', 'fio'), ('Peças', 'chip'), ('Placa', 'cubo')], 'Placa')
    direita = '<div class="vidro painel" style="filter:blur(3px) brightness(.45)"></div>'
    dialogo = '''<div style="position:absolute;left:300px;top:140px;width:840px;z-index:40" class="vidro">
<div style="padding:14px 18px;border-bottom:1px solid var(--borda)" class="entre"><div class="linha" style="font-size:16px;font-weight:700" data-ico="raio" data-t="18">Confirmar antes de mexer na placa real</div><span class="sub">✕</span></div>
<div style="padding:16px 18px;display:grid;grid-template-columns:1fr 1fr;gap:14px">
<div><div class="peq sub">O que fazer</div><div class="linha mt"><span class="pill" style="background:rgba(16,185,129,.25);border-color:#10b981">● Gravar meu programa</span><span class="pill">○ Varredura I²C/SPI (temporária)</span></div>
<table class="mt"><tr><td class="sub">Porta</td><td class="mono"><b>COM3</b> (dono: S3D, livre)</td></tr><tr><td class="sub">Placa</td><td><b>Arduino Uno R3</b></td></tr><tr><td class="sub">USB</td><td class="mono">2341:0043 · série 75833…D1</td></tr>
<tr><td class="sub">Chip</td><td>ATmega328P (assinatura 1E 95 0F)</td></tr><tr><td class="sub">Programa</td><td class="mono">robo_sonar.hex · 6.842 bytes (21%)</td></tr><tr><td class="sub">Identidade</td><td class="mono">SHA-256 3f9a…c21e (o mesmo que roda no simulador)</td></tr></table></div>
<div style="display:flex;flex-direction:column;gap:8px">
<div class="aviso ok peq">Cópia do programa que está na placa agora: <span class="mono">backups\\uno_75833_2026-11-16_14-02.hex</span> (lida antes de gravar).</div>
<div class="aviso peq">A placa vai <b>reiniciar</b> ao abrir a porta (sinal DTR). Se houver motor ou relé ligado ao circuito real, ele pode se mexer: desligue a fonte externa.</div>
<div class="aviso az peq">Só vale como "gravado" depois de ler de volta e conferir byte a byte. Se cair no meio, o rastreio mostra "sem programa válido" e oferece regravar.</div>
<div class="aviso vr peq">Portas COM4 (Impressora 3D) e COM6 (EMOTION) não aparecem aqui: não são placas de teste.</div>
<label class="linha peq mt" style="gap:8px"><span style="width:16px;height:16px;border-radius:4px;background:#10b981;display:grid;place-items:center;font-size:11px">✓</span>Conferi: esta é a minha placa de teste e nada perigoso está ligado.</label></div></div>
<div style="padding:12px 18px;border-top:1px solid var(--borda)" class="entre"><span class="peq sub">avrdude 7.x (congelado) · programa separado, conversa por linha de comando</span>
<div class="linha"><a href="tela_02_circuito.html" class="btn s">Cancelar</a><a href="tela_13_relatorio.html" class="btn am" data-ico="raio" data-t="15">Gravar e conferir</a></div></div></div>'''
    pagina('tela_06_gravar.html', 'Gravar na placa (confirmação)', 'tela_02_circuito.html', lat + fundo + direita, fora=dialogo)

# ======================================================================================
# 07 COMPARAR
def tela07():
    def onda(y, pts, cor):
        return f'<polyline points="{pts}" fill="none" stroke="{cor}" stroke-width="2.2" transform="translate(0,{y})"/>'
    sim = '0,40 60,40 60,8 160,8 160,40 260,40 260,8 360,8 360,40 460,40 460,8 560,8 560,40 640,40'
    real = '0,40 61,40 61,8 161,8 161,40 262,40 262,8 362,8 362,40 463,40 463,8 563,8 563,40 640,40'
    linhas = [('T1', 'Pisca LED 500 ms', '500,0 ms', '500,0', '500,2', '± 2 ms', 'ok'), ('T2', 'Serial texto fixo "OLA S3D"', 'igual', 'igual', 'igual', 'byte a byte', 'ok'),
              ('T3', 'analogRead A0 (pot no meio)', '512', '511', '514', '± 4', 'ok'), ('T4', 'Interrupção INT0, 100 toques', '100', '100', '100', 'exato', 'ok'),
              ('T5', 'PWM servo D9', '1.500 µs', '1.500', '1.504', '± 8 µs', 'ok'), ('T6', 'I²C: OLED 0x3C + MPU 0x68', '2 achados', '2', '2', 'exato', 'ok'),
              ('T7', 'millis() em 60 s', '60,000 s', '60,000', '60,021', '± 0,010 s', 'er'), ('T8', 'EEPROM grava/lê 512 B', 'igual', 'igual', 'igual', 'byte a byte', 'ok')]
    tab = ''.join(f'<tr><td class="mono">{a}</td><td>{b}</td><td class="sub">{c}</td><td class="mono">{d}</td><td class="mono">{e}</td><td class="sub">{f}</td><td><span class="tag {g}">{"passa" if g=="ok" else "difere"}</span></td></tr>' for a, b, c, d, e, f, g in linhas)
    centro = f'''<div class="vidro painel" style="display:flex;flex-direction:column;gap:12px">
<div class="entre"><div><div style="font-size:20px;font-weight:700">Simulação × placa real · rodada 0147</div><div class="peq sub">Bateria fixa de 8 programas de teste. Mesmo arquivo nos dois, portas separadas, os dois reiniciados juntos.</div></div>
<div class="linha"><span class="tag ok">7 passam</span><span class="tag er">1 difere</span></div></div>
<div class="grade3"><div class="caixa"><h4 data-ico="chip" data-t="14">Simulador</h4><div class="peq mono">simavr 1.7 · Uno R3 · porta virtual \\\\.\\pipe\\s3d_sim1</div><div class="peq mono">SHA-256 3f9a…c21e</div></div>
<div class="caixa"><h4 data-ico="cubo" data-t="14">Placa real</h4><div class="peq mono">COM3 · 2341:0043 · série 75833…D1</div><div class="peq mono">SHA-256 3f9a…c21e (lido de volta)</div></div>
<div class="caixa"><h4 data-ico="escudo" data-t="14">Conferência</h4><div class="peq"><span class="tag ok">arquivo idêntico</span> <span class="tag ok">portas separadas</span> <span class="tag ok">reinício junto</span></div></div></div>
<table><tr><th>Teste</th><th>O que faz</th><th>Esperado</th><th>Simulação</th><th>Placa</th><th>Tolerância</th><th></th></tr>{tab}</table>
<div class="caixa"><h4 data-ico="onda" data-t="14">Pino D3 — primeiros 3 segundos (verde: simulação · âmbar: placa)</h4>
<svg viewBox="0 0 640 110" width="100%" height="110"><g stroke="#1f3b33">{"".join(f'<line x1="{x}" y1="0" x2="{x}" y2="110"/>' for x in range(0,641,40))}</g>{onda(4, sim, "#34d399")}{onda(56, real, "#fbbf24")}<text x="566" y="104" fill="#fcd34d" font-size="11">+3 ms em 3 s</text></svg></div></div>'''
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="alvo" data-t="14">T7 difere: quem vence?</h3>
<div class="aviso vr peq"><b>A placa real vence.</b> O Uno R3 usa ressonador cerâmico de 16 MHz; esta placa anda 0,035% mais devagar que o relógio ideal do simulador.</div>
<div class="caixa"><h4>Ajuste proposto</h4><div class="peq">Modelo "relógio do Uno R3" <b>desta placa</b> (série 75833…D1): −0,035%</div><div class="peq sub mt">Medições: 3 de 3 confirmam · desvio entre elas 0,002%</div></div>
<div class="aviso az peq">O ajuste fica guardado por placa. A simulação geral do Uno só muda se melhorar sem piorar as outras 5 placas da tabela.</div>
<div class="grade2"><span class="btn" style="justify-content:center">Aplicar só nesta placa</span><span class="btn s" style="justify-content:center">Rodar de novo</span></div>
<h3 data-ico="lista" data-t="14" class="mt">Onde simuladores costumam errar</h3><div class="peq sub">Tempo longo (millis), interrupções, leitura analógica com ruído, I²C com fio longo. Os testes T3, T4 e T7 existem por isso.</div>
<h3 data-ico="grafo" data-t="14" class="mt">Vai para o grafo</h3><div class="peq">s3d:uno_r3_relogio → <i>variavel_de</i> → s3d:millis_desvio · origem uso_programa (medição em placa real)</div>
<div class="grade2 mt"><a href="tela_13_relatorio.html" class="btn s" style="justify-content:center">Relatório</a><a href="tela_09_grafo.html" class="btn s" style="justify-content:center">Ver no grafo</a></div>
<a href="tela_05_rastreio.html" class="btn s" style="justify-content:center">Trocar a placa</a></div>'''
    pagina('tela_07_comparar.html', 'Simulação × placa real', 'tela_07_comparar.html', centro + direita, 'c4')

# ======================================================================================
# 08 MOLDES
def tela08():
    moldes = [('chip', 'Pisca LED com tempo', 'Exemplos oficiais do Arduino', 'domínio público', '8/8', 'ok', 41),
              ('robo', 'Robô desviador HC-SR04', 'GitHub (projeto MIT, link guardado)', 'MIT', '7/8', 'ok', 18),
              ('engrenagem', 'Servo varredura (Sweep)', 'Biblioteca Servo (exemplo)', 'domínio público', '8/8', 'ok', 22),
              ('tela', 'Termômetro OLED + DHT22', 'GitHub (Apache-2.0)', 'Apache-2.0', '6/8', 'av', 7),
              ('robo', 'Braço 3 servos pega-cubo', 'feito no S3D', 'próprio', 'física ok', 'ok', 5),
              ('sonar', 'Sensor de eco para o Sonar', 'feito no S3D para a 29', 'próprio', 'física ok', 'ok', 3),
              ('chip', 'Semáforo com botão (interrupção)', 'Exemplo de curso aberto', 'CC-BY-SA', '8/8', 'ok', 12),
              ('raio', 'Motor DC com L298N e PWM', 'GitHub (GPL-3.0, roda separado)', 'GPL-3.0', '7/8', 'av', 9)]
    cards = ''.join(f'''<div class="vidro" style="padding:12px;{'border-color:#10b981;box-shadow:0 0 0 1px #10b981' if i==1 else ''}"><div class="entre"><span data-ico="{ic}" data-t="24" style="color:#6ee7b7"></span><span class="tag {tg}">{bt}</span></div>
<div style="font-weight:700;margin-top:8px">{n}</div><div class="peq sub">{fo}</div><div class="entre peq mt"><span class="tag ci">{lic}</span><span class="sub">{u} usos</span></div></div>''' for i, (ic, n, fo, lic, bt, tg, u) in enumerate(moldes))
    pecas3d = [('Arduino Uno R3', 'próprio do S3D', 'CC0'), ('Servo SG90', 'próprio', 'CC0'), ('HC-SR04', 'próprio', 'CC0'), ('Motor TT 1:48 + roda', 'próprio', 'CC0'), ('Desenho de referência do Uno', 'arduino.cc', 'CC-BY-SA (crédito)')]
    p3 = ''.join(f'<tr><td>{a}</td><td class="sub">{b}</td><td><span class="tag ci">{c}</span></td></tr>' for a, b, c in pecas3d)
    centro = f'''<div class="vidro painel" style="display:flex;flex-direction:column;gap:12px">
<div class="entre"><div class="linha"><span class="pill" style="background:rgba(16,185,129,.25);border-color:#10b981">Todos (61)</span><span class="pill">Circuito (38)</span><span class="pill">Robô 3D (14)</span><span class="pill">Teste de app (4)</span><span class="pill">Peças 3D (5)</span></div>
<div class="pill" data-ico="busca" data-t="14">buscar molde, sensor, placa…</div></div>
<div class="grade4">{cards}</div>
<div class="grade2"><div class="caixa"><h4 data-ico="cubo" data-t="14">Peças 3D e licença de cada uma</h4><table>{p3}</table></div>
<div class="caixa"><h4 data-ico="regra" data-t="14">Como um molde entra</h4><div class="peq">1. Guarda fonte, link e licença. 2. Compila com as ferramentas congeladas. 3. Roda a bateria de 8 testes. 4. Só aparece aqui se passar em pelo menos 6. 5. Código GPL roda como programa separado, nunca embutido.</div>
<div class="peq sub mt">O nome "Arduino" é marca: usado só para dizer com que placa o molde funciona.</div></div></div></div>'''
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="robo" data-t="14">Robô desviador HC-SR04</h3>
<div class="peq sub">Fonte: GitHub · licença MIT · baixado em 12/11 · link e autor guardados</div>
<div class="caixa"><h4>Ligações (arquivo, não nós do grafo)</h4><div class="term" style="font-size:11.5px">TRIG → D7<br>ECHO → D6<br>Servo sinal → D9<br>Motor esq. PWM → D5 (L298N ENA)<br>Motor dir. PWM → D10 (L298N ENB)<br>5V, GND → trilhos</div></div>
<div class="caixa"><h4>Bateria</h4><div class="peq">7 de 8 · T7 (millis) depende da placa</div><div class="barra mt"><i style="width:87%"></i></div></div>
<div class="caixa"><h4 data-ico="grafo" data-t="14">Lições ligadas</h4><div class="peq">• eco &lt; 2 cm vira 0 (limite do sensor)<br>• servo puxando do 5V da USB reinicia a placa → <i>corrige</i> → fonte separada</div></div>
<a href="tela_02_circuito.html" class="btn" style="justify-content:center" data-ico="chip" data-t="15">Abrir na bancada</a>
<a href="tela_03_mundo3d.html" class="btn s" style="justify-content:center" data-ico="robo" data-t="15">Abrir no mundo 3D</a>
<a href="tela_11_config.html" class="btn s" style="justify-content:center" data-ico="livro" data-t="15">Licenças e créditos</a></div>'''
    pagina('tela_08_moldes.html', 'Moldes prontos', 'tela_08_moldes.html', centro + direita, 'c4')

# ======================================================================================
# 09 GRAFO
def tela09():
    nos = [(120, 110, 'LED em 5V sem resistor', 'regra', '#f59e0b'), (420, 70, 'corrente ≈ 60 mA, LED queima', 'estado', '#ef4444'), (420, 200, 'resistor 220 Ω', 'procedimento', '#10b981'),
           (130, 300, 'servo no 5V da USB', 'padrão', '#f59e0b'), (430, 330, 'queda de tensão reinicia a placa', 'estado', '#ef4444'), (700, 330, 'fonte separada + GND comum', 'procedimento', '#10b981'),
           (720, 120, 's3d:uno_r3_relogio', 'variável', '#38bdf8'), (720, 220, 'millis desvia 0,035%', 'estado', '#38bdf8'), (240, 460, 'circuito robo_sonar (arquivo)', 'arquivo', '#64748b'),
           (560, 470, 'eco < 2 cm vira 0', 'regra', '#f59e0b')]
    ar = [(0, 1, 'causa', .82), (2, 1, 'corrige', .78), (3, 4, 'causa', .60), (5, 4, 'corrige', .60), (6, 7, 'variavel_de', .91), (8, 0, 'exemplo_de', .55), (8, 9, 'exemplo_de', .50), (8, 3, 'exemplo_de', .50)]
    svg = ''
    for a, b, t, p in ar:
        x1, y1 = nos[a][0] + 80, nos[a][1] + 18; x2, y2 = nos[b][0] + 80, nos[b][1] + 18
        svg += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#34d399" stroke-opacity="{.25+p*.6:.2f}" stroke-width="{1+p*4:.1f}"/><text x="{(x1+x2)/2+4}" y="{(y1+y2)/2-4}" fill="#a7f3d0" font-size="11">{t} · {p:.2f}</text>'
    for i, (x, y, n, t, c) in enumerate(nos):
        sel = ' stroke="#fff" stroke-width="2.5"' if i == 0 else f' stroke="{c}"'
        svg += f'<rect x="{x}" y="{y}" width="168" height="40" rx="10" fill="{c}22"{sel}/><text x="{x+10}" y="{y+17}" fill="#ecfdf5" font-size="12" font-weight="600">{n}</text><text x="{x+10}" y="{y+32}" fill="{c}" font-size="10">{t}</text>'
    centro = f'''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<div class="entre"><div><div style="font-size:20px;font-weight:700">O que o S3D aprendeu (grafo GEP)</div><div class="peq sub mono">E:\\NERAEL_GEP\\s3d.gep.sqlite · contrato GEP_V1 · ids "s3d:nome"</div></div>
<div class="linha"><span class="pill">Lições</span><span class="pill" style="background:rgba(16,185,129,.25);border-color:#10b981">Falha → causa</span><span class="pill">Placas</span><span class="pill">Física</span></div></div>
<svg viewBox="0 0 900 520" width="100%" height="520" style="background:rgba(2,15,11,.5);border-radius:12px">{svg}</svg>
<div class="grade4"><div class="caixa kpi"><b>1.284</b><span>nós (só lições e estados; circuito fica em arquivo)</span></div><div class="caixa kpi"><b>3.912</b><span>arestas causa / corrige / exemplo_de / variavel_de</span></div>
<div class="caixa kpi"><b>71%</b><span>acerto em 120 circuitos guardados fora do aprendizado (antes 64%)</span></div><div class="caixa kpi"><b>0</b><span>modelos de IA baixados no programa</span></div></div></div>'''
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="regra" data-t="14">Nó selecionado</h3>
<div class="caixa"><b>s3d:led_5v_sem_resistor</b><div class="peq sub">tipo regra · camada circuito · autor uso_programa</div>
<div class="term mt" style="font-size:11px">fatos: {"limite_pino_mA": 40, "corrente_estimada_mA": 60,<br>&nbsp;"tensao_V": 5.0, "led": "vermelho 5 mm"}</div></div>
<h3 data-ico="grafico" data-t="14">Peso por origem (aresta causa)</h3>
<div class="peq">simulação própria · 2.340 rodadas</div><div class="barra"><i class="am" style="width:60%"></i></div><div class="peq sub">para no teto de 0,60: simulação sozinha não passa disso</div>
<div class="peq mt">placa real (uso_programa) · 3 medições</div><div class="barra"><i style="width:82%"></i></div><div class="peq sub">confirmada na placa → 0,82</div>
<div class="peq mt">douglas_feedback · 1 "isso mesmo"</div><div class="barra"><i style="width:70%"></i></div>
<div class="aviso az peq mt">As contagens por origem ficam em variáveis do nó (rodadas_simuladas, confirmacoes_placa). O contrato GEP_V1 não muda; tipo novo de aresta (ex.: conectado_a) só por versão nova do contrato.</div>
<h3 data-ico="cerebro" data-t="14" class="mt">Para o Nerael</h3><div class="peq">Quando o importador do GEP existir, estas lições entram na região s3d com ponte "eh" para conceitos de eletricidade e causa física. Hoje: só no arquivo do programa.</div>
<a href="tela_07_comparar.html" class="btn s" style="justify-content:center">Ver a medição que confirmou</a></div>'''
    pagina('tela_09_grafo.html', 'Grafo de aprendizado', 'tela_09_grafo.html', centro + direita, 'c4')

# ======================================================================================
# 10 RECURSOS
def tela10():
    motores = [('simavr 1.7 (Uno, AVR)', 'circuito', 'ativo', 'p', '0,4 GB', 'processo separado (GPL-3.0)'),
               ('QEMU da Espressif (ESP32)', 'circuito', 'Etapa 2', 'p off', '—', 'ainda não instalado'),
               ('ngspice (parte analógica)', 'circuito', 'sob pedido', 'p off', '0,1 GB', 'BSD-3, só quando tem filtro/analógico'),
               ('MuJoCo (física 3D)', 'robô 3D', 'pausado, estado salvo', 'p am', '0,9 GB', 'Apache-2.0, processador'),
               ('Emulador oficial do Android', 'celulares', 'desligado', 'p off', '2,3 GB cada', 'um por vez na fila'),
               ('redroid (contêiner)', 'celulares', 'indisponível', 'p off', '—', 'sem binder no WSL2 deste PC')]
    tab = ''.join(f'<tr><td><span class="motor"><i class="{c}"></i>{a}</span></td><td>{b}</td><td>{s}</td><td class="mono">{r}</td><td class="sub">{o}</td></tr>' for a, b, s, c, r, o in motores)
    centro = f'''<div class="vidro painel" style="display:flex;flex-direction:column;gap:12px">
<div style="font-size:20px;font-weight:700">Motores, RAM e limpeza</div>
<div class="grade4"><div class="caixa kpi"><b>1</b><span>motor pesado ativo (regra: um por vez)</span></div><div class="caixa kpi"><b>3,4 GB</b><span>RAM reservada pelo S3D</span></div><div class="caixa kpi"><b>2,1 GB</b><span>presa pela máquina virtual do Windows (contada)</span></div><div class="caixa kpi"><b>0,62×</b><span>velocidade real da simulação agora</span></div></div>
<table><tr><th>Motor</th><th>Modo</th><th>Estado</th><th>RAM</th><th>Obs.</th></tr>{tab}</table>
<div class="grade2"><div class="caixa"><h4 data-ico="lista" data-t="14">Fila de reserva de RAM</h4>
<div class="peq">Antes de subir, cada motor reserva a RAM medida dele. Se não couber, espera na fila — dois pedidos ao mesmo tempo nunca "veem" a mesma RAM livre.</div>
<table class="mt"><tr><td>1</td><td>simavr</td><td><span class="tag ok">reservado 0,4 GB</span></td></tr><tr><td>2</td><td>celular Perfil C</td><td><span class="tag av">espera 2,3 GB</span></td></tr></table></div>
<div class="caixa"><h4 data-ico="escudo" data-t="14">Depois de uma queda</h4><div class="peq">Ao abrir, procura restos com etiqueta <span class="mono">s3d-*</span> e desliga antes de criar novos. Disco do Android corrompido → volta à cópia limpa da imagem base.</div>
<div class="peq mt"><span class="tag ok">hoje: 0 restos</span> <span class="tag ci">última queda: 11/11, 2 restos desligados</span></div></div>
<div class="caixa"><h4 data-ico="pasta" data-t="14">Disco</h4><div class="peq">Imagem base Android 14: 6,2 GB (1 só) · diferenças por celular: 3,8 GB · registros: 10 arquivos de 50 MB (rotativos)</div><div class="barra mt"><i class="am" style="width:42%"></i></div><div class="peq sub">limite do S3D: 25 GB · limpeza de estados com mais de 14 dias</div></div>
<div class="caixa"><h4 data-ico="salvar" data-t="14">Retomar sem misturar</h4><div class="peq">Estado da simulação salvo a cada 30 s. Cada rodada tem registro próprio numerado (registro_0147.log), então a serial de antes da queda não se mistura com a nova.</div></div></div></div>'''
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px">
<h3 data-ico="relogio" data-t="14">Relógio único</h3>
<div class="peq">Circuito, física e sensores avançam juntos, passo a passo. Se o PC não aguenta, tudo fica mais lento junto — o sinal do servo nunca chega "fora de hora".</div>
<div class="caixa"><div class="entre peq"><span>velocidade alvo</span><b>1,00×</b></div><div class="entre peq"><span>velocidade real</span><b style="color:#fcd34d">0,62×</b></div><div class="barra mt"><i class="am" style="width:62%"></i></div></div>
<h3 data-ico="raio" data-t="14" class="mt">Placa de vídeo</h3><div class="peq">Só acelera o desenho da cena 3D. Se faltar ou der erro, cai sozinho para o processador. Nada de aprendizado usa a placa de vídeo.</div>
<h3 data-ico="relogio" data-t="14" class="mt">Desligar sozinho</h3><div class="peq">Celulares: 20 min sem uso · física: pausa ao sair da aba · simavr: para ao fechar a bancada</div>
<h3 data-ico="regra" data-t="14" class="mt">Versões congeladas</h3><div class="peq mono" style="font-size:11.5px">simavr 1.7 · avr-gcc 7.3 · avrdude 7.x · MuJoCo 3.x · emulador Android 35.x</div><div class="peq sub">Atualizar só depois de rodar a coleção que já passava (61 moldes + 12 movimentos do EMOTION).</div>
<a href="tela_11_config.html" class="btn s mt" style="justify-content:center">Ajustar nas configurações</a></div>'''
    pagina('tela_10_recursos.html', 'Motores e RAM', 'tela_10_recursos.html', centro + direita, 'c4')

# ======================================================================================
# 11 CONFIG
def tela11():
    secs = [('Simulação', ['Velocidade alvo: 1,00× (o relógio único não se desliga)', 'Passo do circuito: 1 µs · passo da física: 2 ms', 'Máximo de robôs com física ativa: 3']),
            ('Pastas e texto', ['Pasta de obra sem acento nem espaço: C:\\S3D_OBRA', 'Converter .ino para UTF-8 antes de compilar: sim, avisando', 'Cópia do projeto original fica intocada']),
            ('Portas e placas', ['Usar o serviço único de portas (14, 22, 29 compartilham)', 'Rastreio: só leitura passiva por padrão', 'Ao só ler a serial: não mexer em DTR/RTS', 'Velocidades testadas: 9600, 57600, 115200, 250000']),
            ('Celulares', ['Desligar sozinho: 20 min sem uso', 'Quantos ao mesmo tempo: pela RAM medida (hoje 2)', 'adb só em 127.0.0.1 · rede isolada', 'Bloquear contas reais conhecidas: sim']),
            ('Privacidade', ['Guardar só aparelhos USB que são placa', 'Número de série de celular/pendrive: nunca guardar', 'Backups de programas da placa: 30 dias']),
            ('Aparência', ['Tamanho da letra da serial: 13 px (A− A+)', 'Contraste mínimo 4,5:1 nos dois temas', 'LED mostra texto ON/OFF além do brilho', 'Fios com nome do pino nas pontas; terra tracejado']),
            ('Aceleração', ['Placa de vídeo: opcional para desenhar o 3D', 'Se falhar: cai para o processador sem avisar erro', 'Aprendizado: sempre no processador, no grafo']),
            ('Registros', ['Arquivos rotativos de 50 MB × 10', 'Tela mostra as últimas 200 linhas; busca no resto', 'Estado salvo a cada 30 s'])]
    cards = ''.join(f'<div class="caixa"><h4>{t}</h4>' + ''.join(f'<div class="entre peq" style="padding:5px 0;border-bottom:1px solid rgba(255,255,255,.05)"><span>{i}</span><span style="width:30px;height:16px;border-radius:9px;background:#10b981;flex:none;position:relative"><i style="position:absolute;right:2px;top:2px;width:12px;height:12px;border-radius:50%;background:#fff"></i></span></div>' for i in itens) + '</div>' for t, itens in secs)
    centro = f'''<div class="vidro painel" style="display:flex;flex-direction:column;gap:12px;overflow:hidden"><div style="font-size:20px;font-weight:700">Configurações</div><div class="grade4" style="align-items:start">{cards}</div></div>'''
    lic = [('simavr', 'GPL-3.0', 'programa separado, conversa por linha de comando'), ('SimulIDE (opcional)', 'GPL-3.0', 'aberto por fora, se você quiser'), ('ngspice', 'BSD-3', 'parte analógica'),
           ('MuJoCo', 'Apache-2.0', 'física 3D'), ('QEMU da Espressif', 'GPL-2.0', 'Etapa 2, separado'), ('Emulador Android', 'licença do SDK', 'desenvolvimento e teste'),
           ('avr-gcc / avrdude', 'GPL', 'ferramentas congeladas'), ('Wokwi', 'serviço na nuvem', 'só link externo, fora do núcleo')]
    t = ''.join(f'<tr><td>{a}</td><td><span class="tag ci">{b}</span></td><td class="sub">{c}</td></tr>' for a, b, c in lic)
    direita = f'''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px"><h3 data-ico="livro" data-t="14">Licenças e créditos</h3><table>{t}</table>
<div class="aviso az peq">Infraestrutura (telas, ponte pino→força, registro de portas) escrita pelo Claude a pedido do doug. Nada disso é aprendizado do Nerael; o que ele aprende fica no grafo, com origem anotada.</div>
<div class="grade2"><a href="tela_10_recursos.html" class="btn s" style="justify-content:center">Motores e RAM</a><a href="tela_12_ajuda.html" class="btn s" style="justify-content:center">Modo instrução</a></div>
<a href="tela_01_inicio.html" class="btn" style="justify-content:center">Salvar e voltar ao início</a></div>'''
    pagina('tela_11_config.html', 'Configurações', 'tela_11_config.html', centro + direita, 'c4')

# ======================================================================================
# 12 AJUDA (modo instrução sobre a bancada)
def tela12():
    ferr = [('Selecionar', 'mao'), ('Fios', 'fio'), ('Peças', 'chip'), ('Placa', 'cubo'), ('Multímetro', 'regua'), ('Osciloscópio', 'onda'), ('Câmera', 'camera'), ('Rodar', 'play')]
    cena = f'<div class="vidro cena" style="padding:0;filter:brightness(.7)">{cena_circuito(.8, desloc=(70,-95))}</div>'
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px"><h3 data-ico="livro" data-t="14">Modo instrução · bancada de circuito</h3>
<div class="peq">Os balões explicam cada ferramenta. Clique em um balão para ver o passo a passo. Esc ou o botão abaixo desliga o modo.</div>
<div class="caixa"><h4>Primeiro circuito em 5 passos</h4><div class="peq">1. Escolha a placa (Uno).<br>2. Arraste um LED e um resistor de 220 Ω para a protoboard.<br>3. Fio do D3 até o resistor; perna curta do LED no trilho azul (GND).<br>4. Abra o molde "Pisca LED" e clique Rodar.<br>5. Quando estiver bom, "Gravar na placa…" (sempre pede confirmação).</div></div>
<div class="caixa"><h4>Atalhos</h4><div class="peq mono">F5 rodar · F6 pausar · F10 passo · Ctrl+G gravar · Ctrl+M multímetro</div></div>
<a href="tela_02_circuito.html" class="btn" style="justify-content:center">Sair do modo instrução</a><a href="tela_01_inicio.html" class="btn s" style="justify-content:center">Ajuda dos outros modos (início)</a></div>'''
    bal = [(100, 170, 'e', 1, '<b>Selecionar</b>: clica numa peça para ver valores (corrente, tensão, ângulo).'),
           (100, 255, 'e', 2, '<b>Fios</b>: arraste de um pino a outro. Cada ponta mostra o nome do pino; terra é tracejado.'),
           (100, 340, 'e', 3, '<b>Peças</b>: LED, resistor, sensor, servo, tela. Ao soltar, o S3D avisa ligação perigosa.'),
           (100, 425, 'e', 4, '<b>Placa</b>: Uno agora; ESP32 na Etapa 2. Mostra os pinos com nome.'),
           (100, 510, 'e', 5, '<b>Multímetro</b>: duas pontas em quaisquer pontos; mostra V, mA ou Ω.'),
           (100, 595, 'e', 6, '<b>Osciloscópio</b>: mostra a forma do sinal de um pino no tempo (PWM, eco).'),
           (520, 250, 'c', 7, '<b>Cena 3D</b>: arraste para girar, roda do mouse para aproximar. Etiquetas mostram ON/OFF de verdade.'),
           (700, 470, 'b', 8, '<b>Velocidade real</b>: 0,62× quer dizer que 1 s simulado leva 1,6 s. O tempo do código continua certo.'),
           (760, 130, 'e', 9, '<b>Avisos</b>: quando algo queimaria na placa real, aparece aqui com a correção em um clique.')]
    fora = ''.join(f'<div class="ajuda seta-{s}" style="left:{x}px;top:{y}px"><span class="num">{n}</span>{t}</div>' for x, y, s, n, t in bal)
    pagina('tela_12_ajuda.html', 'Modo instrução', 'tela_12_ajuda.html', lateral(ferr, 'Fios') + cena + direita, fora=fora)

# ======================================================================================
# 13 RELATÓRIO
def tela13():
    ev = [('14:02:05', 'Compilado robo_sonar.hex (SHA-256 3f9a…c21e)', 'ok'), ('14:02:09', 'Cópia do programa antigo lida da placa → backups', 'ok'), ('14:02:15', 'Gravado em COM3 e lido de volta: idêntico', 'ok'),
          ('14:03:00', 'Bateria de 8 testes iniciada (simulação e placa reiniciadas juntas)', 'ok'), ('14:04:12', 'T7 millis difere +0,035% → ajuste desta placa proposto', 'er'),
          ('14:05:30', 'Robô no mundo 3D: desviou da caixa em 3 de 3 voltas', 'ok'), ('14:06:02', 'Grafo: 2 lições novas, 1 reforçada (teto da simulação respeitado)', 'ok')]
    lin = ''.join(f'<tr><td class="mono">{a}</td><td>{b}</td><td><span class="tag {c}">{"ok" if c=="ok" else "difere"}</span></td></tr>' for a, b, c in ev)
    centro = f'''<div class="vidro painel" style="display:flex;flex-direction:column;gap:12px">
<div class="entre"><div><div style="font-size:22px;font-weight:700">Relatório · rodada 0147 · robo_sonar.ino</div><div class="peq sub">16/11/2026 · 14:02 → 14:06 · Uno R3 (série 75833…D1) · registro_0147.log</div></div>
<div class="linha"><span class="btn s" data-ico="salvar" data-t="15">Exportar (.md + .log)</span><a href="tela_02_circuito.html" class="btn" data-ico="play" data-t="15">Nova rodada</a></div></div>
<div class="grade4"><div class="caixa kpi"><b>7/8</b><span>testes iguais à placa</span></div><div class="caixa kpi"><b>0,62×</b><span>velocidade média da simulação</span></div><div class="caixa kpi"><b>3/3</b><span>voltas sem bater no 3D</span></div><div class="caixa kpi"><b>+2</b><span>lições no grafo</span></div></div>
<div class="caixa"><h4 data-ico="lista" data-t="14">Linha do tempo</h4><table>{lin}</table></div>
<div class="grade2"><div class="caixa"><h4 data-ico="chat" data-t="14">Serial da placa (trecho)</h4><div class="term" style="height:120px"><div>dist=63.2</div><div>dist=52.4</div><div class="w">dist=47.1  LED ON</div><div>dist=41.7</div><div class="h">… 2.880 linhas no arquivo (busca disponível)</div></div></div>
<div class="caixa"><h4 data-ico="grafico" data-t="14">Distância medida × tempo (sim. verde, placa âmbar)</h4>
<svg viewBox="0 0 400 120" width="100%" height="120"><polyline points="0,20 50,28 100,40 150,58 200,72 250,86 300,90 350,92 400,93" fill="none" stroke="#34d399" stroke-width="2.4"/><polyline points="0,22 50,29 100,43 150,57 200,74 250,85 300,91 350,94 400,92" fill="none" stroke="#fbbf24" stroke-width="2" stroke-dasharray="5 4"/><line x1="0" y1="62" x2="400" y2="62" stroke="#f87171" stroke-dasharray="3 3"/><text x="300" y="56" fill="#fca5a5" font-size="10">limite 50 cm</text></svg></div></div></div>'''
    direita = '''<div class="vidro painel" style="display:flex;flex-direction:column;gap:10px"><h3 data-ico="grafo" data-t="14">O que entrou no grafo</h3>
<div class="caixa"><div class="peq"><b>Nova</b> · s3d:uno_r3_relogio → <i>variavel_de</i> → millis_desvio (placa real)</div></div>
<div class="caixa"><div class="peq"><b>Nova</b> · eco &lt; 2 cm → <i>causa</i> → leitura 0 (simulação, peso 0,40, aguarda placa)</div></div>
<div class="caixa"><div class="peq"><b>Reforçada</b> · LED sem resistor → <i>causa</i> → queima (0,82)</div></div>
<h3 data-ico="nota" data-t="14" class="mt">Sua nota para esta rodada</h3><div class="linha"><span class="pill">ruim</span><span class="pill">ok</span><span class="pill" style="background:rgba(16,185,129,.25);border-color:#10b981">boa</span></div>
<div class="peq sub">Vira douglas_feedback no episódio da rodada (nota de 0 a 1).</div>
<h3 data-ico="relogio" data-t="14" class="mt">Outros relatórios</h3><table><tr><td>0146 · carrinho_desvia (3D)</td><td class="sub">ontem</td></tr><tr><td>0145 · corrida_perguntas (2 celulares)</td><td class="sub">13/11</td></tr><tr><td>0144 · pisca LED (Nano CH340)</td><td class="sub">13/11</td></tr></table>
<div class="grade2"><a href="tela_07_comparar.html" class="btn s" style="justify-content:center">Comparação</a><a href="tela_09_grafo.html" class="btn s" style="justify-content:center">Grafo</a></div></div>'''
    pagina('tela_13_relatorio.html', 'Relatório da rodada', 'tela_13_relatorio.html', centro + direita, 'c4')

for f in (tela01, tela02, tela03, tela04, tela05, tela06, tela07, tela08, tela09, tela10, tela11, tela12, tela13):
    f()
print('ok', sorted(os.listdir(SAIDA)))
