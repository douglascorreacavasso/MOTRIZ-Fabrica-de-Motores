// ASTRAL V2 · previsões por trânsitos (Claude, 02/12/2026). Janela pedida pelo doug: 01/01/2026 a 30/06/2027 (não mais longe).
// Para cada dia calcula o céu (Sol a Plutão + Lua) ao meio-dia de Brasília e mede, por área da vida, os trânsitos sobre os
// pontos natais que REPRESENTAM aquela área (planetas na casa, regentes da casa, significadores naturais e ângulos), mais o
// planeta lento passando pela casa, retrogradações e lunações/eclipses. Cada nota guarda os motivos (qual trânsito, qual casa).
// Regras astrológicas clássicas: trígono/sextil favorecem, quadratura/oposição tensionam, conjunção depende do planeta;
// Júpiter/Vênus benéficos, Saturno/Marte maléficos (Saturno em aspecto fluente dá solidez). É leitura simbólica, não garantia.
'use strict';
(() => {
  const E = window.Efem, M = window.Mapa, n360 = E.n360;
  const INICIO = '2026-01-01', FIM = '2027-06-30';
  const AREAS = [
    { id: 'amor', nome: 'Amor e relacionamento', curto: 'Amor', casas: [5, 7], sig: ['ven', 'lua'], icone: '♡' },
    { id: 'trabalho', nome: 'Trabalho e carreira', curto: 'Trabalho', casas: [10, 6], sig: ['sat', 'sol', 'mc'], icone: '◆' },
    { id: 'dinheiro', nome: 'Dinheiro', curto: 'Dinheiro', casas: [2, 8], sig: ['ven', 'jup'], icone: '¤' },
    { id: 'saude', nome: 'Saúde e energia', curto: 'Saúde', casas: [6, 1], sig: ['mar', 'sol', 'asc'], icone: '✚' },
    { id: 'identidade', nome: 'Identidade e corpo', curto: 'Identidade', casas: [1], sig: ['asc', 'sol'], icone: '☉' },
    { id: 'comunicacao', nome: 'Comunicação e estudos', curto: 'Estudos', casas: [3], sig: ['mer'], icone: '✎' },
    { id: 'lar', nome: 'Lar e família', curto: 'Família', casas: [4], sig: ['lua', 'ic'], icone: '⌂' },
    { id: 'criatividade', nome: 'Criatividade, filhos e lazer', curto: 'Criatividade', casas: [5], sig: ['sol', 'ven'], icone: '✦' },
    { id: 'parcerias', nome: 'Parcerias e sócios', curto: 'Parcerias', casas: [7], sig: ['ven', 'dsc'], icone: '∞' },
    { id: 'transformacao', nome: 'Transformação e recursos compartilhados', curto: 'Transformação', casas: [8], sig: ['plu', 'mar'], icone: '♇' },
    { id: 'viagens', nome: 'Viagens, estudos superiores e espiritualidade', curto: 'Viagens', casas: [9], sig: ['jup'], icone: '➶' },
    { id: 'amizades', nome: 'Amizades e grupos', curto: 'Amizades', casas: [11], sig: ['ura', 'jup'], icone: '⁂' },
    { id: 'inconsciente', nome: 'Inconsciente e vida interior', curto: 'Interior', casas: [12], sig: ['net', 'lua'], icone: '☾' },
  ];
  const TR = ['sol', 'lua', 'mer', 'ven', 'mar', 'jup', 'sat', 'ura', 'net', 'plu'];
  const PESO = { plu: 3, net: 2.5, ura: 2.5, sat: 2.6, jup: 2.4, mar: 1.3, sol: .9, ven: .9, mer: .7, lua: .25 };
  const ORBE = { plu: 1.5, net: 1.5, ura: 1.5, sat: 1.8, jup: 2, mar: 2, sol: 2, ven: 2, mer: 1.8, lua: 4 };
  const MAIORES = M.ASPECTOS.filter(a => a.maior);
  function qualidade(pl, tipo) {
    const ben = ['jup', 'ven'].includes(pl), mal = ['sat', 'mar'].includes(pl), ger = ['ura', 'net', 'plu'].includes(pl);
    if (tipo === 'trig' || tipo === 'sext') return ben ? 1.2 : pl === 'sat' ? .7 : ger ? .6 : .8;
    if (tipo === 'conj') return ben ? 1.1 : pl === 'sol' ? .5 : (pl === 'mer' || pl === 'lua') ? .2 : mal ? -.8 : pl === 'plu' ? -.7 : -.35;
    return ben ? -.35 : mal ? -1.1 : ger ? -.9 : -.6;   // quadratura e oposição
  }
  const NA_CASA = { jup: .9, ven: .45, sol: .3, mer: .1, lua: 0, sat: -.7, mar: -.2, ura: -.25, net: -.25, plu: -.35 };
  const fmtD = d => `${String(d.getUTCDate()).padStart(2, '0')}/${String(d.getUTCMonth() + 1).padStart(2, '0')}/${d.getUTCFullYear()}`;
  const iso = d => d.toISOString().slice(0, 10);
  const nomeAsp = id => M.ASPECTOS.find(a => a.id === id).nome.toLowerCase();
  const NOME = id => ({ ic: 'Fundo do Céu', dsc: 'Descendente' }[id] || M.NOMES[id] || id);

  // pontos natais que representam cada área
  function significadores(m, area) {
    const lon = { ...Object.fromEntries(m.pontos.map(p => [p.id, p.lon])), ic: n360(m.por.mc.lon + 180), dsc: n360(m.por.asc.lon + 180) };
    const s = new Map();
    const add = (id, w, porque) => { if (lon[id] == null || id === 'lil') return; const v = s.get(id); if (!v || v.w < w) s.set(id, { id, lon: lon[id], w, porque }); };
    area.sig.forEach(id => add(id, .8, 'significador natural'));
    area.casas.forEach(c => {
      const ca = m.casas[c - 1]; add(ca.regente, 1, `regente da casa ${c}`);
      ca.ocupantes.forEach(id => add(id, 1.1, `natal na casa ${c}`));
      if (c === 1) add('asc', 1.2, 'cúspide da casa 1'); if (c === 10) add('mc', 1.2, 'cúspide da casa 10');
      if (c === 4) add('ic', 1.1, 'cúspide da casa 4'); if (c === 7) add('dsc', 1.1, 'cúspide da casa 7');
    });
    return [...s.values()];
  }

  const cache = new Map();
  function calcular(m, ini = INICIO, fim = FIM) {
    const chave = m.jd + '|' + m.por.asc.lon.toFixed(4) + '|' + ini + '|' + fim;
    if (cache.has(chave)) return cache.get(chave);
    const d0 = new Date(ini + 'T15:00:00Z'), d1 = new Date(fim + 'T15:00:00Z'), dias = Math.round((d1 - d0) / 864e5) + 1;
    const sigs = Object.fromEntries(AREAS.map(a => [a.id, significadores(m, a)]));
    // céu dia a dia (lon e velocidade pela diferença entre dias; +1 dia no fim)
    const ceu = [];
    for (let i = -1; i <= dias; i++) {
      const jd = E.jdDe(d0.getUTCFullYear(), d0.getUTCMonth() + 1, d0.getUTCDate(), 15) + i, jt = E.jdTT(jd), c = {};
      TR.forEach(id => c[id] = E.lonCorpo(id, jt)); c.nod = E.lonCorpo('nod', jt); ceu.push({ jd, c });
    }
    const vel = (i, id) => { const d = ((ceu[i + 1].c[id] - ceu[i - 1].c[id] + 540) % 360) - 180; return d / 2; };
    const out = { inicio: ini, fim, dias: [], areas: AREAS, sigs };
    for (let k = 1; k <= dias; k++) {
      const dia = new Date(d0.getTime() + (k - 1) * 864e5), c = ceu[k].c, notas = {}, motivos = {};
      // lunação do dia (Lua cruzando 0° ou 180° do Sol entre ontem e hoje) e eclipse (perto do nodo)
      const elo = i => n360(ceu[i].c.lua - ceu[i].c.sol), e0 = elo(k - 1), e1 = elo(k);
      let lunacao = null;
      if (e1 < e0) lunacao = 'nova'; else if (e0 < 180 && e1 >= 180) lunacao = 'cheia';
      let eclipse = false;
      if (lunacao) { const dn = M.dif(c.sol, c.nod); eclipse = dn < 16 || dn > 164; }
      for (const area of AREAS) {
        let s = 0; const mv = [];
        for (const tid of TR) {
          const v = vel(k, tid), tl = c[tid];
          for (const sg of sigs[area.id]) {
            const d = M.dif(tl, sg.lon);
            for (const asp of MAIORES) {
              const orb = Math.abs(d - asp.ang), lim = ORBE[tid]; if (orb > lim) continue;
              const fz = Math.cos((orb / lim) * Math.PI / 2), q = qualidade(tid, asp.id), val = q * PESO[tid] * sg.w * fz;
              s += val;
              const d2 = M.dif(tl + v * .5, sg.lon);
              mv.push({ v: val, tipo: 'aspecto', tr: tid, asp: asp.id, natal: sg.id, orbe: orb, porque: sg.porque, aplic: Math.abs(d2 - asp.ang) < orb, retro: v < 0 });
            }
          }
          // planeta passando pela casa da área (só os lentos pesam; rápidos pouco)
          const casaT = E.casaDe(tl, m.cus);
          if (area.casas.includes(casaT) && tid !== 'lua') {
            const w = (['jup', 'sat', 'ura', 'net', 'plu'].includes(tid) ? 1 : .35) * NA_CASA[tid];
            if (w) { s += w; mv.push({ v: w, tipo: 'casa', tr: tid, casa: casaT, retro: v < 0 }); }
          }
        }
        // retrogradações
        const rv = { mer: { comunicacao: -.7, trabalho: -.25, dinheiro: -.2 }, ven: { amor: -.7, parcerias: -.6, dinheiro: -.35 }, mar: { saude: -.4, trabalho: -.3 } };
        for (const [pl, efeitos] of Object.entries(rv)) if (vel(k, pl) < 0 && efeitos[area.id]) { s += efeitos[area.id]; mv.push({ v: efeitos[area.id], tipo: 'retro', tr: pl }); }
        // lunações e eclipses na casa da área
        if (lunacao) {
          const casaL = E.casaDe(c.lua, m.cus);
          if (area.casas.includes(casaL)) {
            const w = (lunacao === 'nova' ? .6 : -.2) * (eclipse ? 2.6 : 1) * (eclipse && lunacao === 'cheia' ? 1.4 : 1);
            s += w; mv.push({ v: w, tipo: eclipse ? 'eclipse' : 'lunacao', fase: lunacao, casa: casaL });
          }
        }
        notas[area.id] = Math.round(Math.tanh(s / 3.2) * 100);
        motivos[area.id] = mv.sort((a, b) => Math.abs(b.v) - Math.abs(a.v)).slice(0, 6);
      }
      out.dias.push({ data: iso(dia), br: fmtD(dia), notas, motivos, lunacao, eclipse, ceu: c });
    }
    // suavização de 7 dias para períodos
    for (const area of AREAS) {
      const v = out.dias.map(d => d.notas[area.id]);
      out.dias.forEach((d, i) => { let s = 0, n = 0; for (let j = Math.max(0, i - 3); j <= Math.min(v.length - 1, i + 3); j++) { s += v[j]; n++; } (d.suave = d.suave || {})[area.id] = Math.round(s / n); });
    }
    out.periodos = Object.fromEntries(AREAS.map(a => [a.id, periodos(out, a.id)]));
    cache.set(chave, out);
    return out;
  }

  // trechos seguidos bons (≥ +25) ou difíceis (≤ −25) da curva suavizada, com pico e motivo principal
  function periodos(P, area, lim = 25) {
    const res = []; let cur = null;
    P.dias.forEach((d, i) => {
      const v = d.suave[area], tipo = v >= lim ? 'bom' : v <= -lim ? 'dificil' : null;
      if (tipo && cur && cur.tipo === tipo) { cur.fim = i; if (Math.abs(v) > Math.abs(cur.pico)) { cur.pico = v; cur.iPico = i; } }
      else { if (cur) res.push(cur); cur = tipo ? { tipo, ini: i, fim: i, pico: v, iPico: i } : null; }
    });
    if (cur) res.push(cur);
    return res.filter(p => p.fim - p.ini >= 2).map(p => {
      const cont = new Map();
      for (let i = p.ini; i <= p.fim; i++) P.dias[i].motivos[area].forEach(x => { if (Math.sign(x.v) === (p.tipo === 'bom' ? 1 : -1)) { const k = chaveMotivo(x); cont.set(k, (cont.get(k) || 0) + Math.abs(x.v)); } });
      const top = [...cont.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k]) => k);
      return { tipo: p.tipo, ini: P.dias[p.ini].data, fim: P.dias[p.fim].data, iniBr: P.dias[p.ini].br, fimBr: P.dias[p.fim].br, pico: p.pico, picoBr: P.dias[p.iPico].br, motivos: top, dias: p.fim - p.ini + 1 };
    });
  }
  function chaveMotivo(x) {
    if (x.tipo === 'aspecto') return `${NOME(x.tr)} em ${nomeAsp(x.asp)} com seu ${NOME(x.natal)} natal (${x.porque})`;
    if (x.tipo === 'casa') return `${NOME(x.tr)} passando pela sua casa ${x.casa} (${window.Textos.CASA[x.casa].tema})`;
    if (x.tipo === 'retro') return `${NOME(x.tr)} retrógrado no céu`;
    if (x.tipo === 'eclipse') return `eclipse ${x.fase === 'nova' ? 'solar (Lua nova)' : 'lunar (Lua cheia)'} na sua casa ${x.casa}`;
    if (x.tipo === 'lunacao') return `Lua ${x.fase} na sua casa ${x.casa}`;
    return '';
  }
  function motivoTexto(x) { return chaveMotivo(x) + (x.tipo === 'aspecto' ? ` · orbe ${x.orbe.toFixed(1)}°${x.aplic ? ', se aproximando' : ', se afastando'}` : ''); }

  // agregações: por semana (segunda a domingo), por mês e por trimestre
  function agrupar(P, area, modo) {
    const g = new Map();
    P.dias.forEach(d => {
      const dt = new Date(d.data + 'T12:00:00Z'); let k, rot;
      if (modo === 'mes') { k = d.data.slice(0, 7); rot = MESES[dt.getUTCMonth()] + ' ' + dt.getUTCFullYear(); }
      else if (modo === 'tri') { const t = Math.floor(dt.getUTCMonth() / 3); k = dt.getUTCFullYear() + '-T' + (t + 1); rot = `${['jan–mar', 'abr–jun', 'jul–set', 'out–dez'][t]} ${dt.getUTCFullYear()}`; }
      else { const seg = new Date(dt.getTime() - ((dt.getUTCDay() + 6) % 7) * 864e5); k = iso(seg); rot = 'semana de ' + fmtD(seg).slice(0, 5); }
      if (!g.has(k)) g.set(k, { chave: k, rotulo: rot, soma: 0, n: 0, melhor: d, pior: d });
      const x = g.get(k); x.soma += d.notas[area]; x.n++;
      if (d.notas[area] > x.melhor.notas[area]) x.melhor = d; if (d.notas[area] < x.pior.notas[area]) x.pior = d;
    });
    return [...g.values()].map(x => ({ ...x, media: Math.round(x.soma / x.n) }));
  }
  const MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
  const rotNota = v => v >= 45 ? 'muito favorável' : v >= 18 ? 'favorável' : v > -18 ? 'neutro / misto' : v > -45 ? 'desafiador' : 'muito desafiador';
  const diaDe = (P, dataIso) => P.dias.find(d => d.data === dataIso);
  function proximoBom(P, area, aPartir) { return P.periodos[area].find(p => p.tipo === 'bom' && p.fim >= aPartir) || null; }
  function proximoRuim(P, area, aPartir) { return P.periodos[area].find(p => p.tipo === 'dificil' && p.fim >= aPartir) || null; }
  function mediaEntre(P, area, ini, fim) { const l = P.dias.filter(d => d.data >= ini && d.data <= fim); return l.length ? Math.round(l.reduce((s, d) => s + d.notas[area], 0) / l.length) : null; }
  // motivos mais fortes num intervalo
  function motivosEntre(P, area, ini, fim, sinal = 0, n = 3) {
    const cont = new Map();
    P.dias.filter(d => d.data >= ini && d.data <= fim).forEach(d => d.motivos[area].forEach(x => { if (!sinal || Math.sign(x.v) === sinal) { const k = motivoTexto(x).split(' · ')[0]; cont.set(k, (cont.get(k) || 0) + x.v); } }));
    return [...cont.entries()].sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, n).map(([k, v]) => ({ texto: k, v }));
  }
  // áreas de carreira: signo do MC, planetas na 10 e na 6, regente do MC
  function carreira(m) {
    const T = window.Textos, mc = m.por.mc, reg = m.por[M.REGENTE[mc.signo]];
    const c10 = m.casas[9].ocupantes, c6 = m.casas[5].ocupantes;
    const campos = [T.SG[mc.signo].prof];
    if (reg) campos.push(T.SG[reg.signo].prof);
    c10.forEach(id => { const p = m.por[id]; if (p) campos.push(T.SG[p.signo].prof); });
    const lista = [...new Set(campos.join(', ').split(',').map(s => s.trim()))].slice(0, 9);
    return { mc, regente: reg, c10, c6, lista };
  }
  window.Previsao = { AREAS, INICIO, FIM, calcular, agrupar, periodos, rotNota, diaDe, proximoBom, proximoRuim, mediaEntre, motivosEntre, motivoTexto, chaveMotivo, carreira, MESES, fmtD, NOME };
})();
