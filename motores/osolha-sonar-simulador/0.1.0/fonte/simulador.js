// OS - Olha Sonar — SIMULADOR do radar de som (mesmo formato de linha que o Arduino manda). Claude, 08/12/2026.
// Serve à tela (modo simulado, aulas, calibração) e ao gerar_testes.mjs (arquivos de teste em TESTES\).
// Cena em mm, vista de cima: o sensor fica em (0,0) olhando para +Y; ângulo do servo 0° = esquerda, 90° = frente, 180° = direita.
// Física simplificada e honesta: feixe de ~15°, eco mais forte quando a face está de frente, ruído, eco que some,
// e "fantasma" (eco que bate em duas superfícies e volta com o dobro da distância).

export const OBJETOS = {
  parede: 'Parede / placa lisa', caixa: 'Caixa', cilindro: 'Cilindro (copo, garrafa, cano)', esfera: 'Bola',
  canto: 'Canto (duas paredes)', papel: 'Folha de papel (eco fraco)', pessoa: 'Pessoa / objeto macio',
};

export const CENAS = {
  vazio: {nome: 'Mesa vazia', sobre: 'Nada na frente: serve para gravar o fundo (máscara).', objs: []},
  placa300: {nome: 'Placa a 300 mm', sobre: 'Teste padrão da calibração: placa lisa bem de frente a 300 mm.', objs: [{t: 'parede', x1: -150, y1: 300, x2: 150, y2: 300}]},
  placa500: {nome: 'Placa a 500 mm', sobre: 'Segunda distância da calibração.', objs: [{t: 'parede', x1: -200, y1: 500, x2: 200, y2: 500}]},
  poste: {nome: 'Poste fino na frente', sobre: 'Cano fino reto à frente: acha o zero do servo e a largura do feixe.', objs: [{t: 'cilindro', x: 0, y: 400, r: 10}]},
  copo_caixa: {nome: 'Copo + caixa', sobre: 'Um cilindro à esquerda e uma caixa à direita.', objs: [{t: 'cilindro', x: -140, y: 320, r: 35}, {t: 'caixa', x: 150, y: 380, w: 120, h: 80, ang: 15}]},
  tres: {nome: 'Três objetos e o fundo', sobre: 'Garrafa, caixa inclinada e bola, com parede no fundo.', objs: [{t: 'cilindro', x: -180, y: 260, r: 40}, {t: 'caixa', x: 60, y: 330, w: 90, h: 90, ang: 30}, {t: 'esfera', x: 220, y: 220, r: 45}, {t: 'parede', x1: -500, y1: 620, x2: 500, y2: 620}]},
  canto: {nome: 'Canto da sala', sobre: 'Duas paredes em V: o radar vê o canto e às vezes um fantasma.', objs: [{t: 'canto', x: 0, y: 450, a: 300}]},
  inclinada: {nome: 'Placa inclinada 40°', sobre: 'A placa lisa inclinada joga o som para o lado: quase some (espelho).', objs: [{t: 'parede', x1: -120, y1: 260, x2: 120, y2: 460}]},
  papel: {nome: 'Folha de papel', sobre: 'Papel em pé a 250 mm: eco fraco, às vezes some.', objs: [{t: 'papel', x1: -100, y1: 250, x2: 100, y2: 250}]},
  duas_folhas: {nome: 'Duas folhas encostadas', sobre: 'Duas folhas a 2 mm uma da outra: o HC-SR04 vê uma só (prova do limite do equipamento).', objs: [{t: 'papel', x1: -100, y1: 250, x2: 100, y2: 250}, {t: 'papel', x1: -100, y1: 252, x2: 100, y2: 252}]},
  pessoa: {nome: 'Pessoa de pé', sobre: 'Objeto macio: absorve parte do som, eco espalhado.', objs: [{t: 'pessoa', x: 60, y: 900, r: 170}]},
  bagunca: {nome: 'Mesa bagunçada', sobre: 'Sete objetos de tipos variados para testar a separação.', objs: [
    {t: 'cilindro', x: -260, y: 300, r: 30}, {t: 'cilindro', x: -120, y: 420, r: 20}, {t: 'caixa', x: 40, y: 260, w: 60, h: 60, ang: 0}, {t: 'esfera', x: 180, y: 380, r: 35},
    {t: 'caixa', x: 300, y: 250, w: 80, h: 40, ang: -25}, {t: 'papel', x1: -60, y1: 560, x2: 120, y2: 540}, {t: 'parede', x1: -600, y1: 760, x2: 600, y2: 760}]},
};

// erros escondidos do equipamento simulado (a calibração tem de achá-los)
export const ERROS_PADRAO = {offset_mm: 18, ganho: 1.03, servo_deg: 4, temp_c: 21.4};
export const somVel = t => 331.3 + 0.606 * t;            // m/s

function rand(s) { let x = s >>> 0 || 1; return () => { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; return ((x >>> 0) % 1e6) / 1e6; }; }
function gauss(r) { return Math.sqrt(-2 * Math.log(r() + 1e-9)) * Math.cos(2 * Math.PI * r()); }

// superfícies da cena como segmentos com "dureza" (quanto devolvem de som)
export function superficies(cena) {
  const S = [];
  const seg = (x1, y1, x2, y2, d, obj) => S.push({x1, y1, x2, y2, d, obj});
  cena.objs.forEach((o, i) => {
    if (o.t === 'parede' || o.t === 'papel') seg(o.x1, o.y1, o.x2, o.y2, o.t === 'papel' ? .25 : 1, i);
    else if (o.t === 'caixa') {
      const a = (o.ang || 0) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), w = o.w / 2, h = o.h / 2;
      const p = [[-w, -h], [w, -h], [w, h], [-w, h]].map(([x, y]) => [o.x + x * c - y * s, o.y + x * s + y * c]);
      for (let k = 0; k < 4; k++) seg(...p[k], ...p[(k + 1) % 4], .95, i);
    } else if (o.t === 'canto') {
      seg(o.x - o.a / 2, o.y - o.a / 2, o.x, o.y, 1, i); seg(o.x, o.y, o.x + o.a / 2, o.y - o.a / 2, 1, i);
    } else {
      const n = 36, d = o.t === 'pessoa' ? .35 : o.t === 'esfera' ? .6 : .85;
      for (let k = 0; k < n; k++) { const a1 = 2 * Math.PI * k / n, a2 = 2 * Math.PI * (k + 1) / n; seg(o.x + o.r * Math.cos(a1), o.y + o.r * Math.sin(a1), o.x + o.r * Math.cos(a2), o.y + o.r * Math.sin(a2), d, i); }
    }
  });
  return S;
}
function raio(S, dx, dy) {          // primeiro toque do raio que sai de (0,0)
  let best = null;
  for (const s of S) {
    const ex = s.x2 - s.x1, ey = s.y2 - s.y1, den = dx * ey - dy * ex; if (Math.abs(den) < 1e-9) continue;
    const t = (s.x1 * ey - s.y1 * ex) / den, u = (s.x1 * dy - s.y1 * dx) / den;
    if (t > 1 && u >= 0 && u <= 1 && (!best || t < best.t)) {
      const L = Math.hypot(ex, ey), nx = -ey / L, ny = ex / L, cosi = Math.abs(nx * dx + ny * dy);
      best = {t, s, cosi};
    }
  }
  return best;
}

/** Um pulso: devolve {dist (mm, primeiro eco ou -1), env (64 amostras 0..255 até alcance), ecos:[{d,forca,obj,fantasma}]} */
export function pulso(cena, panDeg, {erros = ERROS_PADRAO, feixe = 15, alcance = 1200, semente = 1, S = null} = {}) {
  S = S || superficies(cena);
  const r = rand(semente * 7919 + Math.round(panDeg * 13));
  const ang = (panDeg + erros.servo_deg) * Math.PI / 180;          // servo com zero errado
  const ecos = [];
  const n = 15;
  for (let k = 0; k < n; k++) {
    const off = (k / (n - 1) - .5) * feixe * Math.PI / 180, a = ang + off;
    const dx = -Math.cos(a), dy = Math.sin(a);                         // 0° = esquerda (-X), 90° = frente (+Y)
    const h = raio(S, dx, dy); if (!h || h.t > alcance) continue;
    const peso = Math.exp(-((off / (feixe * Math.PI / 360)) ** 2) * 1.2);
    let f = h.s.d * peso * Math.pow(h.cosi, 4) * (300 / Math.max(120, h.t)) ** 1.2;
    if (h.s.d < .5) f += h.s.d * peso * .15;                           // macio espalha um pouco para todo lado
    ecos.push({d: h.t, forca: f, obj: h.s.obj, fantasma: false});
    if (h.cosi > .97 && h.s.d > .8 && 2 * h.t < alcance) ecos.push({d: 2 * h.t, forca: f * .18, obj: h.s.obj, fantasma: true});   // ida e volta duas vezes
  }
  const env = new Array(64).fill(0);
  for (const e of ecos) { const i = Math.round(e.d / alcance * 63); for (let j = -2; j <= 2; j++) { const q = i + j; if (q >= 0 && q < 64) env[q] += e.forca * 255 * Math.exp(-j * j / 1.5); } }
  for (let i = 0; i < 64; i++) env[i] = Math.max(0, Math.min(255, Math.round(env[i] + 6 + gauss(r) * 3)));
  const limiar = 0.06;
  const vale = ecos.filter(e => e.forca > limiar).sort((a, b) => a.d - b.d)[0];
  let dist = -1;
  if (vale && r() > .03) dist = Math.round((vale.d * erros.ganho + erros.offset_mm + gauss(r) * 2.5) * (somVel(erros.temp_c) / somVel(20)));
  if(!Number.isFinite(dist)||dist<0)dist=-1;
  return {dist, env, ecos};
}

/** Varredura inteira em linhas do protocolo: OS,seq,pan,tilt,tempC,dist[,E,env hex] */
export function varredura(cena, {de = 0, ate = 180, passo = 2, tilt = 0, equip = 'E0', semente = 1, erros = ERROS_PADRAO, seq0 = 0} = {}) {
  // Evita travamento por passo zero/negativo ou volume excessivo.
  if (![de, ate, passo, tilt, semente].every(Number.isFinite) ||
      de < 0 || ate > 180 || de > ate || passo <= 0 ||
      tilt < -180 || tilt > 180 || !Number.isSafeInteger(seq0) || seq0 < 0 ||
      !['E0', 'E1'].includes(equip)) throw new RangeError('Parâmetros de varredura inválidos');
  const total = Math.floor((ate - de) / passo + 1e-10) + 1;
  if (total > 10001 || !Number.isSafeInteger(seq0 + total - 1))
    throw new RangeError('Varredura excede o limite de amostras ou sequência');
  if(!erros||![erros.offset_mm,erros.ganho,erros.servo_deg,erros.temp_c].every(Number.isFinite)||erros.ganho<=0||somVel(erros.temp_c)<=0)throw new RangeError('Perfil de erros inválido');
  const S = superficies(cena), linhas = [];
  let seq = seq0;
  for (let i = 0; i < total; i++) {
    const p = Math.min(ate, de + i * passo);
    const q = pulso(cena, p, {erros, semente, S});
    let l = `OS,${seq++},${p},${tilt},${erros.temp_c.toFixed(1)},${q.dist}`;
    if (equip === 'E1') l += ',E,' + q.env.map(v => v.toString(16).padStart(2, '0')).join('');
    linhas.push(l);
  }
  return linhas;
}

/** Validação estrita do protocolo legado OS; retorno null para quadros inválidos.
 * E0: distância; E1: envelope de 64 bytes. Não confundir ausência de eco (-1) com zero.
 */
export function lerLinha(l) {
  if (typeof l !== 'string' || l.length > 512) return null;
  const p = l.trim().split(',');
  if (p[0] !== 'OS' || ![6, 8].includes(p.length)) return null;
  if (!/^\d+$/.test(p[1]) ||
      !p.slice(2, 6).every(v => /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(v))) return null;
  const o = {seq: +p[1], pan: +p[2], tilt: +p[3], temp: +p[4], dist: +p[5]};
  if (!Number.isSafeInteger(o.seq) || !Object.values(o).every(Number.isFinite) ||
      o.pan < 0 || o.pan > 180 || Math.abs(o.tilt) > 180 ||
      (o.dist < 0 && o.dist !== -1)) return null;
  if (p.length === 8) {
    if (p[6] !== 'E' || !/^[0-9a-fA-F]{128}$/.test(p[7])) return null;
    o.env = p[7].match(/../g).map(h => parseInt(h, 16));
  }
  return o;
}
