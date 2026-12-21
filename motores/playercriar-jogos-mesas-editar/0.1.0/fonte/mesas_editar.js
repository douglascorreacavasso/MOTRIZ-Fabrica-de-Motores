// PLAYER · mesas de construção: Pixel, 2D, Pontuação e barras, Laboratório de movimento (Claude, 02/12/2026).
'use strict';
(function () {
  const { h, $, $$, toast } = App;

  // ================================================================== robô de teste (fase dá para terminar?)
  function caminhoTopo(g, T, ini, alvoCh) {
    const W = g.w, H = g.h, sx = Math.floor((ini.x + T / 2) / T), sy = Math.floor((ini.y + T / 2) / T);
    const prev = new Map(), fila = [[sx, sy]]; prev.set(sx + ',' + sy, null); let fim = null;
    const livre = (x, y) => x >= 0 && y >= 0 && x < W && y < H && !'#BW'.includes(g.l[y][x]);
    while (fila.length) { const [x, y] = fila.shift(); if (g.l[y][x] === alvoCh) { fim = [x, y]; break; } for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const k = (x + dx) + ',' + (y + dy); if (!prev.has(k) && (livre(x + dx, y + dy) || g.l[y + dy] && g.l[y + dy][x + dx] === 'D')) { prev.set(k, [x, y]); fila.push([x + dx, y + dy]); } } }
    if (!fim) return null; const cam = []; let c = fim; while (c) { cam.unshift(c); c = prev.get(c[0] + ',' + c[1]); } return cam;
  }
  function roboPara(jogoRef) {
    let alvo = null, cam = null, i = 0, preso = 0, ultX = 0;
    return (t, st, api) => {
      const P = api.projeto, T = api.tile, j = st.j, g = api.grade;
      if (P.genero === 'aventura' || P.genero === 'labirinto') {
        if (!cam) { const temChave = g.l.some(l => l.includes('D')) && g.l.some(l => l.includes('C')); cam = (temChave && caminhoTopo(g, T, j, 'C')) || caminhoTopo(g, T, j, 'F') || []; i = 0; alvo = cam.length && g.l[cam[cam.length - 1][1]][cam[cam.length - 1][0]]; }
        if (alvo === 'C' && st.chaves > 0 && i >= cam.length - 1) { cam = caminhoTopo(g, T, j, 'F') || []; i = 0; alvo = 'F'; }
        const p = cam[Math.min(i, cam.length - 1)]; if (!p) return {};
        const cx = p[0] * T + T / 2, cy = p[1] * T + T / 2, mx = j.x + j.w / 2, my = j.y + j.h / 2;
        if (Math.abs(cx - mx) < 3 && Math.abs(cy - my) < 3) i++;
        return { dir: cx - mx > 2, esq: cx - mx < -2, baixo: cy - my > 2, cima: cy - my < -2 };
      }
      if (P.genero === 'nave') { const perto = st.inimigos.find(e => e.vivo && e.x > j.x && e.x - j.x < 260); return { acao: true, cima: perto ? perto.y < j.y - 4 : j.y > g.h * T / 2 + 10, baixo: perto ? perto.y > j.y + 4 : j.y < g.h * T / 2 - 10, dir: false }; }
      // plataforma / corredor: anda para a direita e pula quando precisa
      const frente = Math.floor((j.x + j.w + 6) / T), pe = Math.floor((j.y + j.h + 2) / T), meio = Math.floor((j.y + j.h / 2) / T);
      const L = (x, y) => (g.l[y] && g.l[y][x]) || '.';
      const parede = '#BD'.includes(L(frente, meio)) || '#BD'.includes(L(frente, meio - 1));
      const buraco = !'#B=D'.includes(L(frente, pe)) && !'#B=D'.includes(L(frente + 1, pe)) || L(frente, pe - 1) === '^' || L(frente + 1, pe - 1) === '^';
      const bicho = st.inimigos.some(e => e.vivo && e.x > j.x && e.x - j.x < T * 2.2 && Math.abs(e.y - j.y) < T);
      if (Math.abs(j.x - ultX) < 0.5) preso += 1 / 60; else preso = 0; ultX = j.x;
      const pular = j.chao && (parede || buraco || bicho || preso > 0.3);
      return { dir: true, pulo: pular || (!j.chao && j.vy < 0) };
    };
  }
  function provarFase(p, segundos) {
    const proj = App.clonar(p); const jogo = Motor.criar(null, proj, { headless: true, semSom: true, robo: null });
    const robo = roboPara(); const op = jogo; let fim = null;
    jogo.iniciar = jogo.iniciar; // nada
    const st = jogo.estado; jogo.disparar('comecar');
    const lim = (segundos || 120) * 60;
    for (let k = 0; k < lim && !st.fim; k++) { Object.assign(jogo.entrada, robo(st.t, st, jogo)); jogo.passo(); }
    fim = st.fim;
    return { ok: !!(fim && fim.venceu), motivo: fim ? fim.motivo : 'o tempo de teste acabou antes do fim', t: st.t, pontos: st.pontos, registro: st.registro.slice(-30) };
  }
  App.provarFase = provarFase; App.roboPara = roboPara;

  // ================================================================== MESA PIXEL
  let px = null;
  App.mesa('pixel', {
    nome: 'Mesa Pixel', icone: '🟪', grupo: 'Construir', dica: 'Desenhe bonecos, inimigos, itens e blocos em pixel, quadro a quadro, com prévia animada.', precisaProjeto: true,
    montar(box) {
      box.append(h('div', { class: 'cab' }, h('h2', {}, 'Mesa Pixel'), h('p', { class: 'fraco' }, 'Desenhe quadro a quadro. Use a casca (o quadro anterior clarinho) para animar. “Usar no jogo” troca o desenho do herói, do inimigo ou de um bloco.')),
        h('div', { class: 'tres' },
          h('div', { class: 'cartao ferramentas', id: 'px-ferr' },
            ...[['lapis', '✏️ Lápis', 'Pinta um pixel com a cor escolhida.'], ['borracha', '🧽 Borracha', 'Apaga o pixel (fica transparente).'], ['balde', '🪣 Balde', 'Pinta a área de mesma cor.'], ['conta', '💧 Conta-gotas', 'Pega a cor de um pixel.'], ['linha', '📏 Linha', 'Arraste para traçar uma linha reta.'], ['ret', '▭ Retângulo', 'Arraste para um retângulo cheio.'], ['espelho', '🪞 Espelho', 'Lápis que pinta dos dois lados ao mesmo tempo.']]
              .map(([id, r, d], i) => h('button', { class: 'bt ferr' + (i === 0 ? ' on' : ''), 'data-f': id, id: 'px-f-' + id, dica: r.replace(/^\S+ /, '') + '|' + d, onclick: e => { px.ferr = id; $$('#px-ferr .ferr').forEach(b => b.classList.toggle('on', b === e.currentTarget)); } }, r)),
            h('label', {}, 'Cor ', h('input', { type: 'color', id: 'px-cor', value: '#e8b07a', dica: 'Cor|Cor do lápis, balde e retângulo.' })),
            h('div', { class: 'paleta', id: 'px-paleta' }, ...['#2b2135', '#f1efe9', '#e8b07a', '#b07a4f', '#e79a9a', '#efcb68', '#a7d39a', '#9fc5e8', '#b9a2e0', '#86cdae', '#6a6470', '#d9e4ef'].map(c => h('button', { class: 'pcor', style: { background: c }, dica: 'Cor ' + c + '|Escolher esta cor.', onclick: () => { $('#px-cor').value = c; } }))),
            h('label', {}, 'Tamanho ', h('select', { id: 'px-tam', dica: 'Tamanho|Pixels por lado do quadro. Mudar limpa os quadros.', onchange: e => novoDesenho(+e.target.value) }, ...[16, 24, 32, 48, 64].map(n => h('option', { value: n, selected: n === App.config.pixelTamanho ? true : null }, n + ' × ' + n)))),
            h('label', { class: 'chk' }, h('input', { type: 'checkbox', id: 'px-casca', checked: App.config.pixelCasca ? true : null, onchange: desenharPx, dica: 'Casca|Mostra o quadro anterior clarinho por baixo.' }), ' casca do quadro anterior'),
            h('label', { class: 'chk' }, h('input', { type: 'checkbox', id: 'px-grade', checked: App.config.pixelGrade ? true : null, onchange: desenharPx, dica: 'Grade|Linhas entre os pixels.' }), ' grade'),
            h('div', { class: 'linha' }, h('button', { class: 'bt', id: 'px-desfazer', dica: 'Desfazer|Ctrl+Z', onclick: () => desfazerPx() }, '↶'), h('button', { class: 'bt', id: 'px-refazer', dica: 'Refazer|Ctrl+Y', onclick: () => refazerPx() }, '↷'),
              h('button', { class: 'bt', id: 'px-espelhar', dica: 'Virar|Espelha o quadro na horizontal.', onclick: () => { guardarPx(); const q = qAtual(); for (let y = 0; y < px.n; y++) q.splice(y * px.n, px.n, ...q.slice(y * px.n, (y + 1) * px.n).reverse()); desenharPx(); } }, '⇋'),
              h('button', { class: 'bt', id: 'px-limpar', dica: 'Limpar quadro|Apaga o quadro atual.', onclick: () => { guardarPx(); px.quadros[px.q] = Array(px.n * px.n).fill(null); desenharPx(); } }, '🗑'))),
          h('div', { class: 'cartao centro' }, h('canvas', { id: 'px-canvas', width: 512, height: 512, class: 'quadro xadrez', dica: 'Prancheta de pixels|Clique e arraste para desenhar.' }),
            h('div', { class: 'linha', id: 'px-quadros' })),
          h('div', { class: 'cartao' }, h('h4', {}, 'Prévia'), h('canvas', { id: 'px-previa', width: 128, height: 128, class: 'xadrez', dica: 'Prévia|O desenho animado no tamanho de verdade (ampliado).' }),
            h('label', {}, 'Quadros por segundo ', h('input', { type: 'range', min: 1, max: 16, value: 6, id: 'px-fps' })),
            h('label', {}, 'Usar como ', h('select', { id: 'px-uso', dica: 'Destino|Qual peça do jogo este desenho substitui.' }, ...[['jogador:parado', 'Herói parado'], ['jogador:andar', 'Herói andando'], ['jogador:pulo', 'Herói pulando'], ['jogador:agachar', 'Herói agachado'], ['inimigo:andar', 'Inimigo'], ['tile:#', 'Bloco do chão (só cor)'], ['tile:o', 'Moeda (só cor)']].map(([v, r]) => h('option', { value: v }, r)))),
            h('button', { class: 'bt forte', id: 'px-usar', dica: 'Usar no jogo|Coloca este desenho no jogo aberto.', onclick: usarPx }, 'Usar no jogo'),
            h('button', { class: 'bt', id: 'px-gif', dica: 'Salvar GIF|Grava a animação como GIF na pasta SAIDA.', onclick: gifPx }, '💾 GIF'),
            h('button', { class: 'bt', id: 'px-bau', dica: 'Guardar no baú|Guarda o desenho como item “Visual” no baú.', onclick: () => App.Bau.adicionar({ tipo: 'Visual', nome: 'Desenho pixel ' + px.n + 'px', descricao: px.quadros.length + ' quadros', dados: { pixel: px.quadros.map(q => quadroUrl(q)) } }) }, '🧰 Baú'),
            h('label', { class: 'bt', dica: 'Importar imagem|Abre uma imagem e já pixeliza neste tamanho.' }, '📂 Importar imagem', h('input', { type: 'file', accept: 'image/*', hidden: true, id: 'px-importar', onchange: importarPx })))));
      const cv = $('#px-canvas'); let des = false, ini = null;
      const cel = e => { const r = cv.getBoundingClientRect(); return [Math.floor((e.clientX - r.left) / r.width * px.n), Math.floor((e.clientY - r.top) / r.height * px.n)]; };
      cv.addEventListener('pointerdown', e => { des = true; guardarPx(); ini = cel(e); aplicar(ini, ini, true); cv.setPointerCapture(e.pointerId); });
      cv.addEventListener('pointermove', e => { if (des && ['lapis', 'borracha', 'espelho'].includes(px.ferr)) { const c = cel(e); aplicar(c, c, false); } });
      cv.addEventListener('pointerup', e => { if (des && ['linha', 'ret'].includes(px.ferr)) aplicar(ini, cel(e), true); des = false; });
      box.addEventListener('keydown', e => { if (e.ctrlKey && e.key === 'z') desfazerPx(); if (e.ctrlKey && e.key === 'y') refazerPx(); });
      novoDesenho(App.config.pixelTamanho || 32);
      setInterval(animarPrevia, 60);
    },
  });
  function novoDesenho(n) { px = Object.assign(px || {}, { n, quadros: [Array(n * n).fill(null)], q: 0, ferr: (px && px.ferr) || 'lapis', hist: App.Historico(), t0: performance.now() }); desenharQuadros(); desenharPx(); }
  const qAtual = () => px.quadros[px.q];
  function guardarPx() { px.hist.guardar({ quadros: px.quadros, q: px.q }); }
  function desfazerPx() { const v = px.hist.desfazer({ quadros: px.quadros, q: px.q }); if (v) { px.quadros = v.quadros; px.q = Math.min(v.q, v.quadros.length - 1); desenharQuadros(); desenharPx(); } }
  function refazerPx() { const v = px.hist.refazer({ quadros: px.quadros, q: px.q }); if (v) { px.quadros = v.quadros; px.q = v.q; desenharQuadros(); desenharPx(); } }
  function aplicar(a, b, primeiro) {
    const n = px.n, q = qAtual(), cor = $('#px-cor').value, ok = (x, y) => x >= 0 && y >= 0 && x < n && y < n;
    const por = (x, y, c) => { if (ok(x, y)) q[y * n + x] = c; };
    const [x, y] = b;
    if (px.ferr === 'lapis') por(x, y, cor);
    else if (px.ferr === 'espelho') { por(x, y, cor); por(n - 1 - x, y, cor); }
    else if (px.ferr === 'borracha') por(x, y, null);
    else if (px.ferr === 'conta' && ok(x, y)) { if (q[y * n + x]) $('#px-cor').value = q[y * n + x]; }
    else if (px.ferr === 'balde' && ok(x, y)) { const alvo = q[y * n + x]; if (alvo === cor) return; const f = [[x, y]]; while (f.length) { const [i, j] = f.pop(); if (!ok(i, j) || q[j * n + i] !== alvo) continue; q[j * n + i] = cor; f.push([i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]); } }
    else if (px.ferr === 'linha' && primeiro) { const [x0, y0] = a; const k = Math.max(Math.abs(x - x0), Math.abs(y - y0), 1); for (let s = 0; s <= k; s++) por(Math.round(x0 + (x - x0) * s / k), Math.round(y0 + (y - y0) * s / k), cor); }
    else if (px.ferr === 'ret' && primeiro) { const [x0, y0] = a; for (let j = Math.min(y0, y); j <= Math.max(y0, y); j++) for (let i = Math.min(x0, x); i <= Math.max(x0, x); i++) por(i, j, cor); }
    desenharPx();
  }
  function desenharPx() {
    const cv = $('#px-canvas'); if (!cv || !px) return; const cx = cv.getContext('2d'), n = px.n, c = cv.width / n;
    cx.clearRect(0, 0, cv.width, cv.height);
    if ($('#px-casca').checked && px.q > 0) { cx.globalAlpha = 0.25; desenharQ(cx, px.quadros[px.q - 1], c); cx.globalAlpha = 1; }
    desenharQ(cx, qAtual(), c);
    if ($('#px-grade').checked) { cx.strokeStyle = 'rgba(120,170,230,.18)'; cx.lineWidth = 1; for (let i = 0; i <= n; i++) { cx.beginPath(); cx.moveTo(i * c + .5, 0); cx.lineTo(i * c + .5, cv.height); cx.moveTo(0, i * c + .5); cx.lineTo(cv.width, i * c + .5); cx.stroke(); } }
    desenharQuadros(true);
  }
  function desenharQ(cx, q, c) { for (let i = 0; i < q.length; i++) if (q[i]) { cx.fillStyle = q[i]; cx.fillRect((i % px.n) * c, Math.floor(i / px.n) * c, c, c); } }
  function quadroCanvas(q) { const cv = Img.novo(px.n, px.n), cx = cv.getContext('2d'); desenharQ(cx, q, 1); return cv; }
  const quadroUrl = q => quadroCanvas(q).toDataURL();
  function desenharQuadros(soMini) {
    const box = $('#px-quadros'); if (!box) return;
    if (soMini) { $$('#px-quadros canvas').forEach((c, i) => { const cx = c.getContext('2d'); cx.clearRect(0, 0, c.width, c.height); cx.imageSmoothingEnabled = false; if (px.quadros[i]) cx.drawImage(quadroCanvas(px.quadros[i]), 0, 0, c.width, c.height); }); return; }
    box.innerHTML = '';
    px.quadros.forEach((q, i) => box.append(h('canvas', { width: 48, height: 48, class: 'mini-q xadrez' + (i === px.q ? ' on' : ''), dica: 'Quadro ' + (i + 1) + '|Clique para editar este quadro.', onclick: () => { px.q = i; desenharQuadros(); desenharPx(); } })));
    box.append(h('button', { class: 'bt', id: 'px-novo-q', dica: 'Novo quadro|Cria um quadro copiando o atual.', onclick: () => { guardarPx(); px.quadros.splice(px.q + 1, 0, qAtual().slice()); px.q++; desenharQuadros(); desenharPx(); } }, '＋ quadro'),
      h('button', { class: 'bt', id: 'px-apaga-q', dica: 'Apagar quadro|Tira o quadro atual da animação.', onclick: () => { if (px.quadros.length < 2) return; guardarPx(); px.quadros.splice(px.q, 1); px.q = Math.max(0, px.q - 1); desenharQuadros(); desenharPx(); } }, '－ quadro'));
    desenharQuadros(true);
  }
  function animarPrevia() { const cv = $('#px-previa'); if (!cv || !px || $('#mesa-pixel').hidden) return; const i = Math.floor((performance.now() - px.t0) / 1000 * +$('#px-fps').value) % px.quadros.length; const cx = cv.getContext('2d'); cx.clearRect(0, 0, cv.width, cv.height); cx.imageSmoothingEnabled = false; cx.drawImage(quadroCanvas(px.quadros[i]), 0, 0, cv.width, cv.height); }
  async function importarPx(e) {
    const f = e.target.files[0]; if (!f) return;
    try { const c = await Img.carregar(f); const sem = Img.tirarFundo(Img.reduzir(c, 900), App.config.fundoTolerancia).canvas; const p = Img.pixelizar(sem, px.n, 12, false); guardarPx(); const q = Array(px.n * px.n).fill(null); const d = p.getContext('2d').getImageData(0, 0, p.width, p.height).data; const ox = Math.floor((px.n - p.width) / 2);
      for (let y = 0; y < p.height; y++) for (let x = 0; x < p.width; x++) { const i = (y * p.width + x) * 4; if (d[i + 3] > 0 && x + ox >= 0 && x + ox < px.n) q[y * px.n + x + ox] = '#' + [d[i], d[i + 1], d[i + 2]].map(v => v.toString(16).padStart(2, '0')).join(''); }
      px.quadros[px.q] = q; desenharPx(); toast('Imagem pixelizada no quadro ' + (px.q + 1) + '.'); } catch (er) { toast(er.message, 'erro'); }
    e.target.value = '';
  }
  function usarPx() {
    const p = App.garantirProjeto(); const [quem, pose] = $('#px-uso').value.split(':');
    if (quem === 'tile') { const cont = {}; for (const c of qAtual()) if (c) cont[c] = (cont[c] || 0) + 1; const cor = Object.entries(cont).sort((a, b) => b[1] - a[1])[0]; if (!cor) return toast('O quadro está vazio.', 'aviso'); p.cores = p.cores || {}; p.cores[pose] = cor[0]; }
    else { p.sprites = p.sprites || {}; p.sprites[quem] = p.sprites[quem] || { quadros: {} }; p.sprites[quem].quadros[pose] = px.quadros.map(quadroUrl); if (quem === 'jogador' && !p.sprites.jogador.quadros.parado) p.sprites.jogador.quadros.parado = [quadroUrl(px.quadros[0])]; }
    p.dimensao = p.dimensao === '3d' ? '3d' : 'pixel'; App.mudou(); toast('Desenho colocado no jogo. Aperte F5 para ver.');
  }
  async function gifPx() { const bytes = Img.paraGif(px.quadros.map(quadroCanvas), 1000 / +$('#px-fps').value, App.config.gifEscala); await App.salvarArquivo('gifs/pixel_' + Date.now() + '.gif', bytes); }

  // ================================================================== MESA 2D (editor de fases)
  const PECAS = [['#', 'Chão'], ['B', 'Tijolo'], ['=', 'Plataforma fina'], ['^', 'Espinho'], ['W', 'Água'], ['o', 'Moeda'], ['H', 'Coração'], ['C', 'Chave'], ['D', 'Porta'], ['E', 'Inimigo'], ['V', 'Voador'], ['P', 'Início'], ['F', 'Chegada'], ['.', 'Borracha']];
  let ed = null;
  App.mesa('m2d', {
    nome: 'Mesa 2D', icone: '🧱', grupo: 'Construir', dica: 'Monte as fases bloco a bloco, com várias fases, cores, física e teste do robô.', precisaProjeto: true,
    montar(box) {
      box.append(h('div', { class: 'cab' }, h('h2', {}, 'Mesa 2D'), h('p', { class: 'fraco' }, 'Escolha a peça e pinte na grade. Botão direito apaga. Arraste com o botão do meio (ou Espaço + arrastar) para andar pela fase.')),
        h('div', { class: 'linha', id: 'm2d-pecas' }, ...PECAS.map(([ch, nome], i) => h('button', { class: 'bt peca' + (i === 0 ? ' on' : ''), 'data-ch': ch, id: 'm2d-p-' + (ch === '.' ? 'borracha' : ch.charCodeAt(0)), dica: nome + '|Pintar ' + nome.toLowerCase() + ' na fase.', onclick: e => { ed.peca = ch; $$('#m2d-pecas .peca').forEach(b => b.classList.toggle('on', b === e.currentTarget)); } }, h('canvas', { width: 22, height: 22, class: 'ic-peca', 'data-ch': ch }), nome))),
        h('div', { class: 'linha' },
          h('select', { id: 'm2d-fase', dica: 'Fase|Qual fase você está editando.', onchange: e => { App.p.faseAtual = +e.target.value; carregarEd(); } }),
          h('button', { class: 'bt', id: 'm2d-nova-fase', dica: 'Nova fase|Cria uma fase nova gerada no tipo do jogo.', onclick: novaFase }, '＋ fase'),
          h('button', { class: 'bt', id: 'm2d-gerar', dica: 'Gerar de novo|Troca esta fase por uma nova gerada (dá para desfazer).', onclick: () => { guardarEd(); const f = fase(); f.mapa = Generos.gerarFase(App.p.genero === '3d' ? 'plataforma' : App.p.genero, { semente: Math.floor(Math.random() * 1e9) }); carregarEd(); App.mudou(); } }, '🎲 gerar'),
          h('button', { class: 'bt', id: 'm2d-ferr-ret', dica: 'Retângulo|Liga/desliga pintar por retângulo (arraste).', onclick: e => { ed.ret = !ed.ret; e.currentTarget.classList.toggle('on', ed.ret); } }, '▭ retângulo'),
          h('button', { class: 'bt', id: 'm2d-desfazer', dica: 'Desfazer|Ctrl+Z', onclick: () => { const v = ed.hist.desfazer(fase().mapa); if (v) { fase().mapa = v; carregarEd(); App.mudou(); } } }, '↶'),
          h('button', { class: 'bt', id: 'm2d-refazer', dica: 'Refazer|Ctrl+Y', onclick: () => { const v = ed.hist.refazer(fase().mapa); if (v) { fase().mapa = v; carregarEd(); App.mudou(); } } }, '↷'),
          h('label', {}, 'Largura ', h('input', { type: 'number', id: 'm2d-larg', min: 10, max: 600, dica: 'Largura|Quantos blocos de largura.', onchange: e => redimensionar(+e.target.value, null) })),
          h('label', {}, 'Altura ', h('input', { type: 'number', id: 'm2d-alt', min: 6, max: 120, dica: 'Altura|Quantos blocos de altura.', onchange: e => redimensionar(null, +e.target.value) })),
          h('label', {}, 'Tipo ', h('select', { id: 'm2d-genero', dica: 'Tipo de jogo|Muda como o jogo funciona (gravidade, visão de cima, nave).', onchange: e => { App.p.genero = e.target.value; App.mudou(); } }, ...['plataforma', 'corredor', 'aventura', 'labirinto', 'nave'].map(g => h('option', { value: g }, Generos.GENEROS[g].nome)))),
          h('label', {}, 'Céu ', h('input', { type: 'color', id: 'm2d-ceu', dica: 'Cor do céu|Cor de cima do fundo.', oninput: e => { fase().fundo = e.target.value; desenharEd(); App.mudou(); } }), h('input', { type: 'color', id: 'm2d-ceu2', dica: 'Cor de baixo|Cor de baixo do fundo.', oninput: e => { fase().fundo2 = e.target.value; desenharEd(); App.mudou(); } })),
          h('button', { class: 'bt', id: 'm2d-robo', dica: 'Robô de teste|Um robô joga a fase sozinho e diz se dá para terminar.', onclick: () => { const r = provarFase(App.p); $('#m2d-info').textContent = r.ok ? '✓ O robô terminou a fase em ' + r.t.toFixed(1) + ' s.' : '⚠ O robô não terminou: ' + r.motivo + '.'; } }, '🤖 robô testa'),
          h('button', { class: 'bt forte', id: 'm2d-testar', dica: 'Testar|Joga a fase agora (F5).', onclick: () => App.testar() }, '▶ Testar (F5)')),
        h('div', { class: 'quadro-rolagem', id: 'm2d-rolagem' }, h('canvas', { id: 'm2d-canvas', class: 'quadro', dica: 'Fase|Clique para pintar a peça escolhida; direito apaga.' })),
        h('div', { class: 'fraco', id: 'm2d-info' }, ''));
      $$('#m2d-pecas .ic-peca').forEach(c => { const cx = c.getContext('2d'); cx.fillStyle = '#26283b'; cx.fillRect(0, 0, 22, 22); if (c.dataset.ch !== '.') Motor.desenharLadrilho(cx, c.dataset.ch, 0, 0, 22, Motor.CORES_PADRAO, 0); if ('EVP'.includes(c.dataset.ch)) { cx.fillStyle = Motor.CORES_PADRAO[c.dataset.ch]; cx.beginPath(); cx.arc(11, 12, 8, 0, 7); cx.fill(); } });
      ed = { peca: '#', ret: false, hist: App.Historico() };
      const cv = $('#m2d-canvas'); let pint = false, ini = null, botao = 0;
      const cel = e => { const r = cv.getBoundingClientRect(), T = ed.T; return [Math.floor((e.clientX - r.left) / T), Math.floor((e.clientY - r.top) / T)]; };
      cv.addEventListener('contextmenu', e => e.preventDefault());
      cv.addEventListener('pointerdown', e => { if (e.button === 1) return; botao = e.button; pint = true; guardarEd(); ini = cel(e); if (!ed.ret) por(ini, botao === 2 ? '.' : ed.peca); cv.setPointerCapture(e.pointerId); });
      cv.addEventListener('pointermove', e => { const c = cel(e); $('#m2d-info').textContent = 'coluna ' + c[0] + ', linha ' + c[1]; if (pint && !ed.ret) por(c, botao === 2 ? '.' : ed.peca); });
      cv.addEventListener('pointerup', e => { if (pint && ed.ret) { const [x0, y0] = ini, [x1, y1] = cel(e); for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++) for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) por([x, y], botao === 2 ? '.' : ed.peca, true); desenharEd(); } if (pint) App.mudou(); pint = false; });
      box.addEventListener('keydown', e => { if (e.ctrlKey && e.key === 'z') $('#m2d-desfazer').click(); if (e.ctrlKey && e.key === 'y') $('#m2d-refazer').click(); });
    },
    abrir() { carregarEd(); },
    aoTrocarProjeto() { if (ed) ed.hist = App.Historico(); },
  });
  const fase = () => { const p = App.p; if (!p.fases || !p.fases.length) p.fases = [{ nome: 'Fase 1', mapa: Generos.gerarFase('plataforma', { semente: 1 }), fundo: '#26283b', fundo2: '#3b3550' }]; return p.fases[Math.min(p.faseAtual || 0, p.fases.length - 1)]; };
  function guardarEd() { ed.hist.guardar(fase().mapa); }
  function por([x, y], ch, semDesenhar) {
    const m = fase().mapa; if (y < 0 || y >= m.length || x < 0 || x >= m[0].length) return;
    if (ch === 'P' || ch === 'F') for (let j = 0; j < m.length; j++) if (m[j].includes(ch)) m[j] = m[j].replace(new RegExp(ch, 'g'), '.');
    m[y] = m[y].slice(0, x) + ch + m[y].slice(x + 1); if (!semDesenhar) desenharEd();
  }
  function redimensionar(w, hh) {
    guardarEd(); const m = fase().mapa; const W = w || m[0].length, H = hh || m.length;
    let n = m.map(l => l.padEnd(W, '.').slice(0, W)); while (n.length < H) n.unshift('.'.repeat(W)); n = n.slice(n.length - H); fase().mapa = n; carregarEd(); App.mudou();
  }
  function novaFase() { const p = App.p; p.fases.push({ nome: 'Fase ' + (p.fases.length + 1), mapa: Generos.gerarFase(p.genero === '3d' ? 'plataforma' : p.genero, { semente: Math.floor(Math.random() * 1e9) }), fundo: fase().fundo, fundo2: fase().fundo2 }); p.faseAtual = p.fases.length - 1; carregarEd(); App.mudou(); }
  function carregarEd() {
    if (!ed || !App.p) return; const p = App.p, f = fase();
    $('#m2d-fase').innerHTML = ''; p.fases.forEach((ff, i) => $('#m2d-fase').append(h('option', { value: i, selected: i === (p.faseAtual || 0) ? true : null }, ff.nome)));
    $('#m2d-larg').value = f.mapa[0].length; $('#m2d-alt').value = f.mapa.length; $('#m2d-genero').value = ['plataforma', 'corredor', 'aventura', 'labirinto', 'nave'].includes(p.genero) ? p.genero : 'plataforma';
    $('#m2d-ceu').value = f.fundo || '#26283b'; $('#m2d-ceu2').value = f.fundo2 || '#3b3550';
    desenharEd();
  }
  function desenharEd() {
    const cv = $('#m2d-canvas'); if (!cv || !App.p) return; const m = fase().mapa, T = ed.T = Math.max(12, Math.min(32, App.config.tile2d || 26));
    cv.width = m[0].length * T; cv.height = m.length * T + T; const cx = cv.getContext('2d');
    const gr = cx.createLinearGradient(0, 0, 0, cv.height); gr.addColorStop(0, fase().fundo || '#26283b'); gr.addColorStop(1, fase().fundo2 || '#3b3550'); cx.fillStyle = gr; cx.fillRect(0, 0, cv.width, cv.height);
    cx.save(); cx.translate(0, T);
    const cores = Object.assign({}, Motor.CORES_PADRAO, App.p.cores);
    for (let y = 0; y < m.length; y++) for (let x = 0; x < m[y].length; x++) { const ch = m[y][x]; if (ch === '.') continue;
      if ('EV'.includes(ch)) { cx.fillStyle = cores[ch]; cx.beginPath(); cx.ellipse(x * T + T / 2, y * T + T * 0.6, T * 0.42, T * 0.36, 0, 0, 7); cx.fill(); }
      else if (ch === 'P') Motor.desenharGato(cx, x * T + 2, y * T, T - 4, T, 1, 'parado', 0, App.p.corJogador);
      else if (!window.PlayerTexture || !window.PlayerTexture.drawTile(cx,window.PlayerTexture.resolveTile(fase(),ch,x,y),x*T,y*T,T,ch==='='?T*.28:T)) Motor.desenharLadrilho(cx, ch, x * T, y * T, T, cores, 0); }
    if (App.config.grade2d) { cx.strokeStyle = 'rgba(160,200,255,.08)'; for (let x = 0; x <= m[0].length; x++) { cx.beginPath(); cx.moveTo(x * T + .5, 0); cx.lineTo(x * T + .5, m.length * T); cx.stroke(); } for (let y = 0; y <= m.length; y++) { cx.beginPath(); cx.moveTo(0, y * T + .5); cx.lineTo(cv.width, y * T + .5); cx.stroke(); } }
    cx.restore();
    // a primeira linha da tela é a "faixa de cima" para a bandeira; o clique desconta essa linha
    ed.T = T; cv.style.marginTop = (-T) + 'px';
  }

  // ================================================================== PONTUAÇÃO E BARRAS
  App.mesa('pontuacao', {
    nome: 'Pontuação e barras', icone: '🏅', grupo: 'Construir', dica: 'Escolha o estilo dos pontos, da vida e do tempo, com prévia ao vivo.', precisaProjeto: true,
    montar(box) {
      const grupo = (chave, titulo) => h('div', { class: 'cartao' }, h('h4', {}, titulo), h('div', { class: 'opcoes', id: 'hud-' + chave }, ...Hud.ESTILOS[chave].map(e => h('button', { class: 'bt op', 'data-v': e.id, dica: e.nome + '|' + e.dica, onclick: () => { App.p.hud = App.p.hud || {}; App.p.hud[chave] = e.id; App.mudou(); marcarHud(); } }, e.nome))));
      box.append(h('div', { class: 'cab' }, h('h2', {}, 'Pontuação e barras'), h('p', { class: 'fraco' }, 'A prévia ao lado mostra o painel mudando sozinho (moedas entrando, vida descendo).')),
        h('div', { class: 'duas' }, h('div', {}, grupo('pontos', 'Pontos'), grupo('vida', 'Vida'), grupo('tempo', 'Tempo'), grupo('tema', 'Visual do painel'),
          h('div', { class: 'cartao' }, h('h4', {}, 'Regras'),
            h('label', {}, 'Vidas ', h('input', { type: 'number', id: 'hud-vidas', min: 1, max: 20, dica: 'Vidas|Quantas vidas o herói tem.', onchange: e => { App.p.regras.vidas = Math.max(1, +e.target.value); App.mudou(); } })),
            h('label', {}, 'Vence quando ', h('select', { id: 'hud-meta', dica: 'Como vence|Chegar à bandeira, pegar moedas ou sobreviver.', onchange: e => { App.p.regras.meta.tipo = e.target.value; App.mudou(); } }, h('option', { value: 'chegada' }, 'chegar à bandeira'), h('option', { value: 'moedas' }, 'pegar moedas'), h('option', { value: 'tempo' }, 'sobreviver até o tempo acabar'))),
            h('label', {}, 'Moedas para vencer (0 = todas) ', h('input', { type: 'number', id: 'hud-n', min: 0, max: 999, onchange: e => { App.p.regras.meta.n = +e.target.value; App.mudou(); } })),
            h('label', {}, 'Tempo limite em s (0 = sem) ', h('input', { type: 'number', id: 'hud-tempo', min: 0, max: 3600, onchange: e => { App.p.regras.tempo = +e.target.value; App.mudou(); } })),
            h('label', {}, 'Painel em ', h('select', { id: 'hud-posicao', onchange: e => { App.p.hud.posicao = e.target.value; App.mudou(); } }, h('option', { value: 'topo' }, 'cima'), h('option', { value: 'baixo' }, 'baixo'))),
            h('button', { class: 'bt', id: 'hud-bau', dica: 'Guardar no baú|Guarda este estilo de pontuação no baú.', onclick: () => App.Bau.adicionar({ tipo: 'Pontuação', nome: 'Painel ' + Object.values(App.p.hud).join(' + '), descricao: 'estilos do painel', dados: { hud: App.clonar(App.p.hud), regras: App.clonar(App.p.regras) } }) }, '🧰 Guardar no baú'))),
          h('div', { class: 'cartao' }, h('canvas', { id: 'hud-previa', width: 640, height: 220, class: 'quadro', dica: 'Prévia|O painel como vai aparecer no jogo.' }))));
      setInterval(previaHud, 50);
    },
    abrir() { marcarHud(); const r = App.p.regras; $('#hud-vidas').value = r.vidas; $('#hud-meta').value = r.meta.tipo; $('#hud-n').value = r.meta.n || 0; $('#hud-tempo').value = r.tempo || 0; $('#hud-posicao').value = (App.p.hud && App.p.hud.posicao) || 'topo'; },
  });
  function marcarHud() { const hud = App.p.hud || {}; for (const k of ['pontos', 'vida', 'tempo', 'tema']) $$('#hud-' + k + ' .op').forEach(b => b.classList.toggle('on', b.dataset.v === (hud[k] || Hud.ESTILOS[k][0].id))); }
  function previaHud() {
    const cv = $('#hud-previa'); if (!cv || $('#mesa-pontuacao').hidden || !App.p) return; const cx = cv.getContext('2d');
    cx.fillStyle = '#2a2b3d'; cx.fillRect(0, 0, cv.width, cv.height);
    const t = performance.now() / 1000, r = App.p.regras, ciclo = (t % 8) / 8;
    const st = { t: t % 30, pontos: Math.floor(ciclo * 240), moedas: Math.floor(ciclo * 12), totalMoedas: 12, vidas: Math.max(0, r.vidas - Math.floor(ciclo * (r.vidas + 1))), combo: 1 + Math.floor(ciclo * 4), chaves: 0 };
    Hud.desenhar(cx, cv.width, cv.height, st, App.p.hud || {}, Object.assign({}, r, { tempo: r.tempo || 30 }));
  }

  // ================================================================== LABORATÓRIO DE MOVIMENTO (está travado? o Player testa e acha o ajuste)
  const CENARIOS = [
    { id: 'corredor', nome: 'Corredor de 1 bloco', mapa: ['##########', '#........#', '#P......F#', '##########'], entrada: 'direita' },
    { id: 'degrau', nome: 'Degrau baixo', mapa: ['............', '............', 'P.......F...', '....########', '############'], entrada: 'direita', degrau: true },
    { id: 'quina', nome: 'Pulo raspando na quina', mapa: ['..........', '....#.....', '.........F', 'P.....####', '######....', '######....'], entrada: 'direita+pulo' },
    { id: 'teto', nome: 'Teto baixo correndo', mapa: ['##############', '..............', 'P...........F.', '##############'], entrada: 'direita' },
    { id: 'vao', nome: 'Vão de 3 blocos', mapa: ['..............', '..............', 'P...........F.', '#####...######', '#####...######'], entrada: 'direita+pulo' },
    { id: 'rapido', nome: 'Queda rápida sobre chão fino', mapa: ['P.........', '..........', '..........', '..........', '..........', '..........', '..........', '..........', '..........', '=====F....', '..........', '..........'], entrada: 'parado', velQueda: true },
    { id: 'parede', nome: 'Sair de encostado na parede', mapa: ['.........', '#........', '#P.....F.', '#########'], entrada: 'esquerda>direita' },
  ];
  function rodarCenario(c, fis) {
    const p = { genero: 'plataforma', tile: 26, fases: [{ mapa: c.mapa }], fisica: fis, regras: { vidas: 99, meta: { tipo: 'chegada', n: 0 }, tempo: 0 } };
    const jogo = Motor.criar(null, p, { headless: true, semSom: true }); const st = jogo.estado; jogo.disparar('comecar');
    let preso = 0, tremor = 0, ultX = st.j.x, ultDx = 0, maxPreso = 0, atravessou = false;
    for (let k = 0; k < 60 * 6 && !st.fim; k++) {
      const t = st.t, e = jogo.entrada; e.dir = false; e.esq = false; e.pulo = false;
      if (c.entrada === 'direita') e.dir = true;
      if (c.entrada === 'direita+pulo') { e.dir = true; const T = 26, fr = Math.floor((st.j.x + st.j.w + 18) / T), pe = Math.floor((st.j.y + st.j.h + 2) / T); if (st.j.chao && (!jogo.grade.l[pe] || !'#B='.includes(jogo.grade.l[pe][fr] || '.') || '#'.includes((jogo.grade.l[pe - 1] || [])[fr] || '.'))) e.pulo = true; if (!st.j.chao && st.j.vy < 0) e.pulo = true; }
      if (c.entrada === 'esquerda>direita') { if (t < 0.5) e.esq = true; else e.dir = true; }
      jogo.passo();
      const dx = st.j.x - ultX; ultX = st.j.x;
      if ((e.dir || e.esq) && Math.abs(dx) < 0.05 && st.j.chao) { preso += 1 / 60; maxPreso = Math.max(maxPreso, preso); } else preso = 0;
      if (Math.sign(dx) && Math.sign(dx) === -Math.sign(ultDx) && Math.abs(dx) > 0.5) tremor++; if (dx) ultDx = dx;
      if (Motor.grade(c.mapa).l.some(() => false)) atravessou = true;
      if (st.j.y > c.mapa.length * 26 + 40) { atravessou = true; break; }
    }
    const ok = !!(st.fim && st.fim.venceu) && maxPreso < 0.25 && tremor < 6;
    return { ok, tempo: st.t, preso: maxPreso, tremor, caiu: atravessou, motivo: st.fim ? st.fim.motivo : atravessou ? 'atravessou o chão e caiu' : maxPreso >= 0.25 ? 'ficou travado ' + maxPreso.toFixed(2) + ' s' : 'não chegou' };
  }
  App.mesa('movimento', {
    nome: 'Lab. de movimento', icone: '🧪', grupo: 'Construir', dica: 'Achou o movimento travado? O Player roda testes (corredor, degrau, quina, teto, vão, queda) e procura o ajuste que resolve.', precisaProjeto: true,
    montar(box) {
      const campos = [['vel', 'Velocidade', 60, 600], ['acel', 'Aceleração', 200, 6000], ['atrito', 'Freio no chão', 200, 6000], ['gravidade', 'Gravidade', 300, 4000], ['pulo', 'Força do pulo', 200, 1400], ['velQueda', 'Queda máxima', 200, 2000], ['coiote', 'Tempo de coiote (s)', 0, 0.3, 0.01], ['guardaPulo', 'Pulo guardado (s)', 0, 0.3, 0.01], ['degrau', 'Sobe degrau (blocos)', 0, 0.6, 0.05], ['folgaQuina', 'Perdão de quina (px)', 0, 14, 1], ['folgaCaixa', 'Folga do corpo (px)', 0, 8, 1], ['subpassos', 'Subpassos de colisão', 1, 8, 1], ['pulosExtras', 'Pulos no ar', 0, 3, 1]];
      box.append(h('div', { class: 'cab' }, h('h2', {}, 'Laboratório de movimento'), h('p', { class: 'fraco' }, 'Diga como está ruim, o Player roda 7 testes de movimento no seu jogo e procura sozinho o ajuste que passa em todos, mexendo o mínimo possível no jeito que você escolheu.')),
        h('div', { class: 'duas' },
          h('div', { class: 'cartao' }, h('h4', {}, 'Como está o movimento?'),
            h('div', { class: 'linha' }, ...[['travado', 'Está travado'], ['escorrega', 'Escorrega demais'], ['pesado', 'Pulo pesado'], ['flutua', 'Flutua demais'], ['duro', 'Duro de controlar']].map(([id, r]) => h('button', { class: 'bt', id: 'mov-q-' + id, dica: r + '|Ajusta na direção certa e testa.', onclick: () => queixa(id) }, r))),
            h('button', { class: 'bt forte', id: 'mov-testar', dica: 'Rodar os testes|Roda os 7 testes com a física atual.', onclick: () => mostrarTestes(App.p.fisica) }, '🧪 Rodar os 7 testes'),
            h('button', { class: 'bt forte', id: 'mov-procurar', dica: 'Procurar ajuste|Testa centenas de combinações e fica com a que passa em mais testes mexendo menos.', onclick: procurarAjuste }, '🔧 Procurar o ajuste que resolve'),
            h('div', { id: 'mov-resultado' }),
            h('h4', {}, 'Números (avançado)'), h('div', { class: 'grade-campos', id: 'mov-campos' }, ...campos.map(([k, r, a, b, passo]) => h('label', { dica: r + '|Entre ' + a + ' e ' + b + '.' }, r, h('input', { type: 'number', 'data-k': k, min: a, max: b, step: passo || 10, onchange: e => { App.p.fisica[k] = +e.target.value; App.mudou(); } })))),
            h('div', { class: 'linha' }, h('button', { class: 'bt', id: 'mov-padrao', dica: 'Padrão|Volta a física padrão do Player.', onclick: () => { App.p.fisica = Object.assign({}, Motor.FISICA_PADRAO, { pulosExtras: App.p.fisica.pulosExtras || 0 }); App.mudou(); preencher(); } }, 'Voltar ao padrão'),
              h('button', { class: 'bt', id: 'mov-bau', dica: 'Guardar no baú|Guarda esta física como item no baú.', onclick: () => App.Bau.adicionar({ tipo: 'Física', nome: 'Física ' + (App.p.nome || ''), descricao: 'velocidade ' + App.p.fisica.vel + ', pulo ' + App.p.fisica.pulo, dados: App.clonar(App.p.fisica) }) }, '🧰 Baú'),
              h('button', { class: 'bt', id: 'mov-jogar', dica: 'Testar jogando|Abre o jogo para você sentir.', onclick: () => App.testar() }, '▶ Sentir jogando'))),
          h('div', { class: 'cartao' }, h('h4', {}, 'Os 7 testes'), h('table', { class: 'tabela', id: 'mov-tabela' }))));
    },
    abrir() { App.p.fisica = Object.assign({}, Motor.FISICA_PADRAO, App.p.fisica); preencher(); mostrarTestes(App.p.fisica); },
  });
  function preencher() { $$('#mov-campos input').forEach(i => { i.value = App.p.fisica[i.dataset.k]; }); }
  function mostrarTestes(fis) {
    const res = CENARIOS.map(c => ({ c, r: rodarCenario(c, fis) }));
    const tb = $('#mov-tabela'); tb.innerHTML = '';
    tb.append(h('tr', {}, h('th', {}, 'Teste'), h('th', {}, 'Resultado'), h('th', {}, 'Detalhe')));
    res.forEach(({ c, r }) => tb.append(h('tr', { class: r.ok ? 'ok' : 'falha' }, h('td', {}, c.nome), h('td', {}, r.ok ? '✓ passou' : '✗ falhou'), h('td', { class: 'fraco' }, r.ok ? r.tempo.toFixed(2) + ' s' : r.motivo))));
    return res.filter(x => x.r.ok).length;
  }
  function queixa(id) {
    const f = App.p.fisica = Object.assign({}, Motor.FISICA_PADRAO, App.p.fisica);
    if (id === 'travado') { f.degrau = Math.max(f.degrau, 0.3); f.folgaQuina = Math.max(f.folgaQuina, 6); f.folgaCaixa = Math.max(f.folgaCaixa, 3); f.subpassos = Math.max(f.subpassos, 4); f.acel = Math.max(f.acel, 1800); }
    if (id === 'escorrega') { f.atrito = Math.round(f.atrito * 1.6); f.acel = Math.round(f.acel * 1.2); }
    if (id === 'pesado') { f.gravidade = Math.round(f.gravidade * 0.85); f.pulo = Math.round(f.pulo * 1.08); }
    if (id === 'flutua') { f.gravidade = Math.round(f.gravidade * 1.2); f.velQueda = Math.round(f.velQueda * 1.15); }
    if (id === 'duro') { f.coiote = Math.max(f.coiote, 0.12); f.guardaPulo = Math.max(f.guardaPulo, 0.12); f.acel = Math.round(f.acel * 1.3); }
    App.mudou(); preencher(); const n = mostrarTestes(f);
    $('#mov-resultado').innerHTML = ''; $('#mov-resultado').append(h('p', {}, 'Ajustei para “' + id + '”: ' + n + ' de 7 testes passam. Se ainda faltar, clique em “Procurar o ajuste que resolve”.'));
    App.gep({ entrada: 'queixa de movimento: ' + id, nos: [{ nome: 'movimento:' + id, texto: 'ajuste pela queixa ' + id, tipo: 'ajuste_fisica', camada: 'movimento', fatos: { passou: n, fisica: f } }] });
  }
  function procurarAjuste() {
    const base = Object.assign({}, Motor.FISICA_PADRAO, App.p.fisica); const R = Generos.rng(Date.now() % 1e9);
    const nota = f => { let s = 0; for (const c of CENARIOS) s += rodarCenario(c, f).ok ? 1 : 0; return s; };
    const dist = f => ['vel', 'gravidade', 'pulo', 'acel', 'atrito'].reduce((s, k) => s + Math.abs(f[k] - base[k]) / (base[k] || 1), 0);
    let melhor = base, mNota = nota(base), mDist = 0, tentativas = 0;
    const t0 = performance.now();
    while (performance.now() - t0 < 2500 && mNota < CENARIOS.length) {
      tentativas++;
      const f = Object.assign({}, melhor);
      f.degrau = [0, 0.2, 0.3, 0.4, 0.5][Math.floor(R() * 5)]; f.folgaQuina = Math.floor(R() * 12); f.folgaCaixa = Math.floor(R() * 7); f.subpassos = 1 + Math.floor(R() * 8);
      if (R() < 0.4) f.pulo = Math.round(base.pulo * (0.9 + R() * 0.3)); if (R() < 0.3) f.gravidade = Math.round(base.gravidade * (0.85 + R() * 0.3)); if (R() < 0.3) f.velQueda = Math.round(base.velQueda * (0.8 + R() * 0.4));
      const n = nota(f), d = dist(f);
      if (n > mNota || (n === mNota && d < mDist)) { melhor = f; mNota = n; mDist = d; }
    }
    App.p.fisica = melhor; App.mudou(); preencher(); mostrarTestes(melhor);
    $('#mov-resultado').innerHTML = ''; $('#mov-resultado').append(h('p', { class: mNota === CENARIOS.length ? 'ok' : 'aviso' }, `Testei ${tentativas} combinações. Fiquei com a que passa em ${mNota} de ${CENARIOS.length} testes mexendo menos no seu jeito (subpassos ${melhor.subpassos}, degrau ${melhor.degrau}, perdão de quina ${melhor.folgaQuina} px, folga ${melhor.folgaCaixa} px).`));
    App.gep({ entrada: 'procura de ajuste de movimento', nos: [{ nome: 'movimento:ajuste_procurado', texto: `${mNota}/${CENARIOS.length} testes em ${tentativas} tentativas`, tipo: 'ajuste_fisica', camada: 'movimento', fatos: melhor }] });
  }
  App.rodarCenarioMovimento = rodarCenario; App.CENARIOS_MOV = CENARIOS;
})();
