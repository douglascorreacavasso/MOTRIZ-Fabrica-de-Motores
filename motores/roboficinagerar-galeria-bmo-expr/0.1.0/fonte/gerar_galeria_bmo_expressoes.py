# -*- coding: utf-8 -*-
"""gerar_galeria_bmo_expressoes.py — GALERIA_BMO_EXPRESSOES.html: as 6 folhas de expressões do BMO que o doug mandou (06/12/2026) de um lado, as 49 caras do programa do outro;
estados/fantasias, tela e superfície, voz e fontes. Mesmo estilo e feedback padrão das outras galerias. Claude, 06/12/2026."""
import html
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, 'GALERIA_BMO_EXPRESSOES.html')
src = open(os.path.join(AQUI, 'gerar_galeria_3d.py'), encoding='utf-8').read()
CSS = re.search(r"css = '''(.*?)'''", src, re.S).group(1) + '''
table.t{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0}table.t th,table.t td{border:1px solid var(--bd);padding:5px 8px;text-align:left;vertical-align:top}table.t th{background:rgba(120,130,150,.15)}
.fotos.g img{height:170px;object-fit:contain;background:#12957f}.nota{background:rgba(80,160,120,.12);border:1px solid var(--bd);border-radius:10px;padding:8px 12px;margin:8px 0;font-size:14px}
.grande img{width:100%;border-radius:10px;border:1px solid var(--bd)}code{background:rgba(120,130,150,.18);padding:1px 5px;border-radius:5px}
'''
FOLHAS = [('bmo_expressoes/folha1_grade_18_caras.png', 'Folha 1: grade de caras da série (bravo com dentes, surpreso, nauseado, feliz…)'),
          ('bmo_expressoes/folha2_loading_sleepjam_back5_youlose.png', 'Folha 2: LOADING…, SLEEP JAM, BACK IN 5 MINUTES, D:, YOU LOSE'),
          ('bmo_expressoes/folha3_vidro_degrade_6_caras.png', 'Folha 3: tela de vidro com degradê (verde escuro em cima, ciano embaixo)'),
          ('bmo_expressoes/folha4_30_caras_estilo_plano.png', 'Folha 4: 30 caras (chorando, bravo, corações, estrelas, espiral, X_X, D:, :D…)'),
          ('bmo_expressoes/folha5_capinha_21_caras_traco_preto.png', 'Folha 5: 21 caras de traço preto (capinha)'),
          ('bmo_expressoes/folha6_which_BMO_fantasias_e_estados.png', 'Folha 6: "Which BMO are you?" (cowboy, Robin Hood, skate, abelha, chá, detetive, cone, desenhando)')]


def fotos(lista, classe='g'):
    return f'<div class="fotos {classe}">' + ''.join(f'<a href="{html.escape(f)}" class="foto" title="{html.escape(t)}"><img src="{html.escape(f)}" loading="lazy" alt="{html.escape(t)}"></a>' for f, t in lista) + '</div>'


MAPA = '''<table class="t"><tr><th>Expressão do programa</th><th>Cara da série</th><th>Expressão</th><th>Cara da série</th></tr>
<tr><td>neutro</td><td>olhos de ponto e boca em traço</td><td>chorando / chorando muito</td><td>olhos fechados e lágrimas verdes / rios</td></tr>
<tr><td>feliz / muito feliz</td><td>boca aberta verde com dentes e língua</td><td>apaixonado</td><td>olhos de coração vermelhos</td></tr>
<tr><td>rindo</td><td>olhos fechados e boca grande</td><td>estrelas / faíscas</td><td>olhos de estrela amarela / faísca</td></tr>
<tr><td>triste</td><td>boca em arco para baixo</td><td>tonto</td><td>olhos em espiral</td></tr>
<tr><td>bravo / furioso / bravo (X)</td><td>sobrancelhas, dentes cerrados, X nas sobrancelhas</td><td>baleado / xx</td><td>X_X</td></tr>
<tr><td>surpreso / confuso</td><td>boca em O / em cone</td><td>nojo / doente / enjoado</td><td>olho de lado e boca verde ondulada</td></tr>
<tr><td>medo / assustado</td><td>olhos brancos e gota de suor</td><td>sono / dormindo</td><td>olhos de traço / z z z</td></tr>
<tr><td>desconfiado / curioso</td><td>olho de lado e sobrancelha</td><td>entediado / sério / irritado / detetive</td><td>olhos de traço, sobrancelhas inclinadas</td></tr>
<tr><td>tímido / envergonhado</td><td>rubor verde ou rosa</td><td>brilhante / faminto</td><td>olhos grandes brilhantes com rubor</td></tr>
<tr><td>carregando</td><td>LOADING…</td><td>música</td><td>SLEEP JAM com notas</td></tr>
<tr><td>volto em 5 minutos</td><td>BACK IN 5 MINUTES</td><td>você perdeu</td><td>YOU LOSE (tela preta)</td></tr>
<tr><td>d_dois / dois_d / pixel</td><td>D: , :D , sorriso e sério de pixels</td><td>esforço</td><td>&gt; _ &lt;  com 3</td></tr>
<tr><td colspan="4"><b>Estados do agente</b> (ouvindo, pensando, falando, foto): continuam sendo os PNG do criador (Bren Poly, MIT), porque são as caras que o BMO dele usa em cada estado.</td></tr></table>'''

secoes = [
    f'''<section class="item" id="s_expr"><h2>01. Expressões: as folhas do doug × as caras do programa</h2>
<p class="obs">Antes eu tinha só 7 caras do agente do Bren Poly. Agora são 49 caras desenhadas como nas folhas que você mandou (clique para ampliar).</p>
<div class="par"><figure class="lado"><figcaption>FOLHAS QUE O DOUG MANDOU (referência)</figcaption>{fotos([(f, t) for f, t in FOLHAS])}</figure>
<figure class="lado grande"><figcaption>AS 49 CARAS DO PROGRAMA (todas as que o BMO pode fazer)</figcaption>{fotos([('bmo_expressoes/minhas_49_caras.png', 'as 49 caras do programa')], 'grande')}</figure></div>
<h3>Qual expressão do programa usa qual cara</h3>{MAPA}</section>''',
    '''<section class="item" id="s_estados"><h2>02. Estados emocionais, fantasias e poses (folha 6)</h2>
<p class="obs">A folha 6 mostra o BMO em situações: cowboy com chapéu e botas, arqueiro Robin Hood, andando de skate, com abelha na cabeça, servindo chá, de detetive, de cone laranja, desenhando.</p>
<div class="nota"><b>Feito:</b> as caras dessas cenas (bravo de cara fechada, piscadinha, sorriso, bochechas infladas, detetive de olhos de traço, fofo de olhos fechados). <b>Não feito ainda:</b> os acessórios e as poses em 3D (chapéus, arco, skate, abelha, xícara, capa, cone, lápis); os braços e pernas já têm juntas, falta modelar os objetos. Diga quais você quer primeiro.</div></section>''',
    f'''<section class="item" id="s_tela"><h2>03. Tela de vidro e superfície do corpo</h2>
<div class="par"><figure class="lado"><figcaption>O BMO DO PROGRAMA AGORA</figcaption>{fotos([('bmo_expressoes/bmo_programa_vidro.jpg', 'o BMO no programa com tela de vidro e tinta manchada')], 'grande')}</figure>
<figure class="lado"><ul>
<li><b>Tela:</b> as caras "de vidro" têm o degradê da folha 3 (verde mais escuro em cima, ciano claro embaixo, borda clara) e, por cima, uma lâmina de acrílico com reflexo diagonal suave. As caras planas (folhas 1, 2, 4 e 5) ficam em verde-claro liso.</li>
<li><b>Superfície do corpo:</b> a tinta "spackle" que o Bren Poly descreve no vídeo (a tinta fria deu textura de Super Nintendo): grãos finos de cor sobre o verde-água, sem brilho de plástico. A placa da frente mantém os planos duros e as arestas.</li>
<li><b>Ainda não feito:</b> relevo real dos grãos (precisa de mapa de relevo no modelo) e o cinza-azulado mais escuro do BMO da série (o corpo segue a cor da foto do projeto real).</li></ul></figure></div></section>''',
    '''<section class="item" id="s_voz"><h2>04. Voz</h2>
<table class="t"><tr><th>O que existe</th><th>Situação</th></tr>
<tr><td>Voz do programa</td><td>voz pt-BR do Windows com tom 1,85 e velocidade 1,08 (mais fina e animada que antes: 1,55) e bipes de emoção. Não é a voz do BMO.</td></tr>
<tr><td>Voz original da série (Niki Yang)</td><td><b>Não peguei.</b> São gravações com direitos autorais; não achei fonte aberta e não vou baixar clipes de sites sem o seu OK.</td></tr>
<tr><td>Voz aberta do projeto do Bren Poly</td><td>Existe: <code>bmo.onnx</code> (63,5 MB, Piper, ajustado com 500 frases sem clonar a atriz), em github.com/brenpoly/be-more-agent/releases (v1.0-voice). Está em inglês e roda no Piper, fora do navegador. Não está no programa porque a regra é "sem modelo baixado nos programas"; se você autorizar, eu ligo.</td></tr></table></section>''',
    '''<section class="item" id="s_fontes"><h2>05. Fontes desta pesquisa</h2>
<ul><li>As 6 folhas enviadas pelo doug (copiadas em MATERIAL_BASE\\bmo_brenpoly\\expressoes_doug).</li>
<li>Faces do agente do Bren Poly (MIT): github.com/brenpoly/be-more-agent, pasta faces/.</li>
<li>Adventure Time Wiki (Fandom): as folhas de modelo bloqueiam download automático (403); fica o link adventuretime.fandom.com/wiki/BMO.</li>
<li>Busca por texto na web: não achei outra fonte aberta com folhas de expressões do BMO; o Google Imagens que o doug usou não pode ser baixado em lote daqui. Se você mandar mais folhas, eu acrescento as caras que faltarem.</li></ul></section>''',
]
pagina = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ROBOFICINA — BMO: expressões, tela, superfície e voz</title><style>{CSS}</style></head><body>
<header><h1>ROBOFICINA — BMO: expressões, tela, superfície e voz</h1><p>Gerada em 06/12/2026, depois do seu feedback do arquivo 20. Marque cada bloco (✅ ❌ 🟡) e escreva o que ainda está errado: tudo é salvo sozinho.</p></header>
{''.join(secoes)}
<div id="luz"><img alt=""></div>
<script>document.querySelectorAll('.foto').forEach(a => a.addEventListener('click', ev => {{ ev.preventDefault(); const l = document.getElementById('luz'); l.firstChild.src = a.href; l.style.display = 'flex'; }})); document.getElementById('luz').onclick = () => {{ document.getElementById('luz').style.display = 'none'; }};</script></body></html>'''
open(SAIDA, 'w', encoding='utf-8').write(pagina)
print(SAIDA, round(len(pagina) / 1e3), 'KB')
