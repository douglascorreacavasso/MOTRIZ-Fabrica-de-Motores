/* LABORATÓRIO ESOTÉRICO · MESA (a primeira tela do Laboratório que já existia na Mega, extraída e melhorada). Claude, 01/12/2026.
   O que veio da tela original (Tkinter, laboratorio_esoterico.py): coluna de cores (MARCAÇÃO, LINHA, MATRIZ, LIMPAR), "Matriz de Números" com cartões
   quadrados e os formatos (quadrado, retângulo, círculo, hexágono, pentágono, quadrado fixo + os 14 da matriz web), tamanho P/M/G,
   "Reproduzir 10 jogos", "Números selecionados" (campo que aceita colar), nome da técnica, data alvo, data feito, descrição, lista de técnicas
   e "Meus chutes". O que mudou: reproduzir usa os 10 últimos jogos REAIS (a original sorteava jogos de exemplo), animação lenta (nunca mais que
   2,5 trocas por segundo), tempos entre cliques gravados, chute SELADO com conferência automática e linha do acaso ao lado de tudo. */
'use strict';
const M = { marc: [], cliques: [], linhas: [], tClique: null, lado: 'tecnica', cor: { marc: '#90ee90', linha: '#8fb3d9', fundo: '#2b3440' }, tam: 'M', modoLinha: false,
  anim: null, destaque: new Set(), jogos: null, tecnicas: null, chutes: null };
const TAM_FONTE = { P: 0.9, M: 1.25, G: 1.6 };
const lum = hex => { const n = parseInt(hex.slice(1), 16); return (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255; };
const corTexto = hex => lum(hex) > 0.6 ? '#1b222b' : '#eef2f6';
const pad2 = n => String(n).padStart(2, '0');
const noLimite = () => (S.bloco && S.bloco.proxima && !S.revelado) ? S.bloco.m : 30;
const emTreino = () => !!(S.bloco && S.bloco.estado === 'aberto');
function tentAtual() { return S.bloco && S.bloco.proxima ? S.bloco.tentativas.find(t => t.n === S.bloco.proxima) : null; }
function marcarTempo() { S.t0 = Date.now(); S.pausas = 0; S.pausaIni = null; }
const marcados = () => M.marc.map(x => x.n);

async function renderMesa() {
  const el = $('#aba-mesa'), I = S.inicio;
  if (S.bloco && !M.ladoEscolhido) M.lado = 'treino';
  S.mesa = await api('mesa', { formato: S.formato, ordem: S.ordem, semente: 1 });
  const orig = I.formatos_originais || [];
  if (!M.mini) { try { M.mini = (await api('formatos')).miniaturas; } catch (e) { M.mini = {}; } }
  const minis = Object.keys(I.formatos).map(k => `<button type="button" class="mini ${k === S.formato ? 'on' : ''}" data-f="${k}" title="${esc(labText(I.formatos[k]))}" aria-label="${esc(labText(I.formatos[k]))}">${miniSvg(k)}</button>`).join('');
  el.innerHTML = `<div class="mesa-grid ${M.grande ? 'grande' : ''}">
    <aside class="cores vidro">
      <label class="vbtn" id="lMarc" style="background:${M.cor.marc};color:${corTexto(M.cor.marc)}" title="Cor da marcação">M A R C A Ç Ã O<input type="color" id="cMarc" value="${M.cor.marc}"></label>
      <button class="vbtn ${M.modoLinha ? 'ativo' : ''}" id="bLinha" title="Desenhar linhas retas na matriz" style="border-color:${M.cor.linha}">${M.modoLinha ? 'L I N H A (ativo)' : 'L I N H A'}</button>
      <label class="vbtn peq" title="Cor da linha" style="background:${M.cor.linha};color:${corTexto(M.cor.linha)}">cor<input type="color" id="cLinha" value="${M.cor.linha}"></label>
      <label class="vbtn" id="lFundo" style="background:${M.cor.fundo};color:${corTexto(M.cor.fundo)}" title="Cor da matriz">M A T R I Z<input type="color" id="cFundo" value="${M.cor.fundo}"></label>
      <button class="vbtn" id="bLimpar">L I M P A R</button>
      <div class="minis" id="minis" title="Formatos da matriz: um clique troca">${minis}</div>
    </aside>
    <section>
      <div class="vidro painel"><div class="linha entre"><h3>Matriz de Números <span class="sub" id="chipModo"></span></h3><button type="button" class="btn s peq" id="bExpandir" title="Aumentar ou diminuir a área da matriz" aria-pressed="${M.grande ? 'true' : 'false'}">${M.grande ? '⤡ Diminuir' : '⤢ Expandir'}</button></div>
        <div class="palco" id="palco" style="background:${M.cor.fundo}"><svg id="svgMesa" viewBox="0 0 ${S.mesa.largura} ${S.mesa.altura}" role="img" aria-label="Matriz com as 60 dezenas"></svg></div>
        <div class="linha fmt"><span class="sub">Formato:</span>
          <select id="sFormato" title="Todos os formatos">${Object.entries(I.formatos).map(([k, v]) => `<option value="${k}" ${k === S.formato ? 'selected' : ''}>${esc(labText(v))}</option>`).join('')}</select></div>
        <div class="linha fmt"><span class="sub">Ordem das dezenas:</span><select id="sOrdem">${Object.entries(I.ordens).map(([k, v]) => `<option value="${k}" ${k === S.ordem ? 'selected' : ''}>${esc(labText(v))}</option>`).join('')}</select>
          <span id="grupoTam" style="display:inline-flex;flex-wrap:wrap;align-items:center;gap:.4rem"><span class="sub">Tamanho dos números:</span>${['P', 'M', 'G'].map(t => `<label class="rd"><input type="radio" name="tam" value="${t}" ${M.tam === t ? 'checked' : ''}> ${t}</label>`).join('')}</span></div>
        <div class="linha fmt"><span class="sub">Acender os 10 últimos jogos:</span><input type="range" id="vel" min="0.04" max="2" step="0.01" value="${M.vel || 0.8}" style="width:9rem"><span class="sub" id="velTxt">${velTxt(M.vel || 0.8)}</span>
          <button class="btn s" id="bPlay">▶ Reproduzir</button><span class="sub" id="playTxt"></span></div>
      </div>
    </section>
    <aside class="lado">
      <div class="sub-abas" id="subL">${[['treino', 'Treino selado'], ['tecnica', 'Técnica'], ['chute', 'Meus chutes'], ['jogos', 'Últimos jogos']].map(([k, n]) => `<button class="opc ${M.lado === k ? 'on' : ''}" data-l="${k}">${n}</button>`).join('')}</div>
      <div class="vidro painel" id="ladoCorpo"></div>
    </aside></div>`;
  desenharMesa();
  $$('#minis .mini').forEach(b => b.onclick = tentar(async () => { S.formato = b.dataset.f; await renderMesa(); }));
  $('#bExpandir').onclick = () => { M.grande = !M.grande; const g = $('.mesa-grid'); g.classList.toggle('grande', M.grande); const b = $('#bExpandir'); b.textContent = M.grande ? '⤡ Diminuir' : '⤢ Expandir'; b.setAttribute('aria-pressed', M.grande ? 'true' : 'false'); };
  $('#sFormato').onchange = tentar(async e => { S.formato = e.target.value; await renderMesa(); });
  $('#sOrdem').onchange = tentar(async e => { S.ordem = e.target.value; await renderMesa(); });
  $$('input[name=tam]').forEach(r => r.onchange = () => { M.tam = r.value; desenharMesa(); });
  $('#cMarc').oninput = e => { M.cor.marc = e.target.value; $('#lMarc').style.background = M.cor.marc; $('#lMarc').style.color = corTexto(M.cor.marc); };
  $('#cLinha').oninput = e => { M.cor.linha = e.target.value; $('#bLinha').style.borderColor = M.cor.linha; };
  $('#cFundo').oninput = e => { M.cor.fundo = e.target.value; $('#palco').style.background = M.cor.fundo; desenharMesa(); };
  $('#bLinha').onclick = () => { M.modoLinha = !M.modoLinha; toast(M.modoLinha ? 'Modo linha: arraste na matriz para desenhar uma linha reta.' : 'Modo linha desligado.'); $('#bLinha').classList.toggle('ativo', M.modoLinha); $('#bLinha').textContent = M.modoLinha ? 'L I N H A (ativo)' : 'L I N H A'; ligarDesenho($('#svgMesa')); };
  $('#bLimpar').onclick = () => { if (!M.marc.length && !M.linhas.length || confirm(labText('Limpar todas as marcações e linhas?'))) { M.marc = []; M.cliques = []; M.linhas = []; M.tClique = null; desenharMesa(); atualizaMarcas(); } };
  $('#vel').oninput = e => { M.vel = +e.target.value; $('#velTxt').textContent = velTxt(M.vel); };
  $('#bPlay').onclick = tentar(reproduzir);
  $$('#subL .opc').forEach(b => b.onclick = () => { M.lado = b.dataset.l; M.ladoEscolhido = true; $$('#subL .opc').forEach(x => x.classList.toggle('on', x === b)); renderLado(); });
  await renderLado();
}

/* ------------------------------------------------------------------ desenho da matriz (cartões quadrados, como a tela original) */
function desenharMesa() {
  const svg = $('#svgMesa'); if (!svg) return; const D = S.mesa, rev = S.revelado;
  const fs = D.hh * 1.05 * (TAM_FONTE[M.tam] / 1.25);
  svg.innerHTML = '';
  const gl = document.createElementNS(NS, 'g'); gl.setAttribute('id', 'gLinhas'); gl.setAttribute('pointer-events', 'none');
  for (const z of D.dezenas) {
    const g = document.createElementNS(NS, 'g'); g.dataset.n = z.n; g.setAttribute('class', 'cartao');
    g.innerHTML = `<rect x="${z.x - D.hw}" y="${z.y - D.hh}" width="${2 * D.hw}" height="${2 * D.hh}" rx="${D.hh * 0.12}"></rect><text x="${z.x}" y="${z.y}" style="font-size:${fs}px">${z.n}</text>`;
    svg.appendChild(g);
  }
  svg.appendChild(gl);
  const tr = document.createElementNS(NS, 'path'); tr.setAttribute('id', 'traco'); tr.setAttribute('class', 'traco'); svg.appendChild(tr);
  pintar(); desenharLinhas(); ligarDesenho(svg);
}
function desenharLinhas() {
  const gl = $('#gLinhas'); if (!gl) return; const L = S.mesa.largura, A = S.mesa.altura;
  gl.innerHTML = M.linhas.map(l => `<line x1="${l.pontos[0] * L}" y1="${l.pontos[1] * A}" x2="${l.pontos[2] * L}" y2="${l.pontos[3] * A}" stroke="${l.cor}" stroke-width="0.008" stroke-linecap="round" opacity=".85"/>`).join('');
}
function pintar() {
  const rev = S.revelado, alvo = rev ? new Set(rev.tentativa.alvo) : null, marc = rev ? new Set(rev.tentativa.palpite) : new Set(marcados());
  const cor = Object.fromEntries(M.marc.map(x => [x.n, x.cor]));
  $$('#svgMesa .cartao').forEach(g => {
    const n = +g.dataset.n, rect = g.querySelector('rect'), tx = g.querySelector('text');
    let fill = M.cor.fundo, stroke = 'rgba(160,170,185,.55)', sw = 0.003, dash = '';
    if (rev) {
      const m = marc.has(n), a = alvo.has(n);
      if (m && a) { fill = '#a9d6bd'; stroke = '#e6f6ec'; sw = 0.006; } else if (a) { stroke = '#d9c9a0'; sw = 0.007; dash = '0.012 0.008'; } else if (m) { fill = '#c98e8e'; }
    } else if (marc.has(n)) { fill = cor[n] || M.cor.marc; stroke = '#e8eef5'; sw = 0.005; }
    if (M.destaque.has(n)) { fill = '#e6d49b'; stroke = '#fff3c4'; sw = 0.006; }
    rect.setAttribute('fill', fill); rect.setAttribute('stroke', stroke); rect.setAttribute('stroke-width', sw); if (dash) rect.setAttribute('stroke-dasharray', dash); else rect.removeAttribute('stroke-dasharray');
    tx.setAttribute('fill', corTexto(M.destaque.has(n) ? '#e6d49b' : fill));
    tx.style.fontWeight = '700';
  });
}
function atualizaMarcas() {
  pintar();
  const cm = $('#cM'); if (cm && !S.revelado) cm.textContent = M.marc.length;
  const bs = $('#bSelar'); if (bs && S.bloco) bs.disabled = M.marc.length !== S.bloco.m;
  const ni = $('#nSel'); if (ni && document.activeElement !== ni) ni.value = marcados().join(', ');
  const cn = $('#chNums'); if (cn && document.activeElement !== cn) cn.value = marcados().join(', ');
  const chip = $('#chipModo'); if (chip) chip.textContent = emTreino() && !S.revelado ? `· treino: marque ${S.bloco.m} (${M.marc.length} marcadas)` : `· ${M.marc.length} marcadas`;
}
function marcar(n) {
  const agora = Date.now(), dt = M.tClique ? (agora - M.tClique) / 1000 : 0; M.tClique = agora;
  const i = M.marc.findIndex(x => x.n === n);
  if (i >= 0) { M.marc.splice(i, 1); M.cliques.push({ acao: 'desmarcar', n, dt }); } else if (M.marc.length < noLimite()) { M.marc.push({ n, cor: M.cor.marc }); M.cliques.push({ acao: 'marcar', n, dt }); } else { toast(`Limite de ${noLimite()} dezenas. Tire uma antes.`, true); return false; }
  M.cliques = M.cliques.slice(-400); atualizaMarcas(); return true;
}
function pontoSvg(svg, ev) { const p = svg.createSVGPoint(); p.x = ev.clientX; p.y = ev.clientY; const q = p.matrixTransform(svg.getScreenCTM().inverse()); return { x: q.x, y: q.y }; }
function dezenaEm(p) {
  const D = S.mesa; let melhor = null, dm = 1e9;
  for (const z of D.dezenas) { const dx = Math.abs(z.x - p.x) / D.hw, dy = Math.abs(z.y - p.y) / D.hh; const d = Math.max(dx, dy); if (d < 1.05 && d < dm) { melhor = z.n; dm = d; } }
  return melhor;
}
function ligarDesenho(svg) {
  if (!svg) return;
  const trava = !!S.revelado || (S.bloco && !S.bloco.proxima && S.bloco.estado !== 'aberto');
  let down = false, pts = [], inicio = null, moveu = false, arrastou = false, aviso = false;
  svg.onpointerdown = e => { if (e.button) return; down = true; arrastou = false; pts = [pontoSvg(svg, e)]; inicio = dezenaEm(pts[0]); moveu = false; svg.setPointerCapture(e.pointerId); $('#traco').setAttribute('d', ''); };
  svg.onpointermove = e => {
    if (!down) return; const p = pontoSvg(svg, e), ult = pts[pts.length - 1];
    if (M.modoLinha) { $('#traco').setAttribute('d', `M${pts[0].x} ${pts[0].y}L${p.x} ${p.y}`); $('#traco').style.stroke = M.cor.linha; pts[1] = p; return; }
    if (Math.hypot(p.x - ult.x, p.y - ult.y) < 0.004) return; pts.push(p);
    if (Math.hypot(p.x - pts[0].x, p.y - pts[0].y) > 0.03) moveu = true;
    $('#traco').style.stroke = 'rgba(217,201,160,.6)'; $('#traco').setAttribute('d', 'M' + pts.map(q => q.x.toFixed(4) + ' ' + q.y.toFixed(4)).join('L'));
    if (moveu && !trava) {
      const passo = S.mesa.hw * 0.4, dist = Math.hypot(p.x - ult.x, p.y - ult.y), k = Math.max(1, Math.ceil(dist / passo)), cam = [];
      if (inicio && !arrastou) { cam.push(inicio); arrastou = true; }
      for (let i = 1; i <= k; i++) { const n = dezenaEm({ x: ult.x + (p.x - ult.x) * i / k, y: ult.y + (p.y - ult.y) * i / k }); if (n) cam.push(n); }
      for (const n of cam) { if (M.marc.some(x => x.n === n)) continue; if (M.marc.length < noLimite()) marcar(n); else if (!aviso) { aviso = true; toast(`Já são ${noLimite()} dezenas. Limpe ou clique numa marcada para tirar.`, true); setTimeout(() => aviso = false, 1800); break; } }
    }
  };
  svg.onpointerup = () => {
    if (!down) return; down = false;
    if (M.modoLinha) { if (pts[1] && Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y) > 0.02) { M.linhas.push({ pontos: [pts[0].x / S.mesa.largura, pts[0].y / S.mesa.altura, pts[1].x / S.mesa.largura, pts[1].y / S.mesa.altura].map(v => +v.toFixed(4)), cor: M.cor.linha }); M.linhas = M.linhas.slice(-60); desenharLinhas(); } $('#traco').setAttribute('d', ''); return; }
    if (!moveu && inicio && !trava) marcar(inicio);
    setTimeout(() => $('#traco') && $('#traco').setAttribute('d', ''), 450);
  };
}

/* ------------------------------------------------------------------ reproduzir os 10 últimos jogos (reais) */
const velTxt = v => (v < 0.3 ? v.toFixed(2) + 's (rápido: o brilho é suave, mas pode cansar a vista)' : v + 's');
/* miniatura de um formato: as 60 posições como pontinhos (o desenho vem do servidor) */
function miniSvg(k) {
  const m = (M.mini || {})[k]; if (!m) return '';
  const r = Math.min(m.hw, m.hh) * 0.8;
  return `<svg viewBox="0 0 1.6 1" aria-hidden="true">${m.pontos.map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="${r}"/>`).join('')}</svg>`;
}
/* acende um jogo (as 6 dezenas juntas) por um instante, sem número nem texto: só a matriz pisca */
const espera = ms => new Promise(r => setTimeout(r, ms));
async function acender(dezenas, ms) { M.destaque = new Set(dezenas); pintar(); await espera(ms); M.destaque.clear(); pintar(); }
async function reproduzir() {
  if (M.anim) { M.anim.parar = true; return; }
  const ref = await jogosParaAcender();
  const a = { parar: false }; M.anim = a; $('#bPlay').textContent = '■ Parar';
  try {
    for (let g = 0; g < ref.length && !a.parar; g++) {
      $('#playTxt').textContent = '●'.repeat(g + 1) + '○'.repeat(ref.length - g - 1);
      await acender(ref[g].dezenas, Math.max(40, (M.vel || 0.8) * 1000)); await espera(Math.max(30, (M.vel || 0.8) * 400));
    }
  } finally { M.destaque.clear(); M.anim = null; if ($('#bPlay')) { $('#bPlay').textContent = '▶ Reproduzir'; $('#playTxt').textContent = ''; } pintar(); }
}

async function jogosParaAcender() {
  return S.bloco && S.bloco.referencia && S.bloco.modo === 'passado' ? S.bloco.referencia.map(j => ({ dezenas: j.dezenas })).reverse()
    : (await api('ultimos', { n: 10 })).jogos.slice().reverse().map(j => ({ dezenas: j.dezenas }));
}
/* ------------------------------------------------------------------ painel lateral */
async function renderLado() {
  const el = $('#ladoCorpo'); if (!el) return;
  ({ treino: ladoTreino, tecnica: ladoTecnica, chute: ladoChute, jogos: ladoJogos }[M.lado])(el);
}
function analisarNumeros(txt) { const out = []; for (const p of String(txt).split(/[,\s;]+/)) { const n = parseInt(p, 10); if (n >= 1 && n <= 60 && !out.includes(n)) out.push(n); } return out; }
function aplicarNumeros(txt) {
  const novos = analisarNumeros(txt).slice(0, noLimite()), ant = marcados();
  if (novos.join() === ant.join()) return;
  for (const n of ant) if (!novos.includes(n)) M.cliques.push({ acao: 'desmarcar', n, dt: 0 });
  for (const n of novos) if (!ant.includes(n)) M.cliques.push({ acao: 'marcar', n, dt: 0 });
  M.marc = novos.map(n => ({ n, cor: (M.marc.find(x => x.n === n) || {}).cor || M.cor.marc })); atualizaMarcas();
}
function ladoTreino(el) {
  const B = S.bloco, I = S.inicio, t = tentAtual(), rev = S.revelado, fim = B && !t && !rev && B.estado === 'aberto' || (B && B.estado === 'completo_aguardando_cansaco' && !rev);
  if (!B) { el.innerHTML = `<h3>Treino selado</h3><p class="sub">Nenhum bloco aberto. No treino, o programa tranca um jogo antes e compara com o que você marcar, contra o acaso.</p><button class="btn" id="bIr">Começar um bloco</button>`; $('#bIr').onclick = () => irPara('inicio'); return; }
  const refs = (B.referencia || []).length ? `<div class="pisca">${(B.referencia || []).map((j, i) => `<button type="button" class="btn s peq" data-pj="${j.dezenas.join(',')}" title="Acender este jogo na matriz">${i + 1}</button>`).join('')}</div><p class="sub">Toque num número para ele piscar na matriz.</p>` : '';
  el.innerHTML = `<div class="linha entre"><h3>Jogo ${rev ? rev.n : (t ? t.n : B.tamanho)} de ${B.tamanho}</h3><span class="chip">${esc(labText(B.modo_nome))}</span></div>
    ${t && !rev ? `<p class="sub">Alvo trancado. Impressão: <span class="impressao">${esc(t.impressao)}</span></p>` : ''}
    <div class="linha"><span class="contador-m numero" id="cM">${rev ? rev.tentativa.palpite.length : M.marc.length}</span><span class="sub">de ${B.m} dezenas marcadas</span></div>
    ${t && !rev ? `<label class="rot">Confiança (1 a 5)</label><select id="sConf">${[1, 2, 3, 4, 5].map(n => `<option ${n === 3 ? 'selected' : ''}>${n}</option>`).join('')}</select><label class="rot">Anotação (opcional)</label><input id="sNota" maxlength="300">
      <div class="linha"><button class="btn" id="bSelar" disabled>Selar e revelar</button><button class="btn s" id="bPausa">Pausar</button></div><p class="aviso">Depois de selar não dá para trocar.</p>` : ''}
    ${rev ? painelRevelado(rev, B) : ''}
    ${fim ? `<h3>Bloco completo</h3><p>Como você está agora?</p><select id="sCansFim">${I.cansaco.map(c => `<option value="${esc(c)}">${esc(labText(c))}</option>`).join('')}</select><button class="btn grande" id="bFechar">Fechar o bloco e ver o resultado</button>` : ''}
    <details><summary>Fechar agora, incompleto</summary><select id="sCansFim2">${I.cansaco.map(c => `<option value="${esc(c)}">${esc(labText(c))}</option>`).join('')}</select><button class="btn s" id="bFecharInc">Fechar como incompleto</button></details>
    <h3 style="margin-top:1rem">${B.modo === 'passado' ? 'Os 10 jogos antes do escondido' : 'Os 10 últimos jogos reais'}</h3><div>${refs || '<p class="sub">—</p>'}</div>
    <p class="aviso">Placar até aqui: <b class="numero">${B.acertos_total}</b> acertos em ${B.feitas} jogos; o acaso daria cerca de <b class="numero">${num(B.esperado_ate_aqui)}</b>.</p>`;
  $$('#ladoCorpo [data-pj]').forEach(b => b.onclick = () => acender(b.dataset.pj.split(',').map(Number), 900));
  if ($('#bSelar')) { $('#bSelar').onclick = tentar(selar); $('#bSelar').disabled = M.marc.length !== B.m; $('#bPausa').onclick = e => { if (S.pausaIni) { S.pausas += (Date.now() - S.pausaIni) / 1000; S.pausaIni = null; e.target.textContent = 'Pausar'; } else { S.pausaIni = Date.now(); e.target.textContent = 'Continuar'; } }; }
  if ($('#bProxima')) $('#bProxima').onclick = tentar(async () => { S.revelado = null; M.marc = []; M.cliques = []; M.tClique = null; await carregarInicio(); marcarTempo(); renderMesa(); });
  if ($('#bFechar')) $('#bFechar').onclick = tentar(() => fecharBloco($('#sCansFim').value));
  if ($('#bFecharInc')) $('#bFecharInc').onclick = tentar(() => fecharBloco($('#sCansFim2').value));
}
function painelRevelado(r, B) {
  const ac = r.tentativa.acertos, esp = B.acaso_jogo;
  return `<div class="revelado ${ac >= esp ? '' : 'mal'}"><b>${ac} acerto${ac === 1 ? '' : 's'}</b> neste jogo. O acaso daria cerca de ${num(esp)} marcando ${B.m} de 60.
    <div class="cx"><span class="sub">Saiu:</span>${r.tentativa.alvo.map(d => `<span class="j">${pad2(d)}</span>`).join('')}</div>
    ${r.tentativa.concurso ? `<p class="sub">Era o concurso ${r.tentativa.concurso}.</p>` : ''}<p class="sub">Um jogo só não diz nada: o que conta é o bloco inteiro, contra a faixa do acaso.</p></div>
    <button class="btn grande" id="bProxima">${B.proxima ? 'Próximo jogo' : 'Continuar'}</button>`;
}
async function selar() {
  const t = tentAtual(); if (!t) return;
  if (S.pausaIni) { S.pausas += (Date.now() - S.pausaIni) / 1000; S.pausaIni = null; }
  const total = (Date.now() - S.t0) / 1000;
  const r = await api('selar', { dados: { n: t.n, palpite: marcados().sort((a, b) => a - b), confianca: +$('#sConf').value, nota: $('#sNota').value, tempo_s: Math.max(0, total - S.pausas), pausas_s: S.pausas, formato: S.formato, ordem: S.ordem } });
  S.revelado = { n: t.n, tentativa: r.tentativa }; S.bloco = r.bloco; renderMesa();
}
async function fecharBloco(cans) {
  const r = await api('fechar', { cansaco: cans });
  await carregarInicio(); S.revelado = null; M.marc = []; M.cliques = []; S.precisao = null; S.detalhe = r; irPara('blocos');
}

function ladoTecnica(el) {
  el.innerHTML = `<h3>Detalhes da Técnica</h3>
    <label class="rot">Números selecionados</label><input id="nSel" placeholder="ex.: 1, 10, 20, 30, 40, 50 (pode colar)" value="${marcados().join(', ')}">
    <label class="rot">Nome da técnica</label><input id="tNome" maxlength="80">
    <div class="linha"><div style="flex:1"><label class="rot">Data alvo</label><input id="tAlvo" type="date"></div><div style="flex:1"><label class="rot">Data feito</label><input id="tFeito" type="date" value="${new Date().toISOString().slice(0, 10)}"></div></div>
    <label class="rot">Descrição da técnica</label><textarea id="tDesc" rows="3" maxlength="1000"></textarea>
    <button class="btn" id="bSalvarT">Salvar números</button>
    <p class="aviso">A técnica é só diário: não entra na medida. Guarda os números, as cores, as linhas, o formato, a ordem e o tempo entre os cliques.</p>
    <h3>Lista de técnicas</h3><div id="listaT"><p class="sub">carregando…</p></div>`;
  const n = $('#nSel'); n.onchange = n.onblur = () => aplicarNumeros(n.value); n.onkeydown = e => { if (e.key === 'Enter') aplicarNumeros(n.value); }; n.onpaste = () => setTimeout(() => aplicarNumeros(n.value), 50);
  $('#bSalvarT').onclick = tentar(async () => {
    aplicarNumeros(n.value);
    await api('tecnica_salvar', { dados: { nome: $('#tNome').value, numeros: marcados(), formato: S.formato, ordem: S.ordem, cor_marcacao: M.cor.marc, cor_matriz: M.cor.fundo, tamanho_numeros: M.tam, cliques: M.cliques, linhas: M.linhas, data_alvo: $('#tAlvo').value, data_feito: $('#tFeito').value, descricao: $('#tDesc').value } });
    toast('Técnica salva.'); listarTecnicas();
  });
  listarTecnicas();
}
const listarTecnicas = tentar(async () => {
  const r = await api('tecnicas'); const el = $('#listaT'); if (!el) return; M.tecnicas = r.tecnicas;
  el.innerHTML = r.tecnicas.length ? r.tecnicas.map(t => `<div class="item" data-id="${esc(t.id)}"><b>${esc(t.nome)}</b> <span class="sub">${esc(t.criado.slice(0, 16))}</span><div class="sub numero">${t.numeros.map(pad2).join(' ')}</div><button class="btn s peq" data-ab="${esc(t.id)}">Abrir na matriz</button><button class="btn s peq" data-ar="${esc(t.id)}">Arquivar</button></div>`).join('') : '<p class="sub">Nenhuma técnica salva.</p>';
  $$('#listaT [data-ab]').forEach(b => b.onclick = tentar(async () => {
    const t = (await api('tecnica_ver', { id: b.dataset.ab })).tecnica; S.formato = t.formato; S.ordem = t.ordem; M.cor.marc = t.cor_marcacao; M.cor.fundo = t.cor_matriz; M.tam = t.tamanho_numeros;
    M.marc = t.numeros.map(n => ({ n, cor: t.cor_marcacao })); M.cliques = t.cliques; M.linhas = t.linhas; M.ladoEscolhido = true; await renderMesa();
  }));
  $$('#listaT [data-ar]').forEach(b => b.onclick = tentar(async () => { await api('tecnica_arquivar', { id: b.dataset.ar }); listarTecnicas(); }));
});

function ladoChute(el) {
  const I = S.inicio;
  el.innerHTML = `<h3>Meus chutes</h3>
    <p class="sub">Chute para um concurso que <b>ainda não saiu</b>. Depois de selado não edita nem apaga; quando o resultado entra, o programa só confere e mostra, ao lado do que o acaso daria.</p>
    <label class="rot">Concurso alvo</label><input id="chAlvo" type="number" value="${I.proximo_concurso}" min="${I.proximo_concurso}">
    <label class="rot">Chute (de 6 a 30 dezenas; marque na matriz ou digite)</label><input id="chNums" value="${marcados().join(', ')}" placeholder="ex.: 1, 10, 20, 30, 40, 50">
    <div class="linha"><div style="flex:1"><label class="rot">Como você está</label><select id="chCans">${I.cansaco.map(c => `<option value="${esc(c)}" ${c === 'normal' ? 'selected' : ''}>${esc(labText(c))}</option>`).join('')}</select></div>
    <div style="flex:1"><label class="rot">Estresse (1 a 5)</label><select id="chEst"><option value="0">não informar</option>${[1, 2, 3, 4, 5].map(n => `<option>${n}</option>`).join('')}</select></div></div>
    <label class="rot">Nome da técnica / anotação</label><input id="chNota" maxlength="300">
    <button class="btn" id="bChute">Selar chute</button><p class="aviso" id="chAcaso"></p>
    <details><summary>Resultado novo (colar ou atualizar)</summary>
      <div class="linha"><input id="rcConc" type="number" placeholder="concurso" style="width:7rem"><input id="rcDez" placeholder="6 dezenas" style="flex:1"><button class="btn s peq" id="bColar">Colar resultado</button></div>
      <button class="btn s peq" id="bFonte">Atualizar da fonte (MCR)</button><p class="sub">Último concurso conhecido: ${I.dados.ultimo}.</p></details>
    <h3>Chutes</h3><div id="listaC"><p class="sub">carregando…</p></div>`;
  const nums = $('#chNums'), acaso = () => { const m = analisarNumeros(nums.value).length; $('#chAcaso').textContent = m >= 6 ? `Com ${m} dezenas, o acaso dá ${num(m / 10)} acerto por chute; acertar ao menos 1 só por sorte: ${pct(1 - hiper0(m))}.` : 'Marque pelo menos 6 dezenas.'; };
  nums.onchange = nums.onblur = () => { aplicarNumeros(nums.value); acaso(); }; nums.oninput = acaso; acaso();
  $('#bChute').onclick = tentar(async () => {
    aplicarNumeros(nums.value);
    const r = await api('chute_selar', { dados: { concurso_alvo: +$('#chAlvo').value, numeros: marcados(), formato: S.formato, ordem: S.ordem, cansaco: $('#chCans').value, estresse: +$('#chEst').value, nota: $('#chNota').value, nome_tecnica: $('#chNota').value.slice(0, 80) } });
    toast(`Chute selado para o concurso ${r.concurso_alvo}. Impressão ${r.impressao}.`); listarChutes();
  });
  $('#bColar').onclick = tentar(async () => { const r = await api('resultado_colar', { concurso: +$('#rcConc').value, dezenas: analisarNumeros($('#rcDez').value) }); await carregarInicio(); toast(`Resultado do concurso ${r.concurso} guardado. Chutes conferidos: ${r.conferidos.length}.`); renderLado(); });
  $('#bFonte').onclick = tentar(async () => { const r = await api('atualizar_fonte'); await carregarInicio(); toast(r.novos ? `${r.novos} concurso(s) novo(s). Chutes conferidos: ${r.conferidos.length}.` : 'A fonte não tem concurso novo.'); renderLado(); });
  listarChutes();
}
function hiper0(m) { let q = 1; for (let i = 0; i < 6; i++) q *= (60 - m - i) / (60 - i); return Math.max(0, q); }  // chance de 0 acertos marcando m
const listarChutes = tentar(async () => {
  const r = await api('chutes'); const el = $('#listaC'); if (!el) return; M.chutes = r.chutes;
  if (r.conferidos.length) toast(`${r.conferidos.length} chute(s) conferido(s) agora.`);
  el.innerHTML = r.chutes.length ? r.chutes.map(c => `<div class="item"><b>Concurso ${c.concurso_alvo}</b> <span class="chip ${c.estado === 'conferido' ? 'ac' : ''}">${c.estado === 'conferido' ? 'conferido' : 'aguardando'}</span>
    <div class="sub numero">${c.numeros.map(pad2).join(' ')} <span class="chip">${c.m} dezenas</span></div>
    ${c.estado === 'conferido' ? `<div><b>${c.acertos}</b> acerto${c.acertos === 1 ? '' : 's'} (o acaso daria ${num(c.esperado)}). Saiu: <span class="numero">${(c.resultado || []).map(pad2).join(' ')}</span></div>` : `<div class="sub">Impressão ${esc(c.impressao)}</div>`}
    <button class="btn s peq" data-arq="${esc(c.id)}">Arquivar</button></div>`).join('') : '<p class="sub">Nenhum chute selado ainda.</p>';
  $$('#listaC [data-arq]').forEach(b => b.onclick = tentar(async () => { await api('chute_arquivar', { id: b.dataset.arq }); listarChutes(); }));
});

async function ladoJogos(el) {
  const j = await api('ultimos', { n: 10 });
  el.innerHTML = `<h3>Últimos jogos reais</h3><p class="sub">Toque num número para o jogo piscar na matriz (não entra na sua marcação). O primeiro é o mais recente.</p>
    <div class="pisca">${j.jogos.map((x, i) => `<button type="button" class="btn s peq jg" data-d="${x.dezenas.join(',')}" title="Acender este jogo">${i + 1}</button>`).join('')}</div>
    <div class="linha"><button class="btn s" id="bTodos">Acender os 10, um depois do outro</button></div>`;
  $$('#ladoCorpo .jg').forEach(d => d.onclick = () => acender(d.dataset.d.split(',').map(Number), 900));
  $('#bTodos').onclick = tentar(reproduzir);
}
