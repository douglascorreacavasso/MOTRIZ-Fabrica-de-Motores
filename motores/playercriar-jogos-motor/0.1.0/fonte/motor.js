// PLAYER · motor dos jogos 2D (Claude, 02/12/2026; infraestrutura, não é aprendizado do Nerael).
// Peça única usada pela mesa 2D, pelos exemplos, pelo laboratório de movimento, pelos blocos e pelo jogo exportado.
// Sem biblioteca externa. Passo fixo de 1/60 s (Glenn Fiedler, "Fix Your Timestep"), colisão por ladrilho.
//
//   const jogo = Motor.criar(canvas, projeto, { aoFim, roteiro, robo, headless, semSom });
//   jogo.iniciar(); jogo.parar(); jogo.passo(); jogo.estado; jogo.disparar('moeda');
//
// Ladrilhos do mapa (uma letra por casa):
//   #  chão      B tijolo     =  plataforma (atravessa por baixo)   ^ espinho   W água
//   o  moeda     H coração    C  chave    D porta (abre com chave)   E inimigo andarilho   V inimigo voador
//   P  início    F chegada    .  vazio
'use strict';
(function (G) {
  const SOLIDOS = new Set(['#', 'B', 'D']);
  const PASSO = 1 / 60;
  const CORES_PADRAO = { '#': '#8f7f6f', B: '#b48e72', '=': '#a8b8a0', '^': '#e39a9a', W: '#86b8da', o: '#efcb68', H: '#ef9fb4',
    C: '#e8d48a', D: '#9a8270', E: '#a58bd6', V: '#8bb5d6', F: '#86cdae', P: '#cccccc' };
  const FISICA_PADRAO = { gravidade: 1700, pulo: 600, vel: 210, acel: 1900, atrito: 2300, coiote: 0.1, guardaPulo: 0.1,
    pulosExtras: 0, degrau: 0.3, folgaQuina: 6, subpassos: 4, folgaCaixa: 3, pulo_variavel: true, velQueda: 900 };
  const REGRAS_PADRAO = { vidas: 3, meta: { tipo: 'chegada', n: 0 }, tempo: 0 };

  function mesclar(base, extra) { const r = JSON.parse(JSON.stringify(base)); for (const k in (extra || {})) r[k] = extra[k]; return r; }
  function grade(mapa) { const h = mapa.length, w = Math.max(1, ...mapa.map(l => l.length)); return { w, h, l: mapa.map(s => s.padEnd(w, '.').split('')) }; }

  // ------------------------------------------------------------------ sons (sintetizados, sem arquivo)
  const Sons = {
    ctx: null, volume: 0.5, ligado: true,
    _c() { if (!this.ctx) { try { this.ctx = new (G.AudioContext || G.webkitAudioContext)(); } catch (e) { this.ligado = false; } } return this.ctx; },
    tocar(nome, estilo) {
      if (!this.ligado || this.volume <= 0) return;
      const c = this._c(); if (!c) return;
      if (c.state === 'suspended') c.resume().catch(() => {});
      const t = c.currentTime, g = c.createGain(); g.connect(c.destination);
      const v = this.volume * 0.25;
      const nota = (tipo, f1, f2, dur, atraso = 0) => {
        const o = c.createOscillator(); o.type = tipo; o.frequency.setValueAtTime(f1, t + atraso);
        if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + atraso + dur);
        const gg = c.createGain(); gg.gain.setValueAtTime(v, t + atraso); gg.gain.exponentialRampToValueAtTime(0.0008, t + atraso + dur);
        o.connect(gg); gg.connect(g); o.start(t + atraso); o.stop(t + atraso + dur + 0.02);
      };
      const tipo = estilo === 'retro' ? 'square' : estilo === 'macio' ? 'sine' : 'triangle';
      switch (nome) {
        case 'pulo': nota(tipo, 300, 620, 0.16); break;
        case 'moeda': nota(tipo, 880, 0, 0.07); nota(tipo, 1320, 0, 0.14, 0.07); break;
        case 'dano': nota('sawtooth', 300, 70, 0.3); break;
        case 'vitoria': [523, 659, 784, 1046].forEach((f, i) => nota(tipo, f, 0, 0.18, i * 0.11)); break;
        case 'derrota': [392, 330, 262, 196].forEach((f, i) => nota(tipo, f, 0, 0.22, i * 0.14)); break;
        case 'tiro': nota('square', 900, 200, 0.09); break;
        case 'pisao': nota(tipo, 200, 500, 0.12); break;
        case 'chave': nota(tipo, 660, 990, 0.2); break;
        case 'vida': [660, 880].forEach((f, i) => nota(tipo, f, 0, 0.15, i * 0.08)); break;
        default: nota(tipo, 440, 0, 0.1);
      }
    },
    musica: null,
    tocarMusica(semente, estilo) {
      this.pararMusica(); const c = this._c(); if (!c || !this.ligado) return;
      const escala = [0, 2, 4, 7, 9, 12, 14, 16]; let s = semente || 7; const rnd = () => (s = (s * 9301 + 49297) % 233280) / 233280;
      const notas = Array.from({ length: 16 }, () => rnd() < 0.2 ? null : 220 * Math.pow(2, escala[Math.floor(rnd() * escala.length)] / 12));
      let i = 0;
      this.musica = setInterval(() => {
        const f = notas[i++ % notas.length]; if (!f || !this.ligado) return;
        const t = c.currentTime, o = c.createOscillator(), gg = c.createGain();
        o.type = estilo === 'retro' ? 'square' : 'triangle'; o.frequency.value = f;
        gg.gain.setValueAtTime(this.volume * 0.05, t); gg.gain.exponentialRampToValueAtTime(0.0005, t + 0.25);
        o.connect(gg); gg.connect(c.destination); o.start(t); o.stop(t + 0.27);
      }, 220);
    },
    pararMusica() { if (this.musica) clearInterval(this.musica); this.musica = null; },
  };

  // ------------------------------------------------------------------ desenho padrão (gato do Player, original)
  function desenharGato(cx, x, y, w, h, dir, pose, t, cor) {
    cx.save(); cx.translate(x + w / 2, y + h); cx.scale(dir < 0 ? -1 : 1, 1);
    let sy = 1, sx = 1, inc = 0;
    if (pose === 'agachar') { sy = 0.7; sx = 1.12; } else if (pose === 'pulo') { sy = 1.08; sx = 0.92; } else if (pose === 'andar') { inc = Math.sin(t * 14) * 0.06; }
    cx.scale(sx, sy); cx.rotate(inc);
    const c = cor || '#e8b07a', esc = '#b07a4f';
    cx.fillStyle = c; cx.strokeStyle = '#4a3a30'; cx.lineWidth = Math.max(1, w * 0.05);
    // rabo
    cx.beginPath(); cx.moveTo(-w * 0.38, -h * 0.3); cx.quadraticCurveTo(-w * 0.75, -h * 0.5 + Math.sin(t * 5) * h * 0.08, -w * 0.55, -h * 0.75); cx.lineWidth = w * 0.12; cx.strokeStyle = esc; cx.stroke();
    cx.lineWidth = Math.max(1, w * 0.05); cx.strokeStyle = '#4a3a30';
    // corpo
    cx.beginPath(); cx.ellipse(0, -h * 0.28, w * 0.42, h * 0.28, 0, 0, Math.PI * 2); cx.fill(); cx.stroke();
    // cabeça
    cx.beginPath(); cx.ellipse(w * 0.08, -h * 0.66, w * 0.4, h * 0.27, 0, 0, Math.PI * 2); cx.fill(); cx.stroke();
    // orelhas
    for (const ox of [-0.18, 0.3]) { cx.beginPath(); cx.moveTo(w * (ox - 0.12), -h * 0.82); cx.lineTo(w * ox, -h * 1.0); cx.lineTo(w * (ox + 0.12), -h * 0.84); cx.closePath(); cx.fill(); cx.stroke(); }
    // olhos
    cx.fillStyle = '#2b2135'; for (const ox of [0.0, 0.26]) { cx.beginPath(); cx.ellipse(w * ox, -h * 0.68, w * 0.05, h * (pose === 'dano' ? 0.01 : 0.06), 0, 0, Math.PI * 2); cx.fill(); }
    cx.fillStyle = '#e88a8a'; cx.beginPath(); cx.arc(w * 0.14, -h * 0.6, w * 0.035, 0, Math.PI * 2); cx.fill();
    // patas
    cx.fillStyle = esc; const passo = pose === 'andar' ? Math.sin(t * 14) * w * 0.08 : 0;
    cx.fillRect(-w * 0.25 + passo, -h * 0.08, w * 0.16, h * 0.08); cx.fillRect(w * 0.12 - passo, -h * 0.08, w * 0.16, h * 0.08);
    cx.restore();
  }

  function desenharLadrilho(cx, ch, x, y, T, cores, t) {
    const c = cores[ch] || CORES_PADRAO[ch];
    switch (ch) {
      case '#': case 'B': case 'D':
        cx.fillStyle = c; cx.fillRect(x, y, T, T);
        cx.fillStyle = 'rgba(255,255,255,.14)'; cx.fillRect(x, y, T, Math.max(2, T * 0.15));
        cx.strokeStyle = 'rgba(0,0,0,.18)'; cx.lineWidth = 1; cx.strokeRect(x + 0.5, y + 0.5, T - 1, T - 1);
        if (ch === 'B') { cx.beginPath(); cx.moveTo(x, y + T / 2); cx.lineTo(x + T, y + T / 2); cx.moveTo(x + T / 2, y); cx.lineTo(x + T / 2, y + T / 2); cx.stroke(); }
        if (ch === 'D') { cx.fillStyle = '#e8d48a'; cx.beginPath(); cx.arc(x + T * 0.7, y + T / 2, T * 0.08, 0, 7); cx.fill(); }
        break;
      case '=': cx.fillStyle = c; cx.fillRect(x, y, T, T * 0.28); cx.fillStyle = 'rgba(255,255,255,.2)'; cx.fillRect(x, y, T, 2); break;
      case '^': cx.fillStyle = c; cx.beginPath(); for (let i = 0; i < 3; i++) { cx.moveTo(x + i * T / 3, y + T); cx.lineTo(x + (i + 0.5) * T / 3, y + T * 0.35); cx.lineTo(x + (i + 1) * T / 3, y + T); } cx.fill(); break;
      case 'W': cx.fillStyle = c; cx.globalAlpha = 0.75; cx.fillRect(x, y + Math.sin(t * 2 + x * 0.05) * 1.5, T, T); cx.globalAlpha = 1; break;
      case 'o': { const s = Math.abs(Math.cos(t * 3 + x * 0.01)); cx.fillStyle = c; cx.beginPath(); cx.ellipse(x + T / 2, y + T / 2, T * 0.28 * Math.max(0.25, s), T * 0.28, 0, 0, 7); cx.fill(); cx.strokeStyle = '#b08d3a'; cx.stroke(); break; }
      case 'H': coracao(cx, x + T / 2, y + T / 2 + Math.sin(t * 3) * 2, T * 0.32, c); break;
      case 'C': cx.strokeStyle = c; cx.lineWidth = T * 0.1; cx.beginPath(); cx.arc(x + T * 0.35, y + T / 2, T * 0.15, 0, 7); cx.moveTo(x + T * 0.5, y + T / 2); cx.lineTo(x + T * 0.85, y + T / 2); cx.lineTo(x + T * 0.85, y + T * 0.65); cx.stroke(); break;
      case 'F': cx.fillStyle = '#6d6058'; cx.fillRect(x + T * 0.2, y - T, T * 0.08, T * 2); cx.fillStyle = c; cx.beginPath(); cx.moveTo(x + T * 0.28, y - T); cx.lineTo(x + T * 0.95, y - T * 0.7 + Math.sin(t * 4) * 2); cx.lineTo(x + T * 0.28, y - T * 0.4); cx.fill(); break;
    }
  }
  function coracao(cx, x, y, r, cor) {
    cx.fillStyle = cor; cx.beginPath(); cx.moveTo(x, y + r * 0.9);
    cx.bezierCurveTo(x - r * 1.6, y - r * 0.2, x - r * 0.6, y - r * 1.3, x, y - r * 0.4);
    cx.bezierCurveTo(x + r * 0.6, y - r * 1.3, x + r * 1.6, y - r * 0.2, x, y + r * 0.9); cx.fill();
  }

  // ------------------------------------------------------------------ criar um jogo
  function criar(canvas, projeto, op) {
    op = op || {};
    const P = projeto;
    const fase = (P.fases && P.fases[P.faseAtual || 0]) || { mapa: ['P....F', '######'] };
    const g = grade(fase.mapa);
    const T = P.tile || 24;
    const F = mesclar(FISICA_PADRAO, P.fisica);
    const R = mesclar(REGRAS_PADRAO, P.regras);
    const genero = P.genero || 'plataforma';
    const topo = genero === 'aventura' || genero === 'labirinto';
    const nave = genero === 'nave';
    const corredor = genero === 'corredor';
    const cores = Object.assign({}, CORES_PADRAO, P.cores || {});
    const cx = canvas && !op.headless ? canvas.getContext('2d') : null;
    const imgs = {};
    if (cx && P.sprites) for (const nome in P.sprites) {
      const s = P.sprites[nome]; imgs[nome] = {};
      for (const pose in (s.quadros || {})) imgs[nome][pose] = (s.quadros[pose] || []).map(u => { const im = new Image(); im.src = u; return im; });
    }
    const ent = { esq: false, dir: false, cima: false, baixo: false, pulo: false, acao: false };
    const st = {
      t: 0, pontos: 0, vidas: R.vidas, moedas: 0, totalMoedas: 0, chaves: 0, fim: null, combo: 1, comboT: 0, pausa: false,
      cam: { x: 0, y: 0 }, tremor: 0, falas: [], tiros: [], particulas: [], registro: [],
      j: null, inimigos: [], inicio: { x: 0, y: 0 }, quadros: 0,
    };
    const fiosRot = [];
    let roteiro = op.roteiro || null;
    // monta o mapa
    for (let y = 0; y < g.h; y++) for (let x = 0; x < g.w; x++) {
      const ch = g.l[y][x];
      if (ch === 'P') { st.inicio = { x: x * T + (T - (T * 0.75)) / 2, y: y * T }; g.l[y][x] = '.'; }
      else if (ch === 'E' || ch === 'V') { st.inimigos.push({ x: x * T + 2, y: y * T + (ch === 'V' ? 0 : 4), w: T - 4, h: T - 4, vx: ch === 'V' ? -60 : -50, vy: 0, tipo: ch, vivo: true, base: y * T }); g.l[y][x] = '.'; }
      else if (ch === 'o') st.totalMoedas++;
    }
    const jw = Math.round(T * 0.75) - F.folgaCaixa, jh = Math.round(T * (topo ? 0.75 : 0.92)) - F.folgaCaixa;
    st.j = { x: st.inicio.x, y: st.inicio.y + (T - jh), w: jw, h: jh, vx: 0, vy: 0, chao: false, dir: 1, coiote: 0, guarda: 0, pulosUsados: 0,
      inv: 0, agachado: false, pose: 'parado', naAgua: false, tiroT: 0 };
    if (nave) { st.j.w = Math.round(T * 0.9); st.j.h = Math.round(T * 0.6); }

    const L = (cx_, cy_) => (cx_ < 0 || cx_ >= g.w) ? (nave ? '.' : '#') : (cy_ < 0 ? '.' : cy_ >= g.h ? '.' : g.l[cy_][cx_]);
    const solido = (ch) => SOLIDOS.has(ch) || (topo && ch === 'W');
    function colide(x, y, w, h) {
      const x0 = Math.floor(x / T), x1 = Math.floor((x + w - 0.001) / T), y0 = Math.floor(y / T), y1 = Math.floor((y + h - 0.001) / T);
      for (let cy_ = y0; cy_ <= y1; cy_++) for (let cx_ = x0; cx_ <= x1; cx_++) if (solido(L(cx_, cy_))) return true;
      return false;
    }
    function tocaUmaVia(j, yAntes) { // plataforma "=": só segura quem cai de cima
      const x0 = Math.floor(j.x / T), x1 = Math.floor((j.x + j.w - 0.001) / T), cyb = Math.floor((j.y + j.h - 0.001) / T);
      for (let cx_ = x0; cx_ <= x1; cx_++) if (L(cx_, cyb) === '=' && yAntes + j.h <= cyb * T + 0.01) return cyb * T;
      return null;
    }
    function registrar(ev) { st.registro.push({ t: +st.t.toFixed(3), ev }); if (st.registro.length > 400) st.registro.shift(); }
    function disparar(ev) { registrar(ev); if (roteiro && roteiro[ev]) for (const f of roteiro[ev]) if (fiosRot.length < 200) fiosRot.push({ g: f(api), espera: 0 }); }
    function som(n) { if (!op.semSom && !op.headless) Sons.tocar(n, P.sons && P.sons.estilo); }
    function particulas(x, y, cor, n) { if (op.headless) return; for (let i = 0; i < n; i++) st.particulas.push({ x, y, vx: (Math.random() - 0.5) * 220, vy: -Math.random() * 220, v: 0.6, cor }); }

    function dano(origem) {
      const j = st.j; if (j.inv > 0 || st.fim) return;
      st.vidas--; j.inv = 1.2; st.tremor = 0.25; st.combo = 1; som('dano'); registrar('dano:' + origem); disparar('dano');
      if (!topo && !nave) { j.vy = -F.pulo * 0.55; j.vx = -j.dir * 160; }
      if (st.vidas <= 0) terminar(false, 'acabaram as vidas');
    }
    function renascer() { const j = st.j; j.x = st.inicio.x; j.y = st.inicio.y + (T - j.h); j.vx = j.vy = 0; }
    function terminar(venceu, motivo) {
      if (st.fim) return; st.fim = { venceu, motivo, t: st.t, pontos: st.pontos, moedas: st.moedas };
      som(venceu ? 'vitoria' : 'derrota'); registrar(venceu ? 'vitoria' : 'derrota'); if (venceu) disparar('chegada');
      if (op.aoFim) setTimeout(() => op.aoFim(st.fim), op.headless ? 0 : 900);
    }
    function pegar(cx_, cy_) {
      const ch = L(cx_, cy_);
      if (ch === 'o') { g.l[cy_][cx_] = '.'; st.moedas++; st.pontos += 10 * st.combo; st.combo = Math.min(5, st.combo + 1); st.comboT = 1.5; som('moeda'); particulas(cx_ * T + T / 2, cy_ * T + T / 2, cores.o, 6); disparar('moeda');
        if (R.meta.tipo === 'moedas' && st.moedas >= (R.meta.n || st.totalMoedas)) terminar(true, 'pegou as moedas'); }
      else if (ch === 'H') { g.l[cy_][cx_] = '.'; st.vidas = Math.min(R.vidas + 2, st.vidas + 1); som('vida'); disparar('vida'); }
      else if (ch === 'C') { g.l[cy_][cx_] = '.'; st.chaves++; som('chave'); disparar('chave'); }
      else if (ch === '^') dano('espinho');
      else if (ch === 'F' && R.meta.tipo === 'chegada') terminar(true, 'chegou');
      else if (ch === 'F' && R.meta.tipo === 'moedas' && st.moedas >= (R.meta.n || st.totalMoedas)) terminar(true, 'chegou com as moedas');
    }
    function abrirPortas(j) {
      if (st.chaves <= 0) return;
      const cxs = [Math.floor((j.x - 2) / T), Math.floor((j.x + j.w + 2) / T)], cys = [Math.floor(j.y / T), Math.floor((j.y + j.h - 1) / T)];
      for (const a of cxs) for (const b of cys) if (L(a, b) === 'D' && st.chaves > 0) { g.l[b][a] = '.'; st.chaves--; som('chave'); registrar('porta'); }
    }

    // ---------------------------------------------------------------- física do jogador
    // Varredura axial contínua contra os ladrilhos: não depende da posição final.
    // A caixa encosta no primeiro plano de contato, sem cruzar paredes finas.
    function sweepAxis(j, delta, axis, oneWay = true) {
      if (!Number.isFinite(delta) || ![j.x,j.y,j.w,j.h].every(Number.isFinite) || j.w<=0 || j.h<=0) throw Error('Movimento sólido inválido');
      if (!delta) return 0;
      const eps=1e-7, pos=axis===0?j.x:j.y, size=axis===0?j.w:j.h,
        other=axis===0?j.y:j.x, otherSize=axis===0?j.h:j.w;
      let travel=delta;
      const low=Math.min(pos,pos+delta), high=Math.max(pos+size,pos+delta+size);
      const maxAxis=axis===0?g.w:g.h-1, minAxis=axis===0?-1:0;
      const maxOther=axis===0?g.h-1:g.w, minOther=axis===0?0:-1;
      const a0=Math.max(minAxis,Math.floor(low/T)), a1=Math.min(maxAxis,Math.floor(high/T));
      const b0=Math.max(minOther,Math.floor(other/T)), b1=Math.min(maxOther,Math.floor((other+otherSize-eps)/T));
      const consider=(a,ch)=>{
        const start=a*T,end=start+T;
        const platform=axis===1&&oneWay&&!topo&&!nave&&delta>0&&ch==='='&&pos+size<=start+eps;
        if(!solido(ch)&&!platform)return;
        if(!platform&&pos<end-eps&&pos+size>start+eps){travel=0;return;}
        if(delta>0&&start>=pos+size-eps)travel=Math.min(travel,Math.max(0,start-(pos+size)));
        if(delta<0&&end<=pos+eps)travel=Math.max(travel,Math.min(0,end-pos));
      };
      for(let a=a0;a<=a1;a++)for(let b=b0;b<=b1;b++)consider(a,axis===0?L(a,b):L(b,a));
      // Bordas laterais são sólidas mesmo fora da altura do cenário (exceto nave).
      if(axis===0&&!nave){if(delta<0)travel=Math.max(travel,Math.min(0,-j.x));else travel=Math.min(travel,Math.max(0,g.w*T-j.x-j.w));}
      return travel;
    }
    function moverEixo(j, dx, dy) {
      const n=Math.max(1,Math.min(64,F.subpassos|0)),sx=dx/n,sy=dy/n;
      let bateuX=false,bateuY=false;
      const clear=(d,wanted)=>Math.abs(d-wanted)<1e-7;
      function tryOffset(axis,delta,offset) {
        const other=1-axis, k=other===0?'x':'y',dest=axis===0?'x':'y';
        if(!clear(sweepAxis(j,offset,other,false),offset))return false;
        const shifted={...j,[k]:j[k]+offset};
        if(!clear(sweepAxis(shifted,delta,axis),delta))return false;
        j[k]=shifted[k];j[dest]+=delta;return true;
      }
      for(let i=0;i<n;i++){
        if(sx){
          const d=sweepAxis(j,sx,0);
          if(clear(d,sx))j.x+=sx;
          else{
            let moved=false;
            if(!topo&&!nave&&j.chao&&F.degrau>0)for(let k=1;k<=Math.min(T,Math.round(F.degrau*T));k++){if(tryOffset(0,sx,-k)){moved=true;break;}}
            if(topo&&!moved&&F.folgaQuina>0)for(let k=1;k<=Math.min(T,F.folgaQuina);k++){if(tryOffset(0,sx,-k)||tryOffset(0,sx,k)){moved=true;break;}}
            if(!moved){j.x+=d;bateuX=true;}
          }
        }
        if(sy){
          const d=sweepAxis(j,sy,1);
          if(clear(d,sy))j.y+=sy;
          else{
            let moved=false;
            if((sy<0||topo)&&F.folgaQuina>0)for(let k=1;k<=Math.min(T,F.folgaQuina);k++){if(tryOffset(1,sy,-k)||tryOffset(1,sy,k)){moved=true;break;}}
            if(!moved){j.y+=d;bateuY=true;}
          }
        }
      }
      return {bateuX,bateuY};
    }

    function atualizarJogador(dt) {
      const j = st.j;
      if (op.robo) Object.assign(ent, op.robo(st.t, st, api) || {});
      if (nave) {
        const v = F.vel * 1.1;
        j.vx = (ent.dir - ent.esq) * v; j.vy = (ent.baixo - ent.cima) * v;
        moverEixo(j, j.vx * dt + (F.rolagem || 80) * dt, 0); moverEixo(j, 0, j.vy * dt);
        const boundedX=Math.max(st.cam.x+4,Math.min(j.x,st.cam.x+vistaW()-j.w-4)),boundedY=Math.max(0,Math.min(j.y,g.h*T-j.h));j.x+=sweepAxis(j,boundedX-j.x,0,false);j.y+=sweepAxis(j,boundedY-j.y,1,false);
        if (colide(j.x, j.y, j.w, j.h)) dano('parede');
        j.tiroT -= dt;
        if ((ent.acao || ent.pulo) && j.tiroT <= 0) { st.tiros.push({ x: j.x + j.w, y: j.y + j.h / 2 - 2, vx: 520 }); j.tiroT = 0.22; som('tiro'); disparar('tiro'); }
        j.pose = 'parado'; return;
      }
      if (topo) {
        const v = F.vel; let ax = ent.dir - ent.esq, ay = ent.baixo - ent.cima;
        if (ax && ay) { ax *= 0.7071; ay *= 0.7071; }
        j.vx = ax * v; j.vy = ay * v; if (ax) j.dir = Math.sign(ax);
        const lento = L(Math.floor((j.x + j.w / 2) / T), Math.floor((j.y + j.h / 2) / T)) === 'W' ? 0.5 : 1;
        moverEixo(j, j.vx * dt * lento, 0); moverEixo(j, 0, j.vy * dt * lento);
        j.pose = (ax || ay) ? 'andar' : 'parado';
        abrirPortas(j);
        return;
      }
      // plataforma e corredor
      let alvo = (ent.dir - ent.esq) * F.vel;
      if (corredor) alvo = F.vel;
      j.agachado = ent.baixo && j.chao;
      if (j.agachado) alvo *= 0.3;
      if (alvo !== 0) { if (!corredor) j.dir = Math.sign(alvo); const a = F.acel * (j.chao ? 1 : 0.75); j.vx += Math.sign(alvo - j.vx) * Math.min(Math.abs(alvo - j.vx), a * dt); }
      else { const a = F.atrito * (j.chao ? 1 : 0.4); j.vx -= Math.sign(j.vx) * Math.min(Math.abs(j.vx), a * dt); }
      const agua = L(Math.floor((j.x + j.w / 2) / T), Math.floor((j.y + j.h / 2) / T)) === 'W'; j.naAgua = agua;
      j.vy += F.gravidade * dt * (agua ? 0.35 : 1);
      if (!ent.pulo && j.vy < 0 && F.pulo_variavel) j.vy += F.gravidade * dt * 1.2; // solta o botão: pulo mais curto
      j.vy = Math.min(j.vy, agua ? 160 : F.velQueda);
      j.coiote = j.chao ? F.coiote : Math.max(0, j.coiote - dt);
      if (ent.pulo && !ent._puloAntes) j.guarda = F.guardaPulo + 0.0001; else j.guarda = Math.max(0, j.guarda - dt);
      ent._puloAntes = ent.pulo;
      if (j.guarda > 0) {
        if (j.chao || j.coiote > 0 || agua) { j.vy = -F.pulo * (agua ? 0.6 : 1); j.guarda = 0; j.coiote = 0; j.chao = false; j.pulosUsados = 0; som('pulo'); disparar('pulo'); }
        else if (j.pulosUsados < (F.pulosExtras | 0)) { j.vy = -F.pulo * 0.9; j.guarda = 0; j.pulosUsados++; som('pulo'); disparar('pulo'); }
      }
      const r1 = moverEixo(j, j.vx * dt, 0);
      if (r1.bateuX) j.vx = 0;
      const desciaOuParado = j.vy >= 0;
      const r2 = moverEixo(j, 0, j.vy * dt);
      if (r2.bateuY) { if (desciaOuParado) { j.chao = true; j.pulosUsados = 0; } j.vy = 0; }
      else j.chao = colide(j.x, j.y + 1, j.w, j.h) || (tocaUmaVia({ x: j.x, y: j.y + 1, w: j.w, h: j.h }, j.y) !== null);
      if (j.y > g.h * T + T * 3) { st.vidas--; registrar('caiu'); disparar('dano'); som('dano'); if (st.vidas <= 0) terminar(false, 'caiu no buraco'); else renascer(); }
      j.pose = j.agachado ? 'agachar' : !j.chao ? 'pulo' : Math.abs(j.vx) > 20 ? 'andar' : 'parado';
      if (j.inv > 0.9) j.pose = 'dano';
      abrirPortas(j);
    }

    function atualizarInimigos(dt) {
      const j = st.j;
      for (const e of st.inimigos) {
        if (!e.vivo) continue;
        if (nave || e.tipo === 'V') { const dx=e.vx*dt, moved=sweepAxis(e,dx,0,false);e.x+=moved;if(Math.abs(moved-dx)>1e-7)e.vx=-e.vx;const target=e.base+Math.sin(st.t*2+e.x*.02)*T*.8;e.y+=sweepAxis(e,target-e.y,1,false); }
        else if (topo) {
          const dx=e.vx*dt, moved=sweepAxis(e,dx,0);e.x+=moved;if(Math.abs(moved-dx)>1e-7)e.vx=-e.vx;
        } else {
          e.vy = Math.min(e.vy + F.gravidade * dt, 900);
          const nx = e.x + e.vx * dt;
          const frente = e.vx > 0 ? nx + e.w : nx; const borda = !solido(L(Math.floor(frente / T), Math.floor((e.y + e.h + 2) / T))) && L(Math.floor(frente / T), Math.floor((e.y + e.h + 2) / T)) !== '=';
          if(borda)e.vx=-e.vx;else{const dx=e.vx*dt,moved=sweepAxis(e,dx,0);e.x+=moved;if(Math.abs(moved-dx)>1e-7)e.vx=-e.vx;}
          const dy=e.vy*dt,movedY=sweepAxis(e,dy,1);e.y+=movedY;if(Math.abs(movedY-dy)>1e-7)e.vy=0;
        }
        // contato
        if (j.x < e.x + e.w && j.x + j.w > e.x && j.y < e.y + e.h && j.y + j.h > e.y) {
          if (!topo && !nave && j.vy > 0 && j.y + j.h - e.y < T * 0.5) { e.vivo = false; j.vy = -F.pulo * 0.6; st.pontos += 25 * st.combo; som('pisao'); particulas(e.x + e.w / 2, e.y, cores.E, 8); disparar('inimigo'); }
          else dano('inimigo');
        }
        for (const ti of st.tiros) if (!ti.morto && ti.x > e.x && ti.x < e.x + e.w && ti.y > e.y && ti.y < e.y + e.h) { ti.morto = true; e.vivo = false; st.pontos += 20; som('pisao'); particulas(e.x + e.w / 2, e.y + e.h / 2, cores.V, 8); disparar('inimigo'); }
      }
      st.tiros = st.tiros.filter(ti => { ti.x += ti.vx * dt; return !ti.morto && ti.x < st.cam.x + vistaW() + 40 && !solido(L(Math.floor(ti.x / T), Math.floor(ti.y / T))); });
    }

    function itensSobJogador() {
      const j = st.j;
      const x0 = Math.floor(j.x / T), x1 = Math.floor((j.x + j.w - 1) / T), y0 = Math.floor(j.y / T), y1 = Math.floor((j.y + j.h - 1) / T);
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) pegar(x, y);
    }

    const vistaW = () => canvas ? canvas.width : 640;
    const vistaH = () => canvas ? canvas.height : 360;

    function passo() {
      if (st.pausa || st.fim) return;
      const dt = PASSO;
      st.t += dt; st.quadros++;
      atualizarJogador(dt);
      atualizarInimigos(dt);
      itensSobJogador();
      const j = st.j; if (j.inv > 0) j.inv -= dt;
      if (st.comboT > 0) { st.comboT -= dt; if (st.comboT <= 0) st.combo = 1; }
      if (R.tempo > 0 && st.t >= R.tempo) { if (R.meta.tipo === 'tempo') terminar(true, 'sobreviveu'); else terminar(false, 'acabou o tempo'); }
      if (nave && j.x > g.w * T - T * 2) terminar(true, 'chegou ao fim');
      // roteiros dos blocos
      if (roteiro && roteiro.__cada) for (const c of roteiro.__cada) { if (Math.floor(st.t / c.n) !== Math.floor((st.t - dt) / c.n)) for (const f of c.fs) fiosRot.push({ g: f(api), espera: 0 }); }
      if (roteiro && roteiro.__teclas) for (const k in roteiro.__teclas) { const on = !!ent[k]; if (on && !ent['_r' + k]) for (const f of roteiro.__teclas[k]) fiosRot.push({ g: f(api), espera: 0 }); ent['_r' + k] = on; }
      for (let i = fiosRot.length - 1; i >= 0; i--) {
        const fio = fiosRot[i];
        if (fio.espera > 0) { fio.espera -= dt; continue; }
        let r; try { r = fio.g.next(); } catch (e) { registrar('erro_bloco:' + e.message); fiosRot.splice(i, 1); continue; }
        if (r.done) fiosRot.splice(i, 1); else if (typeof r.value === 'number') fio.espera = r.value;
      }
      // câmera
      if (nave) st.cam.x = Math.min(st.cam.x + (F.rolagem || 80) * dt, Math.max(0, g.w * T - vistaW()));
      else {
        const ax = j.x + j.w / 2 - vistaW() / 2, ay = j.y + j.h / 2 - vistaH() / 2;
        st.cam.x += (ax - st.cam.x) * Math.min(1, dt * 8); st.cam.y += (ay - st.cam.y) * Math.min(1, dt * 8);
        st.cam.x = Math.max(0, Math.min(st.cam.x, Math.max(0, g.w * T - vistaW()))); st.cam.y = Math.max(Math.min(0, g.h * T - vistaH()), Math.min(st.cam.y, Math.max(0, g.h * T - vistaH())));
      }
      if (st.tremor > 0) st.tremor -= dt;
      st.falas = st.falas.filter(f => (f.ate > st.t));
      st.particulas = st.particulas.filter(p => { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 600 * dt; p.v -= dt; return p.v > 0; });
    }

    function desenhar() {
      if (!cx) return;
      const W = vistaW(), H = vistaH();
      const gr = cx.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, fase.fundo || '#2a2b3d'); gr.addColorStop(1, fase.fundo2 || '#3b3550');
      cx.fillStyle = gr; cx.fillRect(0, 0, W, H);
      // fundo distante (parallax)
      cx.fillStyle = 'rgba(255,255,255,.05)';
      for (let i = 0; i < 8; i++) { const bx = ((i * 230 - st.cam.x * 0.3) % (W + 300) + W + 300) % (W + 300) - 150; cx.beginPath(); cx.arc(bx, H * 0.75, 90 + (i % 3) * 30, Math.PI, 0); cx.fill(); }
      cx.save();
      const tr = st.tremor > 0 ? (Math.random() - 0.5) * 6 : 0;
      cx.translate(Math.round(-st.cam.x + tr), Math.round(-st.cam.y));
      const x0 = Math.max(0, Math.floor(st.cam.x / T) - 1), x1 = Math.min(g.w, Math.ceil((st.cam.x + W) / T) + 1);
      const y0 = Math.max(0, Math.floor(st.cam.y / T) - 1), y1 = Math.min(g.h, Math.ceil((st.cam.y + H) / T) + 2);
      const lit=fase.appearance&&G.PlayerTexture&&G.PlayerSceneLight?G.PlayerSceneLight.tilePainter(G.PlayerTexture,fase.appearance,T):null;
      for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const ch = g.l[y][x]; if (ch !== '.' && ch !== ' ') { const recipe=G.PlayerTexture?.resolveTile(fase,ch,x,y),height=ch==='='?T*.28:T;if(lit&&'#B='.includes(ch)&&lit(cx,recipe,cores[ch],x*T,y*T,T,height))continue;if (!G.PlayerTexture || !G.PlayerTexture.drawTile(cx,recipe,x*T,y*T,T,height)) desenharLadrilho(cx, ch, x * T, y * T, T, cores, st.t); } }
      for (const e of st.inimigos) if (e.vivo) desenharSprite('inimigo', e.x, e.y, e.w, e.h, e.vx < 0 ? -1 : 1, 'andar', () => {
        cx.fillStyle = e.tipo === 'V' ? cores.V : cores.E; cx.beginPath(); cx.ellipse(e.x + e.w / 2, e.y + e.h * 0.6, e.w / 2, e.h * 0.42, 0, 0, 7); cx.fill();
        cx.fillStyle = '#fff'; cx.beginPath(); cx.arc(e.x + e.w * 0.35, e.y + e.h * 0.5, e.w * 0.1, 0, 7); cx.arc(e.x + e.w * 0.65, e.y + e.h * 0.5, e.w * 0.1, 0, 7); cx.fill();
        cx.fillStyle = '#2b2135'; cx.beginPath(); cx.arc(e.x + e.w * 0.35 + Math.sign(e.vx), e.y + e.h * 0.5, e.w * 0.05, 0, 7); cx.arc(e.x + e.w * 0.65 + Math.sign(e.vx), e.y + e.h * 0.5, e.w * 0.05, 0, 7); cx.fill();
      });
      cx.fillStyle = '#f3e3a0'; for (const ti of st.tiros) cx.fillRect(ti.x, ti.y, 10, 4);
      const j = st.j;
      if (!(j.inv > 0 && Math.floor(st.t * 10) % 2)) {
        if (nave) desenharSprite('jogador', j.x, j.y, j.w, j.h, 1, 'parado', () => {
          cx.fillStyle = P.corJogador || '#9fc5e8'; cx.beginPath(); cx.moveTo(j.x + j.w, j.y + j.h / 2); cx.lineTo(j.x, j.y); cx.lineTo(j.x + j.w * 0.25, j.y + j.h / 2); cx.lineTo(j.x, j.y + j.h); cx.closePath(); cx.fill();
          cx.fillStyle = '#f2cc60'; cx.fillRect(j.x - 6, j.y + j.h / 2 - 2, 6 + Math.random() * 4, 4);
        });
        else desenharSprite('jogador', j.x, j.y, j.w, j.h, j.dir, j.pose, () => desenharGato(cx, j.x - 2, j.y, j.w + 4, j.h, j.dir, j.pose, st.t, P.corJogador));
      }
      for (const p of st.particulas) { cx.globalAlpha = Math.max(0, p.v / 0.6); cx.fillStyle = p.cor; cx.fillRect(p.x, p.y, 3, 3); } cx.globalAlpha = 1;
      for (const f of st.falas) { // balão de fala dos blocos
        cx.font = '14px Segoe UI, sans-serif'; const tw = cx.measureText(f.texto).width + 16; const bx = j.x + j.w / 2 - tw / 2, by = j.y - 34;
        cx.fillStyle = '#f4ead2'; cx.beginPath(); if (cx.roundRect) cx.roundRect(bx, by, tw, 24, 8); else cx.rect(bx, by, tw, 24); cx.fill();
        cx.fillStyle = '#2b2135'; cx.fillText(f.texto, bx + 8, by + 17);
      }
      cx.restore();
      if(fase.appearance&&G.PlayerSceneLight)G.PlayerSceneLight.atmosphere2D(cx,fase.appearance,st.t,W,H,T,st.cam);
      if (!op.semHud && G.Hud) G.Hud.desenhar(cx, W, H, st, P.hud || {}, R);
      if (st.fim && !op.semCartaz) {
        cx.fillStyle = 'rgba(20,16,30,.6)'; cx.fillRect(0, 0, W, H);
        cx.fillStyle = '#f4ead2'; cx.font = '600 30px Segoe UI, sans-serif'; cx.textAlign = 'center';
        cx.fillText(st.fim.venceu ? 'Você venceu!' : 'Fim de jogo', W / 2, H / 2 - 10);
        cx.font = '16px Segoe UI, sans-serif'; cx.fillText(st.fim.motivo + ' · ' + st.pontos + ' pontos · Enter para jogar de novo', W / 2, H / 2 + 22); cx.textAlign = 'left';
      }
    }
    function desenharSprite(nome, x, y, w, h, dir, pose, padrao) {
      const conj = imgs[nome];
      const lista = conj && (conj[pose] && conj[pose].length ? conj[pose] : conj.parado);
      const im = lista && lista.length ? lista[Math.floor(st.t * 8) % lista.length] : null;
      if (im && im.complete && im.naturalWidth && im.naturalHeight) {
        const ar = im.naturalWidth / im.naturalHeight; const hh = h * 1.05, ww = hh * ar;
        cx.save(); cx.imageSmoothingEnabled = !(P.dimensao === 'pixel'); cx.translate(x + w / 2, y + h); cx.scale(dir < 0 ? -1 : 1, 1);
        cx.drawImage(im, -ww / 2, -hh, ww, hh); cx.restore();
      } else padrao();
    }

    // ---------------------------------------------------------------- laço e teclado
    let rodando = false, ult = 0, acum = 0, raf = 0;
    function laco(agora) {
      if (!rodando) return;
      const d = Math.min(0.25, (agora - ult) / 1000); ult = agora; acum += d;
      while (acum >= PASSO) { passo(); acum -= PASSO; }
      desenhar(); raf = requestAnimationFrame(laco);
    }
    const MAPA_TECLAS = { ArrowLeft: 'esq', KeyA: 'esq', ArrowRight: 'dir', KeyD: 'dir', ArrowUp: 'cima', KeyW: 'cima', ArrowDown: 'baixo', KeyS: 'baixo',
      Space: 'pulo', KeyZ: 'pulo', KeyX: 'acao', KeyJ: 'acao', KeyK: 'pulo' };
    function tecla(e, on) {
      const k = MAPA_TECLAS[e.code]; if (!k) { if (on && e.code === 'Enter' && st.fim && op.aoReiniciar) op.aoReiniciar(); if (on && e.code === 'KeyP') st.pausa = !st.pausa; return; }
      if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
      ent[k] = on; if (k === 'cima' && !topo && !nave) ent.pulo = on; e.preventDefault();
    }
    const kd = e => tecla(e, true), ku = e => tecla(e, false);

    const api = {
      estado: st, entrada: ent, fisica: F, regras: R, grade: g, tile: T, projeto: P,
      iniciar() { if (rodando) return; rodando = true; if (!op.headless) { addEventListener('keydown', kd); addEventListener('keyup', ku); ult = performance.now(); raf = requestAnimationFrame(laco); if (P.sons && P.sons.musica) Sons.tocarMusica(P.sons.semente, P.sons.estilo); } disparar('comecar'); },
      parar() { rodando = false; cancelAnimationFrame(raf); removeEventListener('keydown', kd); removeEventListener('keyup', ku); Sons.pararMusica(); },
      passo, desenhar, disparar, registrar,
      definirRoteiro(r) { roteiro = r; },
      pressionar(k, on) { ent[k] = on; },
      // ações usadas pelos blocos
      acoes: {
        mover(dx) { moverEixo(st.j, dx, 0); },
        moverPara(dir, n) { const j = st.j; const dx = dir === 'esquerda' ? -n : dir === 'direita' ? n : 0, dy = dir === 'cima' ? -n : dir === 'baixo' ? n : 0; if (dx) j.dir = Math.sign(dx); moverEixo(j, dx, 0); moverEixo(j, 0, dy); },
        pular(forca) { const j = st.j; if (topo || nave) return; j.vy = -(forca || F.pulo); j.chao = false; som('pulo'); },
        pontos(n) { st.pontos += n; },
        vida(n) { st.vidas += n; if (st.vidas <= 0) terminar(false, 'acabaram as vidas'); },
        dizer(texto, seg) { st.falas = [{ texto: String(texto).slice(0, 60), ate: st.t + (seg || 2) }]; registrar('disse:' + texto); },
        som(nome) { som(nome); },
        gravidade(v) { F.gravidade = v; },
        velocidade(v) { F.vel = v; },
        pulo(v) { F.pulo = v; },
        pulosExtras(n) { F.pulosExtras = n; },
        irInicio() { renascer(); },
        vencer() { terminar(true, 'os blocos mandaram vencer'); },
        perder() { terminar(false, 'os blocos mandaram perder'); },
        tremer() { st.tremor = 0.3; },
        corFundo(c) { fase.fundo = c; },
        corJogador(c) { P.corJogador = c; },
      },
      sensor: {
        noChao: () => !!st.j.chao, pontos: () => st.pontos, vidas: () => st.vidas, moedas: () => st.moedas, tempo: () => st.t,
        tecla: (k) => !!ent[k], tocandoInimigo: () => st.inimigos.some(e => e.vivo && Math.abs(e.x - st.j.x) < T && Math.abs(e.y - st.j.y) < T),
      },
    };
    if (op.roteiroDe) roteiro = op.roteiroDe(api);
    return api;
  }

  G.Motor = { criar, Sons, desenharGato, desenharLadrilho, coracao, CORES_PADRAO, FISICA_PADRAO, REGRAS_PADRAO, SOLIDOS, grade };
})(typeof window !== 'undefined' ? window : globalThis);
