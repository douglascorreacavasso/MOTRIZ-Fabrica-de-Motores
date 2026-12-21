# Gera as telas V2 do CMP (programa 19). Claude 16/11/2026.
import os
DEST = r"E:\PROJETOS NERAEL\19 - CMP  - Conexao multi plataformas\TELAS_V2"

CORES = {"YT":"#dc2626","TT":"#0f766e","IG":"#c026d3","FB":"#2563eb","X":"#475569","TH":"#334155","BS":"#0284c7",
 "LI":"#0369a1","PI":"#be123c","KW":"#ea580c","ML":"#ca8a04","SH":"#ea580c","ET":"#c2410c","AZ":"#334155",
 "PR":"#f97316","TV":"#1d4ed8","MW":"#15803d","C3":"#7c3aed","MM":"#0891b2","SC":"#f97316","DI":"#16a34a",
 "PC":"#7c3aed","GM":"#b91c1c","OU":"#1e40af","WP":"#0e7490","BG":"#ea580c","MD":"#374151","TG":"#0284c7","FR":"#2563eb","YS":"#dc2626"}
NOMES = {"YT":"YouTube","YS":"YouTube Shorts","TT":"TikTok","IG":"Instagram","FB":"Facebook","X":"X","TH":"Threads","BS":"Bluesky",
 "LI":"LinkedIn","PI":"Pinterest","KW":"Kwai","ML":"Mercado Livre","SH":"Shopee","ET":"Etsy","AZ":"Amazon","PR":"Printables",
 "TV":"Thingiverse","MW":"MakerWorld","C3":"Cults3D","MM":"MyMiniFactory","SC":"SoundCloud","DI":"Distribuidora","PC":"Podcast (RSS)",
 "GM":"Gmail","OU":"Outlook","WP":"WordPress","BG":"Blogger","MD":"Medium","TG":"Telegram","FR":"Facebook Reels"}

def rd(ab, nome=None):
    return f'<span class="rd"><i style="background:{CORES.get(ab,"#334155")}">{ab}</i>{nome or NOMES.get(ab,ab)}</span>'

def chip(tipo, txt):
    return f'<span class="chip {tipo}">{txt}</span>'

ABAS = [("01","inicio","Início","tela"),("02","nova_publicacao","Publicar","mais"),("08","revisao","Revisão","olho"),
        ("09","disparo","Disparo","raio"),("10","agenda","Agenda","agenda"),("11","resultados","Resultados","grafico"),
        ("12","plataformas","Plataformas","globo")]
LAT = [("03","area_video","Vídeo","video"),("07","area_texto_email","Imagem e texto","imagem"),("04","area_3d","Modelo 3D","cubo"),
       ("05","area_audio","Áudio","musica"),("06","area_produto","Produto","carrinho"),("07","area_texto_email","E-mail e blog","chat")]

def arq(n, nome):
    return f"tela_{n}_{nome}.html"

def casca(n, nome, titulo, aba, lat, corpo, cols="78px 1fr 360px", status="", extra=""):
    fita = "".join(f'<a href="{arq(a,b)}" class="b{" on" if a==aba else ""}" data-ico="{i}">{t}</a>' for a,b,t,i in ABAS)
    lateral = '<div class="lat-tit">Áreas</div>' + "".join(
        f'<a href="{arq(a,b)}" class="ferr{" on" if (a,t)==lat else ""}" data-ico="{i}" data-t="20">{t}</a>' for a,b,t,i in LAT)
    lateral += '<div style="flex:1"></div><a href="tela_02_nova_publicacao.html" class="ferr" data-ico="mais" data-t="20">Nova</a>'
    st = status or ('<span><b>Modo ensaio</b> ligado: nada sai de verdade</span><span>Agenda no Executor sem Claude: 4 tarefas do CMP</span>'
                    '<span>Grafo cmp.gep.sqlite · 1.284 nós · 6.902 arestas</span><span>Regras das plataformas revisadas em 16/11/2026</span>'
                    '<span style="margin-left:auto">Processador · GPU opcional desligada</span>')
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>CMP · {titulo}</title>
<link rel="stylesheet" href="../../_MOLDURA_WINDOWS/moldura.css"><link rel="stylesheet" href="cmp.css"><script src="../../_MOLDURA_WINDOWS/icones.js"></script></head>
<body><div class="janela">
<div class="titulo"><span class="app" data-ico="compartilhar" data-t="12"></span>CMP · Conexão Multiplataformas — {titulo}<div class="ctrl"><span>—</span><span>☐</span><span>✕</span></div></div>
<div class="fita">{fita}<span class="sep"></span><a href="tela_13_configuracoes.html" class="ensaio">● Modo ensaio</a>
<a style="margin-left:auto" href="tela_13_configuracoes.html" class="b{" on" if aba=="13" else ""}" data-ico="engrenagem">Configurações</a><a href="tela_14_ajuda.html" class="b{" on" if aba=="14" else ""}" data-ico="livro">Ajuda</a></div>
<div class="corpo" style="grid-template-columns:{cols}"><div class="vidro barra-lateral">{lateral}</div>
{corpo}</div>
<div class="status">{st}</div></div>
{extra}<div class="selo">Tela proposta pelo Claude · 16/11/2026 · protótipo V2</div></body></html>'''

def salvar(n, nome, html):
    with open(os.path.join(DEST, arq(n, nome)), "w", encoding="utf-8") as f:
        f.write(html)

# ---------------- TELA 01 INÍCIO ----------------
t01 = f'''<div class="vidro painel col" style="gap:12px">
<div class="linha"><div><div style="font-size:21px;font-weight:700">Bom dia, doug</div><div class="sub peq">Segunda, 16/11/2026 · 08:42 · 3 campanhas ativas · nada sai sem a sua aprovação</div></div>
<div style="margin-left:auto" class="linha"><a class="btn" href="tela_02_nova_publicacao.html" data-ico="mais">Nova publicação</a><a class="btn s" href="tela_08_revisao.html" data-ico="olho">Abrir revisão</a></div></div>
<div class="g4">
<a class="card" href="tela_09_disparo.html"><div class="kpi">7<small>envios na fila hoje, em 5 redes</small></div></a>
<a class="card" href="tela_08_revisao.html"><div class="kpi av-t">2<small>esperando a sua aprovação</small></div></a>
<a class="card" href="tela_09_disparo.html"><div class="kpi az-t">1<small>incerto: Instagram 09:14, conferindo na conta</small></div></a>
<a class="card" href="tela_12_plataformas.html"><div class="kpi no-t">1<small>conexão vence em 6 dias (LinkedIn)</small></div></a></div>
<h3 data-ico="lista" data-t="14">Campanhas</h3>
<table><tr><th>Campanha</th><th>Tipos de arquivo</th><th>Destinos</th><th>Estado por rede</th><th>Próximo passo</th></tr>
<tr><td><b>Suporte Dobrável Atlas v2</b><div class="mini sub">vídeo 1:42 + modelo 3D + anúncio</div></td><td>{chip("az","Vídeo")} {chip("az","3D")} {chip("az","Produto")}</td><td>12</td>
<td>{chip("ok","6 confirmadas")} {chip("av","4 agendadas")} {chip("no","2 não postam")}</td><td><a class="btn p s" href="tela_04_area_3d.html">Printables pela tela</a></td></tr>
<tr><td><b>Bastidores da oficina #12</b><div class="mini sub">episódio de 18 min + vinheta</div></td><td>{chip("az","Áudio")}</td><td>4</td>
<td>{chip("ok","SoundCloud")} {chip("av","pacote da distribuidora pronto")}</td><td><a class="btn p s" href="tela_05_area_audio.html">Conferir pacote</a></td></tr>
<tr><td><b>Black Friday PETG</b><div class="mini sub">vale até 29/11 23:59</div></td><td>{chip("az","Imagem")} {chip("az","E-mail")}</td><td>6</td>
<td>{chip("av","2 para aprovar")} {chip("ok","4 agendadas")}</td><td><a class="btn p s" href="tela_08_revisao.html">Aprovar e-mail</a></td></tr>
<tr><td><b>Timelapse da Ender 3</b><div class="mini sub">pessoal · conta pessoal</div></td><td>{chip("az","Vídeo")}</td><td>3</td>
<td>{chip("ok","3 confirmadas")}</td><td><a class="btn p s" href="tela_11_resultados.html">Ver resultado D+7</a></td></tr></table>
<div class="g2">
<a class="aviso" href="tela_10_agenda.html"><b>Ao ligar o PC hoje:</b> 2 posts atrasados esperam decisão. "Bom dia de domingo" venceu; "Teaser do Atlas" ainda vale. Nada foi solto sozinho.</a>
<a class="aviso az" href="tela_11_resultados.html"><b>Aprendizado da semana:</b> "gancho em pergunta" segue em teste (7 contra 7 posts, +9% com margem de ±15%). Ainda não virou padrão.</a></div>
</div>
<div class="vidro painel col">
<h3 data-ico="escudo" data-t="14">Saúde das conexões</h3>
<div class="col" style="gap:7px">
<div class="linha">{rd("YT")}<span style="margin-left:auto">{chip("av","API · conferir visibilidade")}</span></div>
<div class="mini sub" style="margin-top:-5px">Projeto da API não auditado: o 1º envio de ensaio diz se sai público.</div>
<div class="linha">{rd("TT")}<span style="margin-left:auto">{chip("av","API não auditada")}</span></div>
<div class="mini sub" style="margin-top:-5px">Vai como rascunho na caixa do app; você publica no celular.</div>
<div class="linha">{rd("IG")}<span style="margin-left:auto">{chip("ok","criador · 3/100 em 24 h")}</span></div>
<div class="linha">{rd("FB","Facebook Página")}<span style="margin-left:auto">{chip("ok","API ok")}</span></div>
<div class="linha">{rd("LI")}<span style="margin-left:auto">{chip("no","token vence em 6 dias")}</span></div>
<div class="linha">{rd("PR")}<span style="margin-left:auto">{chip("av","sem API · pela tela")}</span></div>
<div class="linha">{rd("ML")}<span style="margin-left:auto">{chip("ok","API ok")}</span></div>
<div class="linha">{rd("SH")}<span style="margin-left:auto">{chip("ok","API ok")}</span></div>
<div class="linha">{rd("GM")}<span style="margin-left:auto">{chip("ok","cofre do Windows")}</span></div>
<div class="linha">{rd("KW")}<span style="margin-left:auto">{chip("no","não posta: sem API")}</span></div></div>
<a class="btn s" href="tela_12_plataformas.html" data-ico="globo" style="margin-top:4px">Abrir Plataformas (45 no catálogo)</a>
<h3 data-ico="relogio" data-t="14" style="margin-top:6px">Próximos envios</h3>
<table><tr><td>10:30</td><td>{rd("IG","Reels")}</td><td>Atlas v2</td></tr><tr><td>12:00</td><td>{rd("TH")}</td><td>Atlas v2</td></tr><tr><td>19:15</td><td>{rd("YS")}</td><td>Atlas v2</td></tr></table>
<a class="btn s" href="tela_10_agenda.html" data-ico="agenda">Abrir agenda</a></div>'''
salvar("01","inicio",casca("01","inicio","Início","01",None,t01))

# ---------------- TELA 02 NOVA PUBLICAÇÃO ----------------
linhas02 = [("YS","ok","aceita","vertical 9:16 de 1:42 cabe em Shorts (até 3 min)"),
 ("YT","av","aceita com ajuste","gerar versão 16:9 com fundo desfocado (botão na área de vídeo)"),
 ("TT","av","vai como rascunho","API não auditada: o vídeo vai para a caixa do app e você publica no celular"),
 ("IG","ok","aceita","Reels; capa tirada do quadro 00:12"),
 ("FR","ok","aceita","Reels da página"),
 ("PI","av","visível só para você","acesso Trial da API: o pin fica privado até a aprovação Standard"),
 ("X","av","aceita, com custo","API paga por uso: cerca de US$ 0,015 o post; com link, cerca de US$ 0,20"),
 ("KW","no","não vai postar","sem API de publicação: o CMP deixa o pacote pronto para o celular"),
 ("TV","ok","aceita","modelo 3D pela API oficial (criar, enviar arquivos, publicar)"),
 ("PR","av","pela tela","sem API pública: o OTA preenche e você confirma, ou pacote manual"),
 ("ML","ok","aceita","anúncio; falta 1 atributo obrigatório da categoria"),
 ("SH","ok","aceita","anúncio; peso e logística vindos do VA")]
tb02 = "".join(f'<tr><td>{rd(a)}</td><td>{chip(t,s)}</td><td class="peq">{o}</td></tr>' for a,t,s,o in linhas02)
t02 = f'''<div class="vidro painel col" style="gap:10px">
<h3 data-ico="pasta" data-t="14">1 · O que você vai publicar</h3>
<div class="drop"><div class="linha" style="gap:14px">
<div class="prev" style="width:74px;height:120px;display:grid;place-items:center;background:linear-gradient(160deg,#0e7490,#111827)" data-ico="play" data-t="26"></div>
<div class="col" style="gap:4px;flex:1"><b>Pasta da campanha: Atlas_v2\\</b>
<div class="peq">🎬 atlas_v2_final.mp4 · 1080×1920 · 1:42 · H.264 · 186 MB · áudio trilha_propria_v3.wav</div>
<div class="peq">🧊 atlas_v2.3mf · 4,2 MB · 3 placas &nbsp; · &nbsp; atlas_v2_corpo.stl · atlas_v2_dobradica.stl</div>
<div class="peq">🖼 6 fotos reais da impressão (JPG) &nbsp; · &nbsp; 📦 ficha do produto vinda do VA (20)</div>
<div class="linha" style="margin-top:4px">{chip("az","Vídeo")} {chip("az","Modelo 3D")} {chip("az","Imagem")} {chip("az","Produto")}<span class="mini sub">tipos detectados pelo conteúdo, não pela extensão</span></div></div></div></div>
<div class="linha"><span class="peq sub">Objetivo:</span><span class="seg"><span class="on">Comercial</span><span>Pessoal</span><span>Portfólio</span><span>Comunidade</span></span>
<span class="peq sub" style="margin-left:14px">Campanha:</span><span class="inp" style="width:260px">Suporte Dobrável Atlas v2</span></div>
<h3 data-ico="regra" data-t="14">2 · Conferência imediata: onde vai e onde não vai</h3>
<table><tr><th>Destino</th><th>Resultado</th><th>O que fazer</th></tr>{tb02}</table>
<div class="linha"><a class="btn" href="tela_03_area_video.html" data-ico="video">Configurar vídeo</a><a class="btn s" href="tela_04_area_3d.html" data-ico="cubo">Configurar 3D</a>
<a class="btn s" href="tela_06_area_produto.html" data-ico="carrinho">Configurar produto</a><a class="btn s" href="tela_07_area_texto_email.html" data-ico="imagem">Texto e imagem</a></div></div>
<div class="vidro painel col" style="gap:9px">
<h3 data-ico="lista" data-t="14">O que falta preencher</h3>
<div class="inp falta">✗ Título do YouTube<span class="cont">obrigatório</span></div>
<div class="inp falta">✗ Mercado Livre: "Tipo de montagem"<span class="cont">atributo obrigatório</span></div>
<div class="inp">✓ Licença do áudio: trilha própria<span class="cont">vale para todas</span></div>
<div class="inp">✓ Link: oficina3d.doug.com.br/atlas<span class="cont">domínio conferido</span></div>
<div class="inp">✓ Fotos reais da impressão: 6<span class="cont">MakerWorld exige</span></div>
<h3 data-ico="mascara" data-t="14" style="margin-top:4px">Privacidade do arquivo</h3>
<div class="aviso ok">Removidos do vídeo e das fotos: localização GPS, modelo do celular e data de gravação.</div>
<div class="aviso">Confirme: aparece rosto de outra pessoa, placa de carro ou tela com dado de cliente? <b>[Não aparece]</b> <b>[Aparece: marcar trecho]</b></div>
<h3 data-ico="mao" data-t="14" style="margin-top:4px">Contas de destino</h3>
<div class="card linha"><span class="rd"><i style="background:#0e7490;width:30px;height:30px;border-radius:50%">O3</i></span><div><b>@oficina3d.doug</b><div class="mini sub">conta comercial · bate com o objetivo</div></div>{chip("ok","certo")}</div>
<div class="card linha" style="opacity:.6"><span class="rd"><i style="background:#64748b;width:30px;height:30px;border-radius:50%">DG</i></span><div><b>doug (pessoal)</b><div class="mini sub">desmarcada: objetivo comercial</div></div></div>
<a class="btn des" href="tela_08_revisao.html" data-ico="olho">Ir para a revisão (falta 2 campos)</a></div>'''
salvar("02","nova_publicacao",casca("02","nova_publicacao","Nova publicação","02",None,t02,cols="78px 1fr 400px"))

# ---------------- TELA 03 ÁREA DE VÍDEO ----------------
t03 = f'''<div class="vidro painel col" style="gap:10px">
<h3 data-ico="video" data-t="14">Área de vídeo · campos mínimos que servem para todas as redes de vídeo</h3>
<div class="g3">
<div class="campo">Título base<div class="inp">Suporte de celular que dobra no bolso<span class="cont">38</span></div></div>
<div class="campo">Idioma do vídeo e da legenda<div class="inp">Português (Brasil)</div></div>
<div class="campo">Capa (quadro ou imagem)<div class="inp">quadro 00:12 · 1080×1920</div></div>
<div class="campo" style="grid-column:span 2">Descrição base<div class="inp" style="min-height:52px;align-items:flex-start">Imprimi em PETG, sem suporte, em 3 h 12 min. Dobra em 3 posições e cabe no bolso. Arquivo grátis no Thingiverse e pronto na loja.</div></div>
<div class="campo">Legenda (sem modelo de IA)<div class="inp">atlas_v2.srt · digitada · 14 falas</div></div>
<div class="campo">Hashtags base<div class="inp">#impressao3d #petg #suportecelular<span class="cont">sem acento ✓</span></div></div>
<div class="campo">Licença do áudio<div class="inp">trilha própria · uso comercial ✓</div></div>
<div class="campo">Feito com IA?<div class="inp">Não (rótulo de IA desligado)</div></div>
<div class="campo">Conteúdo de marca / patrocinado<div class="inp">Sim, produto próprio (marca própria)</div></div>
<div class="campo">Público infantil<div class="inp">Não é feito para crianças</div></div>
<div class="campo">Texto alternativo da capa<div class="inp">Mão dobrando um suporte cinza de celular</div></div></div>
<h3 data-ico="camada" data-t="14">Versões por rede · fila de conversão (uma por vez, prioridade baixa)</h3>
<table><tr><th>Versão</th><th>Formato</th><th>Duração</th><th>Peso</th><th>Volume</th><th>Vai para</th><th>Estado</th></tr>
<tr><td><b>V1 vertical</b></td><td>9:16 · 1080×1920 · H.264</td><td>1:42</td><td>186 MB</td><td>igualado</td><td>{rd("YS","Shorts")} {rd("IG","Reels")} {rd("TT")} {rd("FR","Reels FB")}</td><td>{chip("ok","original serve")}</td></tr>
<tr><td><b>V2 horizontal</b></td><td>16:9 · 1920×1080 · fundo desfocado</td><td>1:42</td><td>≈210 MB</td><td>igualado</td><td>{rd("YT")} {rd("LI")} {rd("X")}</td><td>{chip("az","na fila · 2º")}</td></tr>
<tr><td><b>V3 curta</b></td><td>2:3 · 1000×1500</td><td>0:30 (corte 00:05–00:35)</td><td>≈40 MB</td><td>igualado</td><td>{rd("PI")} {rd("BS")} {rd("TH")}</td><td>{chip("az","na fila · 3º")}</td></tr></table>
<div class="aviso az">Cada versão é feita na hora de agendar, conferida contra a tabela de regras e apagada depois que a rede confirmar o post. Duas redes que aceitam o mesmo formato usam o mesmo arquivo. Corte por regra fixa: centro do quadro ou o ponto que você marcar.</div>
<div class="linha"><a class="btn s" href="tela_02_nova_publicacao.html">← Voltar</a><span class="btn s" data-ico="play">Gerar versões agora</span><a class="btn" style="margin-left:auto" href="tela_08_revisao.html" data-ico="olho">Ir para a revisão em grade</a></div></div>
<div class="vidro painel col" style="gap:8px">
<div class="linha" style="gap:4px;flex-wrap:wrap"><span class="seg"><span class="on">YouTube</span><span>TikTok</span><span>Instagram</span><span>Facebook</span><span>Pinterest</span></span></div>
<h3 data-ico="video" data-t="14">Detalhes do YouTube</h3>
<div class="campo">Título (até 100 caracteres)<div class="inp falta">Suporte de celular impresso em 3D que dobra no bolso<span class="cont">52/100 · falta confirmar</span></div></div>
<div class="campo">Descrição (até 5.000)<div class="inp">base + capítulos + link da loja<span class="cont">412/5000</span></div></div>
<div class="campo">Capítulos<div class="inp mini">00:00 Abertura · 00:18 Impressão · 01:05 Dobrando · 01:30 Onde baixar</div></div>
<div class="g2"><div class="campo">Categoria<div class="inp">Ciência e tecnologia</div></div><div class="campo">Visibilidade<div class="inp">Público, às 19:15</div></div></div>
<div class="g2"><div class="campo">Playlist<div class="inp">Impressão 3D – projetos</div></div><div class="campo">Licença<div class="inp">Padrão do YouTube</div></div></div>
<div class="campo">Tags (até 500 caracteres no total)<div class="inp">impressão 3d, petg, suporte celular<span class="cont">36/500</span></div></div>
<div class="campo">Miniatura (1280×720, até 2 MB, canal verificado)<div class="inp">miniatura_atlas.jpg · 1280×720 · 310 KB ✓</div></div>
<div class="campo">Shorts<div class="inp">V1 vertical vai como Shorts; V2 horizontal como vídeo longo</div></div>
<div class="aviso">Projeto da API do Google ainda não auditado: há relatos de envio travado como privado. O primeiro envio é de ensaio e o CMP confere a visibilidade real antes de marcar "postado".</div>
<div class="mini sub">Os limites acima vêm da tabela de regras (revisada em 16/11/2026). Mudou na rede, muda na tabela, não no código.</div></div>'''
salvar("03","area_video",casca("03","area_video","Área de vídeo","02",("03","Vídeo"),t03,cols="78px 1fr 410px"))

# ---------------- TELA 04 ÁREA 3D ----------------
t04 = f'''<div class="vidro painel col" style="gap:10px">
<h3 data-ico="cubo" data-t="14">Área de modelo 3D · campos mínimos para todos os sites de impressão</h3>
<div class="g3">
<div class="campo">Nome do modelo<div class="inp">Suporte Dobrável Atlas v2<span class="cont">24</span></div></div>
<div class="campo">Categoria comum<div class="inp">Casa › Celular e tablet</div></div>
<div class="campo">Licença<div class="inp">CC BY-NC 4.0 (uso não comercial)</div></div>
<div class="campo" style="grid-column:span 2">Resumo e instruções<div class="inp" style="min-height:46px;align-items:flex-start">Imprime sem suporte. A dobradiça sai encaixada (print-in-place). Folga de 0,3 mm; se travar, gire com força uma vez.</div></div>
<div class="campo">Remix de (atribuição)<div class="inp">original, sem remix</div></div>
<div class="campo">Material e bico<div class="inp">PETG · bico 0,4 mm</div></div>
<div class="campo">Camada · preenchimento<div class="inp">0,2 mm · 20% giroide</div></div>
<div class="campo">Tempo · peso<div class="inp">3 h 12 min · 48 g</div></div>
<div class="campo">Tags<div class="inp">celular, dobravel, print-in-place</div></div>
<div class="campo">Preço<div class="inp">grátis (Cults3D: R$ 12 versão com 3 tamanhos)</div></div>
<div class="campo">Fotos<div class="inp">capa render + 6 fotos reais ✓</div></div></div>
<h3 data-ico="globo" data-t="14">Como cada site recebe</h3>
<table><tr><th>Site</th><th>Caminho</th><th>O que o site exige a mais</th><th>Estado</th></tr>
<tr><td>{rd("TV")}</td><td>API oficial (OAuth): criar a coisa, enviar arquivos, publicar</td><td>categoria própria, licença da lista dele</td><td>{chip("ok","pronto")}</td></tr>
<tr><td>{rd("MW")}</td><td>sem API pública: importa o modelo do Thingiverse ou Printables vinculados, como rascunho</td><td>perfil de impressão com foto real; 3MF do Bambu Studio para o perfil</td><td>{chip("av","importar e revisar")}</td></tr>
<tr><td>{rd("PR")}</td><td>sem API pública: o OTA preenche o formulário na tela e para antes de publicar</td><td>parâmetros de impressão, categoria, tags, licença</td><td>{chip("av","precisa de você")}</td></tr>
<tr><td>{rd("C3")}</td><td>API GraphQL para dados; envio de arquivo não confirmado</td><td>preço, licença, fotos</td><td>{chip("av","pacote manual")}</td></tr>
<tr><td>{rd("MM")}</td><td>a conferir na próxima revisão da tabela</td><td>—</td><td>{chip("no","sem dado verificado")}</td></tr></table>
<div class="aviso az"><b>Rota sugerida:</b> publicar primeiro no Thingiverse pela API; o MakerWorld importa de lá como rascunho; você só revisa o perfil de impressão. Printables fica pela tela, com você presente.</div>
<div class="linha"><a class="btn s" href="tela_02_nova_publicacao.html">← Voltar</a><a class="btn" style="margin-left:auto" href="tela_08_revisao.html" data-ico="olho">Ir para a revisão em grade</a></div></div>
<div class="vidro painel col" style="gap:9px">
<h3 data-ico="olho" data-t="14">Pré-visualização</h3>
<div class="prev" style="height:200px;display:grid;place-items:center;background:radial-gradient(circle at 50% 40%,#164e63,#020617)">
<svg width="230" height="170" viewBox="0 0 230 170" fill="none" stroke="#67e8f9" stroke-width="1.4"><path d="M40 140 L190 140 L210 120 L60 120 Z"/><path d="M60 120 L110 30 L130 30 L80 120"/><path d="M110 30 L130 30 L150 12 L130 12 Z" opacity=".6"/><path d="M80 120 L130 30" opacity=".4"/><circle cx="96" cy="92" r="6"/><path d="M40 140 L40 146 L190 146 L190 140" opacity=".6"/><path d="M190 146 L210 126 L210 120" opacity=".6"/></svg></div>
<div class="g2"><span class="seg"><span class="on">Corpo</span><span>Dobradiça</span></span><span class="mini sub">3 placas · 2 arquivos STL</span></div>
<h3 data-ico="raiox" data-t="14">Conferência do arquivo</h3>
<div class="inp">✓ Malha fechada nos 2 arquivos</div><div class="inp">✓ 0 faces invertidas · escala em mm</div><div class="inp">✓ 4,2 MB (abaixo de todos os limites)</div>
<div class="inp falta">✗ Printables: falta a foto "impresso por mim" marcada como capa</div>
<h3 data-ico="chip" data-t="14">Pedidos a outros programas</h3>
<div class="aviso az">Render de vitrine: pedido ao S3D (21). Fotos reais continuam obrigatórias e vêm da sua pasta.</div>
<div class="mini sub">Grafo: cmp:site:printables ↔ cmp:campo:foto_real (peso 0,9: falha 2 vezes sem ela).</div></div>'''
salvar("04","area_3d",casca("04","area_3d","Área de modelo 3D","02",("04","Modelo 3D"),t04,cols="78px 1fr 390px"))

# ---------------- TELA 05 ÁREA DE ÁUDIO ----------------
onda = "".join(f'<rect x="{i*5}" y="{50-h}" width="3" height="{2*h}" rx="1.5" fill="{"#f59e0b" if 42<=i<=60 else "#67e8f9"}" opacity=".85"/>' for i,h in enumerate([6,9,14,20,11,25,30,18,22,35,28,40,33,21,15,27,38,44,36,30,25,19,28,34,41,45,39,33,26,20,15,22,29,36,42,38,31,24,17,26,33,40,46,44,41,37,33,40,45,47,43,38,32,40,44,39,34,28,22,30,36,31,24,18,13,20,26,22,16,10,7,5]))
t05 = f'''<div class="vidro painel col" style="gap:10px">
<h3 data-ico="musica" data-t="14">Área de áudio · campos mínimos para todas as plataformas de áudio</h3>
<div class="g3">
<div class="campo">Título<div class="inp">Bastidores da oficina #12 – a dobradiça que não trava</div></div>
<div class="campo">Autor / artista<div class="inp">Oficina 3D do doug</div></div>
<div class="campo">Tipo<div class="seg"><span class="on">Episódio de podcast</span><span>Música</span><span>Trecho</span></div></div>
<div class="campo">Arquivo mestre<div class="inp">bastidores_12.wav · 44,1 kHz · 16 bits · 18:04</div></div>
<div class="campo">Capa<div class="inp">capa_bastidores.jpg · 3000×3000 ✓</div></div>
<div class="campo">Gênero · idioma<div class="inp">Tecnologia · Português</div></div>
<div class="campo" style="grid-column:span 2">Descrição / notas do episódio<div class="inp" style="min-height:46px;align-items:flex-start">Como cheguei na folga de 0,3 mm, os 4 testes que falharam e por que o PETG venceu o PLA neste caso.</div></div>
<div class="campo">Conteúdo explícito<div class="inp">Não</div></div>
<div class="campo">Direitos do áudio<div class="inp">voz própria + vinheta própria ✓</div></div>
<div class="campo">Códigos<div class="inp">ISRC/UPC: gerados pela distribuidora</div></div>
<div class="campo">Data de lançamento<div class="inp">sexta, 20/11 às 07:00</div></div></div>
<h3 data-ico="globo" data-t="14">Destinos de áudio</h3>
<table><tr><th>Destino</th><th>Caminho</th><th>Exige</th><th>Estado</th></tr>
<tr><td>{rd("SC")}</td><td>API oficial de envio</td><td>até 4 GB por arquivo; o áudio não pode ser trocado depois de enviado</td><td>{chip("ok","pronto")}</td></tr>
<tr><td>{rd("DI","Spotify · Deezer · Apple (música)")}</td><td>sem API de envio do Spotify: só por distribuidora</td><td>WAV, capa quadrada, compositores, data</td><td>{chip("av","pacote pronto · você envia")}</td></tr>
<tr><td>{rd("PC")}</td><td>feed RSS do podcast (Spotify, Apple e outros leem o feed)</td><td>MP3, capa, descrição, episódio numerado</td><td>{chip("ok","episódio no feed")}</td></tr>
<tr><td>{rd("YT","YouTube (áudio com capa)")}</td><td>vira vídeo de capa estática pela área de vídeo</td><td>regras de vídeo</td><td>{chip("az","gerar versão")}</td></tr>
<tr><td>{rd("IG","Trecho 30 s · Reels/TikTok")}</td><td>corte 00:42–01:12 com legenda digitada</td><td>licença do áudio em cada rede</td><td>{chip("ok","licença própria")}</td></tr></table>
<div class="linha"><a class="btn s" href="tela_01_inicio.html">← Início</a><a class="btn" style="margin-left:auto" href="tela_08_revisao.html" data-ico="olho">Ir para a revisão em grade</a></div></div>
<div class="vidro painel col" style="gap:9px">
<h3 data-ico="onda" data-t="14">Onda e trecho</h3>
<div class="prev" style="padding:8px"><svg width="350" height="100" viewBox="0 0 360 100">{onda}</svg></div>
<div class="mini sub">Âmbar = trecho para as redes (00:42–01:12). Marcado por você; sem corte automático por modelo.</div>
<h3 data-ico="regua" data-t="14">Volume</h3>
<div class="inp">Volume igualado ao alvo de cada destino (tabela)<span class="cont">pico −1 dB ✓</span></div>
<div class="barra"><b style="width:72%"></b></div>
<h3 data-ico="escudo" data-t="14">Licença do áudio</h3>
<div class="aviso ok">Vinheta própria, registrada no CMP em 03/11. Vale para todas as redes e para uso comercial.</div>
<div class="aviso no">Se fosse música da biblioteca do TikTok ou do Instagram: bloqueado nas outras redes e no uso comercial. O CMP mostra isso antes de agendar.</div>
<h3 data-ico="pasta" data-t="14">Pacote da distribuidora</h3>
<div class="log">Bastidores_12\\distribuidora\\<br>  bastidores_12.wav<br>  capa_3000.jpg<br>  ficha.txt (título, autor, gênero, data)</div></div>'''
salvar("05","area_audio",casca("05","area_audio","Área de áudio","02",("05","Áudio"),t05,cols="78px 1fr 390px"))

# ---------------- TELA 06 ÁREA DE PRODUTO ----------------
t06 = f'''<div class="vidro painel col" style="gap:10px">
<h3 data-ico="carrinho" data-t="14">Área de produto · campos mínimos para todos os marketplaces</h3>
<div class="aviso az">Preço, estoque e cadastro pertencem ao VA (20). O CMP lê a ficha, confere o que cada loja exige e publica. Não existe um segundo cadastro.</div>
<div class="g3">
<div class="campo">Título do anúncio<div class="inp">Suporte Celular Dobrável Atlas PETG Mesa e Bolso<span class="cont">47</span></div></div>
<div class="campo">Preço · estoque (do VA)<div class="inp">R$ 39,90 · 24 unidades</div></div>
<div class="campo">Condição<div class="inp">Novo</div></div>
<div class="campo">Marca · modelo<div class="inp">Oficina 3D · Atlas v2</div></div>
<div class="campo">Material · cor<div class="inp">PETG · grafite</div></div>
<div class="campo">Código (GTIN/EAN)<div class="inp">produto sem código (marca própria)</div></div>
<div class="campo">Peso e caixa<div class="inp">80 g · 12×8×3 cm</div></div>
<div class="campo">Fotos<div class="inp">7 · capa fundo branco 1200×1200 ✓</div></div>
<div class="campo">Garantia<div class="inp">90 dias contra defeito</div></div>
<div class="campo" style="grid-column:span 3">Descrição<div class="inp" style="min-height:44px;align-items:flex-start">Dobra em 3 ângulos, cabe no bolso, aguenta celular até 7". Impresso em PETG, que resiste ao calor do carro melhor que PLA.</div></div></div>
<h3 data-ico="globo" data-t="14">Cada loja</h3>
<table><tr><th>Loja</th><th>Caminho</th><th>O que ela exige</th><th>Estado</th></tr>
<tr><td>{rd("ML")}</td><td>API oficial (itens)</td><td>categoria folha, atributos obrigatórios da categoria, tipo de anúncio; foto obrigatória no Clássico/Silver desde 20/01/2026</td><td>{chip("no","falta 1 atributo")}</td></tr>
<tr><td>{rd("SH")}</td><td>Open Platform (add_item)</td><td>categoria, nome, descrição, preço, peso, imagem e logística</td><td>{chip("ok","pronto")}</td></tr>
<tr><td>{rd("ET")}</td><td>API oficial (conhecimento anterior, conferir)</td><td>rascunho, depois ativar; regras de "feito por você"</td><td>{chip("av","conferir regra")}</td></tr>
<tr><td>{rd("AZ","Amazon")}</td><td>SP-API, conta profissional (conferir)</td><td>código ou isenção de marca</td><td>{chip("no","sem conta")}</td></tr>
<tr><td>{rd("WP","Loja própria")}</td><td>API da loja</td><td>a mesma ficha</td><td>{chip("ok","pronto")}</td></tr></table>
<div class="linha"><a class="btn s" href="tela_02_nova_publicacao.html">← Voltar</a><span class="btn s" data-ico="compartilhar">Puxar ficha do VA de novo</span><a class="btn" style="margin-left:auto" href="tela_08_revisao.html" data-ico="olho">Ir para a revisão em grade</a></div></div>
<div class="vidro painel col" style="gap:9px">
<h3 data-ico="lista" data-t="14">Atributos da categoria no Mercado Livre</h3>
<div class="mini sub">Categoria: Acessórios para celular › Suportes (folha, aceita anúncio)</div>
<div class="inp">✓ Marca: Oficina 3D</div><div class="inp">✓ Modelo: Atlas v2</div><div class="inp">✓ Material: PETG</div><div class="inp">✓ Cor: grafite</div>
<div class="inp falta">✗ Tipo de montagem<span class="cont">obrigatório · escolha: mesa</span></div>
<h3 data-ico="olho" data-t="14">Como o anúncio vai aparecer</h3>
<div class="prev" style="background:#f8fafc;color:#0f172a;padding:10px"><div style="display:flex;gap:10px"><div style="width:84px;height:84px;border-radius:8px;background:linear-gradient(135deg,#cbd5e1,#64748b)"></div>
<div><div style="font-size:12.5px">Suporte Celular Dobrável Atlas PETG Mesa e Bolso</div><div style="font-size:20px;font-weight:600;margin-top:4px">R$ 39,90</div><div style="font-size:11px;color:#15803d">Frete conforme a loja</div></div></div></div>
<div class="aviso">O link do anúncio entra nos posts de vídeo depois que a loja confirmar o anúncio no ar.</div></div>'''
salvar("06","area_produto",casca("06","area_produto","Área de produto","02",("06","Produto"),t06,cols="78px 1fr 380px"))

# ---------------- TELA 07 TEXTO, IMAGEM, ARTIGO E E-MAIL ----------------
t07 = f'''<div class="vidro painel col" style="gap:9px">
<h3 data-ico="imagem" data-t="14">Imagem e texto · redes sociais e trabalho</h3>
<div class="campo">Texto montado (modelo de frase "pergunta + o que é + benefício + chamada")<div class="inp" style="min-height:60px;align-items:flex-start">Seu celular cai do suporte no carro? Fiz o Atlas v2: dobra em 3 ângulos e cabe no bolso. Impresso em PETG, aguenta o calor. Link na bio 👇</div></div>
<table><tr><th>Rede</th><th>Como a rede conta</th><th>Contagem</th><th>Hashtags</th><th>Estado</th></tr>
<tr><td>{rd("IG")}</td><td>até 2.200 caracteres</td><td>164</td><td>3 de até 5 (regra de 12/2025)</td><td>{chip("ok","cabe")}</td></tr>
<tr><td>{rd("X")}</td><td>280; emoji conta 2</td><td>167</td><td>2</td><td>{chip("ok","cabe")}</td></tr>
<tr><td>{rd("TH")}</td><td>500; emoji conta pelos bytes</td><td>168</td><td>1 tag</td><td>{chip("ok","cabe")}</td></tr>
<tr><td>{rd("BS")}</td><td>300</td><td>164</td><td>2</td><td>{chip("ok","cabe")}</td></tr>
<tr><td>{rd("LI")}</td><td>texto longo; sem emoji (sua regra)</td><td>412</td><td>3</td><td>{chip("av","versão própria")}</td></tr></table>
<div class="aviso">#promoção vira "#promo" em algumas redes. Vai sair como <b>#promocao</b>. Confirme.</div>
<div class="card"><h4 data-ico="semente" data-t="14">Hashtags sugeridas (energia cai com o tempo)</h4>
<div class="linha" style="flex-wrap:wrap;gap:6px">{chip("ok","#impressao3d 0,82")} {chip("ok","#petg 0,64")} {chip("az","#suportecelular 0,51")} {chip("av","#maker 0,22 · fraca há 40 dias")} {chip("no","#blackfriday2025 vencida")}</div>
<div class="mini sub" style="margin-top:5px">Só concorre a hashtag útil nos últimos 20 posts daquela rede. Peso separado por rede.</div></div>
<div class="card"><h4 data-ico="nota" data-t="14">Suas correções viram regra</h4><div class="peq">Você trocou "Confira" por "Dá uma olhada" 14 vezes no Instagram. Agora o modelo usa "Dá uma olhada" nessa rede. No LinkedIn continua "Confira".</div></div></div>
<div class="vidro painel col" style="gap:9px" id="email">
<h3 data-ico="chat" data-t="14">E-mail</h3>
<div class="g2"><div class="campo">Enviar por<div class="inp">{rd("GM","Gmail · oficina3d")} pela API</div></div><div class="campo">Lista<div class="inp">312 clientes que pediram novidades</div></div></div>
<div class="campo">Assunto · pré-cabeçalho<div class="inp">Black Friday: PETG com 20% até sexta · "e o Atlas v2 chegou"</div></div>
<div class="campo">Corpo<div class="inp" style="min-height:40px;align-items:flex-start">Olá, {{nome}}. Separei 3 cores de PETG com 20% de desconto até 29/11...</div></div>
<div class="g2"><div class="inp">Anexo: catalogo_bf.pdf · 3,1 MB ✓<span class="cont">acima de 25 MB vira link</span></div><div class="inp">Link de descadastro ✓</div></div>
<div class="aviso az">Envio em lotes de 50 a cada 10 min, abaixo do limite diário da conta; cada lote fica no diário de envio.</div>
<h3 data-ico="livro" data-t="14">Artigo e blog</h3>
<table><tr><th>Destino</th><th>Caminho</th><th>Estado</th></tr>
<tr><td>{rd("WP")}</td><td>API REST · sobe como rascunho com imagens</td><td>{chip("ok","rascunho pronto")}</td></tr>
<tr><td>{rd("BG")}</td><td>API v3 · rascunho com isDraft</td><td>{chip("ok","rascunho pronto")}</td></tr>
<tr><td>{rd("MD")}</td><td>não aceita integrações novas desde 2025</td><td>{chip("no","não vai postar")}</td></tr>
<tr><td>{rd("TG","Telegram (canal)")}</td><td>robô do canal</td><td>{chip("ok","pronto")}</td></tr></table>
<div class="linha"><a class="btn s" href="tela_02_nova_publicacao.html">← Voltar</a><a class="btn" style="margin-left:auto" href="tela_08_revisao.html" data-ico="olho">Ir para a revisão em grade</a></div></div>'''
salvar("07","area_texto_email",casca("07","area_texto_email","Imagem, texto, artigo e e-mail","02",("07","Imagem e texto"),t07,cols="78px 1fr 1fr"))

# ---------------- TELA 08 REVISÃO EM GRADE ----------------
cards = [("YS","Shorts","ok","pronto","19:15 hoje","V1 vertical · 1:42"),("YT","vídeo longo","ok","pronto","sáb 21/11 10:00","V2 horizontal"),
 ("TT","TikTok","av","rascunho no app","você publica no celular","V1 · rótulo marca própria"),("IG","Reels","ok","pronto","10:30 hoje","capa 00:12"),
 ("FR","Reels FB","ok","pronto","10:45 hoje","mesmo arquivo do Reels"),("TH","Threads","ok","pronto","12:00 hoje","V3 curta"),
 ("LI","LinkedIn","av","texto próprio","ter 17/11 08:00","V2 · sem emoji"),("X","X","av","US$ 0,20","12:10 hoje","tem link: custo maior"),
 ("PI","Pinterest","av","só você vê","qua 18/11","acesso Trial"),("TV","Thingiverse","ok","pronto","19:00 hoje","modelo + 6 fotos"),
 ("PR","Printables","av","pela tela","quando você estiver","OTA para antes de publicar"),("KW","Kwai","no","não vai postar","sem API","pacote no celular")]
cg = "".join(f'''<div class="card" style="padding:8px 10px"><div class="linha">{rd(a,n)}<span style="margin-left:auto">{chip(t,s)}</span></div>
<div class="prev" style="height:62px;margin:6px 0;background:linear-gradient(135deg,{CORES[a]}55,#0b1220);display:grid;place-items:center" data-ico="play" data-t="18"></div>
<div class="mini">@oficina3d.doug · {h}</div><div class="mini sub">{o}</div><div class="linha" style="margin-top:5px"><a class="mini az-t" href="{"tela_04_area_3d.html" if a in ("TV","PR") else "tela_03_area_video.html"}">editar só este</a></div></div>''' for a,n,t,s,h,o in cards)
t08 = f'''<div class="vidro painel col" style="gap:9px">
<div class="linha"><h3 data-ico="olho" data-t="14" style="margin:0;flex:1">Revisão em grade · Suporte Dobrável Atlas v2 · 12 destinos</h3>
<span class="seg"><span class="on">Tema escuro</span><span>Tema claro</span></span><span class="chip ok">contraste ok em 11/11</span></div>
<div class="g4" style="gap:8px">{cg}</div></div>
<div class="vidro painel col" style="gap:9px">
<h3 data-ico="escudo" data-t="14">Antes de aprovar</h3>
<div class="aviso no"><b>Já agendado:</b> este vídeo vai para o Facebook em 21/11 por um pedido do Marketing (20). A trava olha vídeo + rede + conta no calendário inteiro. <b>[Manter os dois]</b> <b>[Tirar o de 21/11]</b></div>
<div class="aviso">TikTok: vai para a caixa de rascunhos do app (API não auditada). Ninguém vê até você publicar no celular.</div>
<div class="aviso">Pinterest: o pin fica visível só para você até a aprovação Standard da API.</div>
<div class="aviso">X: post com link custa cerca de US$ 0,20 pela API paga por uso.</div>
<div class="aviso no">Kwai: não vai postar. Motivo: sem API de publicação. O pacote fica em Atlas_v2\\kwai\\ para o celular.</div>
<div class="card"><h4>Conta e objetivo</h4><div class="peq">Todos os destinos são da conta comercial <b>@oficina3d.doug</b>, igual ao objetivo "comercial". Nenhum vai para a conta pessoal.</div></div>
<div class="card"><h4>Links</h4><div class="peq">oficina3d.doug.com.br/atlas · thingiverse.com · domínios conferidos, abrem com https.</div></div>
<a class="btn" href="tela_09_disparo.html" data-ico="raio">Aprovar tudo (11) e mandar para a fila</a>
<a class="btn s" href="tela_10_agenda.html" data-ico="agenda">Aprovar e ver na agenda</a>
<a class="btn s" href="tela_03_area_video.html">← Voltar para editar</a>
<div class="mini sub">Aprovar não envia na hora: cada envio espera 5 minutos com um botão "cancelar envio".</div></div>'''
salvar("08","revisao",casca("08","revisao","Revisão em grade","08",None,t08,cols="78px 1fr 350px"))

# ---------------- TELA 09 DISPARO ----------------
def et(estados):
    nomes = ["Aprovado","Segurando 5 min","Enviando","Aceito pela rede","Confirmado na conta"]
    return '<div class="etapas">' + "".join(f'<span class="{c}">{n}</span>' for n,c in zip(nomes,estados)) + '</div>'
t09 = f'''<div class="vidro painel col" style="gap:9px">
<div class="linha"><h3 data-ico="raio" data-t="14" style="margin:0;flex:1">Disparo · cada rede tem o seu estado</h3><span class="btn s p" data-ico="pausa">Pausar tudo</span></div>
<table><tr><th style="width:150px">Destino</th><th>Etapas</th><th style="width:250px">Agora</th><th style="width:110px"></th></tr>
<tr><td>{rd("IG","Reels")}</td><td>{et(["f","f","f","f","f"])}</td><td class="peq">confirmado às 10:31 · link do post salvo</td><td><span class="btn p s">Abrir na rede</span></td></tr>
<tr><td>{rd("FR","Reels FB")}</td><td>{et(["f","f","f","a",""])}</td><td class="peq">aceito (id 1180…44) · conferindo se apareceu na página</td><td></td></tr>
<tr><td>{rd("TH")}</td><td>{et(["f","a","","",""])}</td><td class="peq">sai em <b>4:12</b> se você não cancelar</td><td><span class="btn p am">Cancelar envio</span></td></tr>
<tr><td>{rd("YS","Shorts")}</td><td>{et(["f","f","a","",""])}</td><td class="peq">parte 3 de 8 · envio retomável: se cair, continua da parte 4<div class="barra" style="margin-top:4px"><b style="width:38%"></b></div></td><td></td></tr>
<tr><td>{rd("IG","Instagram feed")}</td><td>{et(["f","f","x","",""])}</td><td class="peq"><b class="av-t">incerto:</b> sem resposta às 09:14. Conferindo os últimos posts da conta antes de qualquer nova tentativa.</td><td></td></tr>
<tr><td>{rd("TV")}</td><td>{et(["f","f","f","f","f"])}</td><td class="peq">publicado · MakerWorld pode importar agora</td><td><span class="btn p s">Abrir na rede</span></td></tr>
<tr><td>{rd("PR")}</td><td>{et(["f","x","","",""])}</td><td class="peq">pela tela: esperando a tela ficar livre (o RIP está gravando). Depois o OTA confere rede e conta antes de clicar.</td><td></td></tr>
<tr><td>{rd("TT")}</td><td>{et(["f","f","f","f",""])}</td><td class="peq">na caixa de rascunhos do app · falta você publicar</td><td></td></tr></table>
<h3 data-ico="relogio" data-t="14">Fila por rede (respeita o limite de cada uma)</h3>
<div class="g4">
<div class="card"><h4>{rd("TT")}</h4><div class="mini sub">início de envio: 6 por minuto</div><div class="barra"><b style="width:17%"></b></div></div>
<div class="card"><h4>{rd("IG")}</h4><div class="mini sub">3 de 100 posts em 24 h</div><div class="barra"><b style="width:3%"></b></div></div>
<div class="card"><h4>{rd("TH")}</h4><div class="mini sub">1 de 250 posts em 24 h</div><div class="barra"><b style="width:1%"></b></div></div>
<div class="card"><h4>{rd("GM")}</h4><div class="mini sub">lote 2 de 7 · 50 a cada 10 min</div><div class="barra"><b style="width:28%"></b></div></div></div>
<div class="linha"><a class="btn" href="tela_11_resultados.html" data-ico="grafico">Ver resultados</a><a class="btn s" href="tela_10_agenda.html" data-ico="agenda">Agenda</a></div></div>
<div class="vidro painel col" style="gap:9px">
<h3 data-ico="salvar" data-t="14">Diário de envio (à prova de queda)</h3>
<div class="log">09:13:58 IG feed  grava "enviando"<br>09:13:59 IG feed  pedido enviado<br>09:14:29 IG feed  sem resposta (30 s)<br>09:14:30 IG feed  estado "incerto"<br>09:14:31 IG feed  lê últimos 5 posts<br>09:15:02 IG feed  achou legenda+hora<br>09:15:02 IG feed  "confirmado" · sem repost<br>10:31:12 IG reels "confirmado"<br>10:44:40 FB reels "aceito" id 1180…44</div>
<div class="aviso az">Regra: grava "enviando" antes de mandar. Se cair a luz ou a rede não responder, ao voltar o CMP olha a própria conta antes de decidir repostar.</div>
<h3 data-ico="tela" data-t="14">Trava única da tela</h3>
<div class="card peq">Dono agora: <b>RIP (08)</b> gravando · na fila: CMP Printables, VA Shopee (mensagens). RAM livre 2,1 GB (mínimo 3 GB). Se você mexer no mouse durante um post pela tela, ele pausa.</div>
<h3 data-ico="alvo" data-t="14">Meta de aceite (ainda não rodado)</h3>
<div class="peq">Simulador de quedas em cada ponto do envio: zero duplicados e zero perdidos em 10.000 quedas. Resultado entra aqui separado de "postou de verdade".</div></div>'''
salvar("09","disparo",casca("09","disparo","Disparo","09",None,t09,cols="78px 1fr 340px"))

# ---------------- TELA 10 AGENDA ----------------
dias = [("Seg 16",[("10:30","IG","Atlas Reels","ok"),("12:00","TH","Atlas","ok"),("19:15","YS","Atlas Shorts","ok")]),
 ("Ter 17",[("08:00","LI","Atlas (texto próprio)","av"),("18:00","GM","BF lote 1–7","az")]),
 ("Qua 18",[("12:30","PI","Atlas pin","av"),("19:00","IG","BF carrossel","ok")]),
 ("Qui 19",[("19:30","FB","BF post","ok")]),
 ("Sex 20",[("00:30","X","BF lembrete","no"),("07:00","PC","Bastidores #12","ok"),("07:05","SC","Bastidores #12","ok")]),
 ("Sáb 21",[("10:00","YT","Atlas longo","ok"),("10:00","FB","Atlas (Marketing 20)","no")]),
 ("Dom 22",[("09:00","IG","Timelapse (pessoal)","az")])]
cal = "".join(f'<div class="card" style="padding:7px;min-height:300px"><div class="peq" style="font-weight:700;margin-bottom:6px">{d}</div>' +
   "".join(f'<div style="border-left:3px solid {CORES[a]};background:rgba(255,255,255,.05);border-radius:0 7px 7px 0;padding:4px 6px;margin-bottom:5px"><div class="mini"><b>{h}</b> · {NOMES[a]}</div><div class="mini sub">{t}</div>{"" if c=="ok" else chip(c,{"av":"ver aviso","az":"lote/pessoal","no":"conferir"}[c])}</div>' for h,a,t,c in itens) + '</div>' for d,itens in dias)
t10 = f'''<div class="vidro painel col" style="gap:9px">
<div class="linha"><h3 data-ico="agenda" data-t="14" style="margin:0;flex:1">Agenda · semana de 16 a 22/11/2026</h3><span class="seg"><span>Dia</span><span class="on">Semana</span><span>Mês</span></span>
<a class="btn p" href="tela_02_nova_publicacao.html" data-ico="mais">Novo agendamento</a></div>
<div style="display:grid;grid-template-columns:repeat(7,1fr);gap:7px">{cal}</div>
<div class="g2">
<div class="aviso no"><b>Sex 20/11 às 00:30</b> (daqui a 3 dias e 16 horas, de madrugada): lembrete da Black Friday no X. Hora estranha para essa conta. <b>[Mudar para 08:00]</b> <b>[Manter]</b></div>
<div class="aviso no"><b>Sáb 21/11 10:00</b>: o mesmo vídeo no Facebook duas vezes (seu e do Marketing 20). <a href="tela_08_revisao.html"><b>[Resolver na revisão]</b></a></div></div>
<div class="card peq"><b>Melhor horário (com margem):</b> Instagram 19h–21h rende +12% sobre a mediana da conta, mas a variação normal é ±18% em 6 posts: ainda não é conclusão. YouTube Shorts sem dado suficiente.</div></div>
<div class="vidro painel col" style="gap:9px">
<h3 data-ico="sol" data-t="14">Ao ligar o PC hoje (08:12)</h3>
<div class="peq sub">O PC ficou desligado de sábado 14/11 22:40 até hoje 08:10. A agenda é tarefa do Executor sem Claude: nada saiu sozinho.</div>
<div class="card"><div class="linha"><b class="peq">Bom dia de domingo</b>{chip("no","venceu")}</div><div class="mini sub">{rd("IG")} validade: dom 15/11 12:00 → não faz mais sentido</div><div class="linha" style="margin-top:5px"><span class="btn p s">Descartar</span><span class="btn p s">Reescrever</span></div></div>
<div class="card"><div class="linha"><b class="peq">Teaser do Atlas</b>{chip("ok","ainda vale")}</div><div class="mini sub">{rd("TH")} validade: 18/11 · ordem original mantida</div></div>
<div class="campo">Espaço mínimo entre posts na mesma rede<div class="inp">45 min</div></div>
<span class="btn">Confirmar redistribuição</span>
<h3 data-ico="regra" data-t="14">Regras da agenda</h3>
<div class="peq">Todo agendamento tem validade (padrão 24 h; promoção: fim da promoção). Atrasado sai na ordem original e espaçado. Vencido vai para você decidir.</div>
<a class="btn s" href="tela_13_configuracoes.html" data-ico="engrenagem">Mudar regras</a></div>'''
salvar("10","agenda",casca("10","agenda","Agenda","10",None,t10,cols="78px 1fr 320px"))

# ---------------- TELA 11 RESULTADOS E APRENDIZADO ----------------
barras = [("IG",1.34,0.18),("FB",0.92,0.22),("TH",1.08,0.3),("YS",None,0),("LI",1.21,0.25),("X",0.71,0.35),("TV",1.6,0.4)]
svgb = '<svg width="100%" height="150" viewBox="0 0 560 150"><line x1="0" y1="80" x2="560" y2="80" stroke="#a5f3fc" stroke-dasharray="4 4" opacity=".5"/><text x="0" y="14" fill="#a5f3fc" font-size="10">traço = mediana da conta (1,0)</text>'
for i,(a,v,m) in enumerate(barras):
    x = 30 + i*76
    if v is None:
        svgb += f'<rect x="{x}" y="60" width="34" height="20" rx="4" fill="none" stroke="#64748b" stroke-dasharray="3 3"/><text x="{x-6}" y="100" fill="#94a3b8" font-size="10">pendente</text>'
    else:
        h = v*60
        svgb += f'<rect x="{x}" y="{140-h}" width="34" height="{h}" rx="4" fill="{CORES[a]}"/><line x1="{x+17}" y1="{140-h-m*60}" x2="{x+17}" y2="{140-h+m*60}" stroke="#fff" opacity=".7"/>'
    svgb += f'<text x="{x+6}" y="148" fill="#cbd5e1" font-size="10">{a}</text>'
svgb += '</svg>'
grafo = '''<svg width="100%" height="230" viewBox="0 0 360 230" font-size="9.5" fill="#e0f2fe">
<g stroke="#67e8f9" opacity=".55"><line x1="180" y1="115" x2="70" y2="40" stroke-width="3"/><line x1="180" y1="115" x2="300" y2="45" stroke-width="2"/><line x1="180" y1="115" x2="60" y2="180" stroke-width="1.2"/><line x1="180" y1="115" x2="300" y2="185" stroke-width="2.5"/><line x1="70" y1="40" x2="300" y2="45" stroke-width="1"/><line x1="300" y1="185" x2="200" y2="210" stroke-width="1"/></g>
<line x1="180" y1="115" x2="200" y2="210" stroke="#f87171" stroke-width="1.5" stroke-dasharray="3 3"/>
<circle cx="180" cy="115" r="16" fill="#0891b2"/><text x="150" y="145">cmp:post:hexa_v1</text>
<circle cx="70" cy="40" r="10" fill="#c026d3"/><text x="30" y="25">cmp:rede:instagram</text>
<circle cx="300" cy="45" r="10" fill="#f59e0b"/><text x="250" y="25">cmp:objetivo:comercial</text>
<circle cx="60" cy="180" r="8" fill="#64748b"/><text x="16" y="200">cmp:hashtag:#maker (0,22)</text>
<circle cx="300" cy="185" r="10" fill="#16a34a"/><text x="250" y="207">cmp:frase:gancho_pergunta</text>
<circle cx="200" cy="210" r="7" fill="#f87171"/><text x="150" y="228">cmp:horario:00h30 (−)</text></svg>'''
t11 = f'''<div class="vidro painel col" style="gap:9px">
<h3 data-ico="grafico" data-t="14">Resultados · Porta-cabos Hexa v1 (publicado em 08/11; D+1 e D+7 fechados)</h3>
<div class="card">{svgb}<div class="mini sub">Barras = alcance dividido pela mediana da própria conta naquela rede. Traço branco = variação normal da conta. Barra dentro do traço não prova nada.</div></div>
<table><tr><th>Destino</th><th>D+1</th><th>D+7</th><th>Mediana D+7 da conta</th><th>Nota</th><th>Leitura</th></tr>
<tr><td>{rd("IG","Reels")}</td><td>1.380</td><td>2.140</td><td>1.600</td><td>0,67</td><td class="peq">acima, mas dentro da margem (±18%)</td></tr>
<tr><td>{rd("TV")}</td><td>120 downloads</td><td>310 downloads</td><td>190</td><td>0,80</td><td class="peq">acima da margem: conta como sinal</td></tr>
<tr><td>{rd("X")}</td><td>300</td><td>420</td><td>590</td><td>0,36</td><td class="peq">abaixo; post com link custou US$ 0,20</td></tr>
<tr><td>{rd("YS","Shorts · Atlas v2")}</td><td>—</td><td>—</td><td>—</td><td>pendente</td><td class="peq">postado hoje: nota só em D+1 (17/11) e D+7 (23/11)</td></tr></table>
<div class="g2">
<div class="card peq"><h4 data-ico="alvo" data-t="14">Teste de estratégia</h4>"Gancho em pergunta" contra "gancho em número": 7 contra 7 posts, +9% (margem ±15%). Continua em teste; 30% dos posts ficam na antiga para comparar.</div>
<div class="card peq"><h4 data-ico="mao" data-t="14">A sua regra manda</h4>Você prefere LinkedIn sem emoji. O resultado sugere +4% com emoji. Isso fica só como sugestão; nada muda sozinho.</div></div></div>
<div class="vidro painel col" style="gap:8px">
<h3 data-ico="grafo" data-t="14">Grafo de aprendizado (formato GEP)</h3>
<div class="prev" style="background:radial-gradient(circle at 50% 50%,#0c4a6e,#020617)">{grafo}</div>
<div class="mini sub">Um episódio por publicação, com a rede como variável. Os nós de conteúdo contam uma vez por post, não uma vez por rede.</div>
<div class="log">episódio cmp:ep:2026-11-08:hexa_v1<br>  origem: uso_programa<br>  nota: pendente → D+1 0,58 → D+7 0,67<br>  variáveis: rede, objetivo, horário, frase, hashtags<br>  correção do doug: 3 trocas de texto</div>
<div class="aviso az">Arquivo E:\\NERAEL_GEP\\cmp.gep.sqlite. Pesos separados por objetivo e por rede. Senhas e tokens nunca entram no grafo.</div>
<span class="btn s" data-ico="compartilhar">Exportar episódio para o Nerael</span></div>'''
salvar("11","resultados",casca("11","resultados","Resultados e aprendizado","11",None,t11,cols="78px 1fr 400px"))

# ---------------- TELA 12 PLATAFORMAS ----------------
cat = [("Vídeo",[("YT","sim","API · auditoria tira o limite de privado","conectado"),("TT","sim","API · não auditada só posta privado ou rascunho","rascunho"),("FR","sim","API da página","conectado"),("KW","não","pacote para o celular","não posta")]),
 ("Social",[("IG","sim","API · conta de criador ou comercial ligada a página","conectado"),("X","sim, paga","paga por uso; novos sem plano grátis","conectado"),("TH","sim","API · 250 posts em 24 h","conectado"),("BS","sim, aberta","protocolo aberto","conectado"),("PI","sim","Trial: pin privado até Standard","Trial")]),
 ("Trabalho",[("LI","sim","w_member_social (perfil) · w_organization_social (página)","vence em 6 dias")]),
 ("E-mail",[("GM","sim","API · 500 destinatários por mensagem","conectado"),("OU","sim","Microsoft Graph","não conectado")]),
 ("Produtos",[("ML","sim","API · atributos por categoria","conectado"),("SH","sim","Open Platform · app aprovado","conectado"),("ET","sim","API v3 · rascunho; who_made, when_made, taxonomia","não conectado")]),
 ("3D",[("TV","sim","API REST com OAuth","conectado"),("PR","não","pela tela (OTA) ou pacote","pela tela"),("MW","não","importa do Thingiverse/Printables","vinculado"),("C3","parcial","GraphQL; arquivo não confirmado","pacote")]),
 ("Áudio",[("SC","sim","API de envio","conectado"),("DI","não (Spotify)","só por distribuidora","pacote")]),
 ("Blog",[("WP","sim","API REST","conectado"),("MD","fechada","sem integrações novas","não posta")])]
est = {"conectado":"ok","rascunho":"av","não posta":"no","Trial":"av","vence em 6 dias":"no","não conectado":"az","pela tela":"av","vinculado":"ok","pacote":"av"}
def tbg(grupos):
    return '<table style="font-size:11px"><tr><th>Plataforma</th><th>API</th><th>Como publica</th><th>Conexão</th></tr>' + "".join(f'<tr class="grupo"><td colspan="4">{g}</td></tr>' + "".join(f'<tr><td>{rd(a)}</td><td class="mini">{api}</td><td class="mini">{como}</td><td>{chip(est[e],e)}</td></tr>' for a,api,como,e in itens) for g,itens in grupos) + '</table>'
tb12 = f'<div class="g2" style="gap:12px;align-items:start">{tbg(cat[:3])}{tbg(cat[3:])}</div>'
t12 = f'''<div class="vidro painel col" style="gap:6px">
<div class="linha"><h3 data-ico="globo" data-t="14" style="margin:0;flex:1">Plataformas · 45 no catálogo, em 9 grupos</h3>
<span class="seg"><span class="on">Todas</span><span>Vídeo</span><span>Social</span><span>Mensagem</span><span>Trabalho</span><span>E-mail</span><span>Produtos</span><span>3D</span><span>Áudio</span><span>Blog</span></span></div>
<div style="overflow:hidden">{tb12}</div>
<div class="g3"><div class="aviso no"><b>Não vão postar hoje:</b> Kwai, Medium, Spotify direto (só distribuidora), Amazon (sem conta).</div><div class="aviso"><b>Só pela tela ou celular:</b> Printables, Stories e Reels com música da biblioteca do app.</div><div class="aviso az"><b>Pedidos de aprovação</b> abertos no 1º dia: auditoria TikTok, Standard Pinterest, auditoria Google.</div></div>
<div class="mini sub">Tabela de regras com data: revisada em 16/11/2026, próxima revisão 16/12/2026. <a href="PLATAFORMAS.md" class="az-t">Abrir a tabela completa (PLATAFORMAS.md)</a>.</div></div>
<div class="vidro painel col" style="gap:9px">
<h3 data-ico="api" data-t="14">Assistente de conexão · LinkedIn</h3>
<div class="etapas"><span class="f">1 Conta</span><span class="f">2 App</span><span class="a">3 Permissão</span><span>4 Teste</span><span>5 Pronto</span></div>
<div class="card peq"><b>Passo 3 de 5.</b> No portal de desenvolvedor do LinkedIn, aba "Products", adicione "Share on LinkedIn". Isso dá a permissão de postar no seu perfil. Para a página da empresa é outra permissão e você precisa ser administrador.</div>
<div class="prev" style="height:110px;background:linear-gradient(135deg,#e2e8f0,#cbd5e1);color:#0f172a;padding:10px;font-size:11px">[imagem da tela do portal com a aba "Products" marcada em vermelho]</div>
<div class="campo">Cole aqui o código que apareceu<div class="inp">•••••••••••••• (vai direto para o cofre do Windows)</div></div>
<div class="linha"><span class="btn p s">← Passo anterior</span><span class="btn p">Testar conexão</span></div>
<h3 data-ico="relogio" data-t="14">Validade das conexões</h3>
<div class="inp">{rd("LI")}<span class="cont no-t">vence em 6 dias · renovar</span></div>
<div class="inp">{rd("IG")}<span class="cont">54 dias</span></div>
<div class="inp">{rd("YT")}<span class="cont">renovação automática</span></div>
<div class="mini sub">Cada post agendado confere a conexão antes de sair, não só no teste diário.</div></div>'''
salvar("12","plataformas",casca("12","plataformas","Plataformas e conexões","12",None,t12,cols="78px 1fr 380px"))

# ---------------- TELA 13 CONFIGURAÇÕES ----------------
def opc(t, v, d=""):
    return f'<div class="inp"><b style="font-weight:600">{t}</b><span class="cont" style="color:#e0f2fe">{v}</span></div>' + (f'<div class="mini sub" style="margin:-3px 0 3px 4px">{d}</div>' if d else "")
t13 = f'''<div class="vidro painel col" style="gap:7px">
<h3 data-ico="escudo" data-t="14">Segurança e contas</h3>
{opc("Onde ficam senhas e tokens","Cofre de Credenciais do Windows","um cofre só, usado também pelo VA (20), Chatbot (26) e SQL (27). Nunca em arquivo, log, backup ou grafo.")}
{opc("Permissão pedida a cada rede","a menor que dá para postar")}
{opc("Postiz (opcional)","desligado","se ligar: programa separado, sem modificar, só pela API dele, ouvindo só no próprio PC, senha trocada na instalação.")}
<h3 data-ico="fantasma" data-t="14">Modo ensaio</h3>
{opc("Modo ensaio ao abrir","ligado","simulador de cada rede com as mesmas regras de tamanho, formato e limite. Conta real só com você desligando aqui.")}
{opc("Relatório","separa “passou no simulado” de “postou de verdade”")}
<h3 data-ico="agenda" data-t="14">Agenda</h3>
{opc("Quem acorda o CMP na hora","Executor sem Claude (tarefa do Windows)","sem servidor ligado o dia inteiro; uma agenda e uma trava de duplicado só.")}
{opc("Validade padrão","24 h · promoção: até o fim")}
{opc("Espaço mínimo na mesma rede","45 min")}
{opc("Segurar antes de enviar","5 min com “cancelar envio”")}
{opc("Trava de duplicado","avisa e pede confirmação","olha vídeo + rede + conta no calendário inteiro.")}</div>
<div class="vidro painel col" style="gap:7px">
<h3 data-ico="tela" data-t="14">Postar pela tela (OTA)</h3>
{opc("Trava da tela","única com VA e RIP · fila com prioridade")}
{opc("RAM livre mínima","3 GB · se faltar, adia e avisa")}
{opc("Você mexeu no mouse","pausa o post e espera")}
{opc("O que o OTA lê","só o formulário de postar","não guarda imagem de mensagens nem de seguidores.")}
{opc("Depois de queda","recomeça do passo zero, limpa o rascunho que ficou")}
<h3 data-ico="video" data-t="14">Conversão de vídeo</h3>
{opc("Motor","FFmpeg no processador · uma conversão por vez · prioridade baixa")}
{opc("Placa de vídeo","opcional (NVENC) · cai para o processador sozinha")}
{opc("Versões convertidas","apagar depois que a rede confirmar")}
<h3 data-ico="cerebro" data-t="14">Aprendizado</h3>
{opc("Arquivo do grafo","E:\\NERAEL_GEP\\cmp.gep.sqlite")}
{opc("Modelo de IA dentro do programa","nenhum","texto por modelos de frase; legenda digitada; corte por regra.")}
{opc("Gerador de texto","um só, compartilhado com Marketing (20) e Chatbot (26)")}
{opc("Esquecimento de hashtag","energia cai pela metade a cada 30 dias")}
{opc("Posts na estratégia antiga para comparar","30%")}
{opc("Conserto de conexão","só entra depois do teste de todas as redes")}
<div class="linha"><span class="btn" data-ico="salvar">Salvar</span><a class="btn s" href="tela_01_inicio.html">Voltar ao início</a></div></div>'''
salvar("13","configuracoes",casca("13","configuracoes","Configurações","13",None,t13,cols="78px 1fr 1fr"))

# ---------------- TELA 14 AJUDA / MODO INSTRUÇÃO ----------------
t14 = f'''<div class="vidro painel col" style="gap:10px">
<div class="linha"><div style="font-size:19px;font-weight:700">Modo instrução</div><span class="chip az">balões ligados em todas as telas</span><a class="btn p" style="margin-left:auto" href="tela_01_inicio.html">Sair do modo instrução</a></div>
<div class="drop" style="height:150px"><b>Publicar</b><div class="peq sub">arraste a pasta da campanha</div></div>
<table><tr><th>Destino</th><th>Resultado</th><th>O que fazer</th></tr>
<tr><td>{rd("YS")}</td><td>{chip("ok","aceita")}</td><td class="peq">vertical cabe</td></tr>
<tr><td>{rd("TT")}</td><td>{chip("av","rascunho no app")}</td><td class="peq">você publica no celular</td></tr>
<tr><td>{rd("KW")}</td><td>{chip("no","não vai postar")}</td><td class="peq">pacote no celular</td></tr></table>
<div class="etapas" style="margin-top:20px"><span class="f">Aprovado</span><span class="a">Segurando 5 min</span><span>Enviando</span><span>Aceito</span><span>Confirmado</span></div>
<div class="g3" style="margin-top:14px"><div class="card" style="height:120px"><h4>Agenda</h4></div><div class="card" style="height:120px"><h4>Resultados</h4></div><div class="card" style="height:120px"><h4>Grafo</h4></div></div></div>
<div class="vidro painel col" style="gap:8px">
<h3 data-ico="livro" data-t="14">Perguntas comuns</h3>
<div class="card peq"><b>Por que o TikTok não publica direto?</b><br>O app do CMP ainda não passou na auditoria do TikTok. Até lá, a regra do TikTok é: só privado. O CMP manda para a sua caixa de rascunhos.</div>
<div class="card peq"><b>O que é "incerto"?</b><br>A rede não respondeu. O CMP não reposta: primeiro olha a sua conta para ver se o post já está lá.</div>
<div class="card peq"><b>Por que o Kwai e o Medium dizem "não vai postar"?</b><br>Não têm caminho oficial aberto para programas. O CMP avisa logo ao escolher o arquivo, não no fim.</div>
<div class="card peq"><b>O PC estava desligado na hora marcada.</b><br>Ao ligar, você vê a fila atrasada. O que venceu espera a sua decisão.</div>
<a class="btn s" href="tela_12_plataformas.html" data-ico="globo">Ver o que cada plataforma exige</a></div>'''
balões = [(120,96,"<b>Abas:</b> Publicar começa tudo. Revisão, Disparo, Agenda e Resultados seguem a ordem do trabalho."),
 (14,250,"<b>Áreas:</b> cada tipo de arquivo tem a sua configuração. Vídeo vale para todas as redes de vídeo; 3D para todos os sites 3D."),
 (440,225,"<b>Arraste aqui:</b> o CMP descobre os tipos pelo conteúdo e já confere cada rede."),
 (720,330,"<b>Conferência imediata:</b> verde aceita, âmbar aceita com condição, vermelho não vai postar. Sempre com o motivo escrito."),
 (330,470,"<b>Etapas do envio:</b> 5 minutos para cancelar; o envio é anotado antes de sair, para nunca postar duas vezes."),
 (150,640,"<b>Agenda:</b> roda no Executor sem Claude. Cada post tem validade."),
 (560,640,"<b>Resultados:</b> comparados com a mediana da sua conta, com a margem de sorte."),
 (880,620,"<b>Grafo:</b> o que o CMP aprende vai para cmp.gep.sqlite, no formato do cérebro do Nerael."),
 (560,92,"<b>Modo ensaio:</b> ligado, nada sai de verdade. Ótimo para testar."),
 (1190,92,"<b>Ajuda:</b> liga e desliga estes balões.")]
extra = '<div class="veu"></div>' + "".join(f'<div class="ajuda" style="left:{x}px;top:{y}px">{t}</div>' for x,y,t in balões)
salvar("14","ajuda",casca("14","ajuda","Ajuda · modo instrução","14",None,t14,cols="78px 1fr 360px",extra=extra))
print("ok")
