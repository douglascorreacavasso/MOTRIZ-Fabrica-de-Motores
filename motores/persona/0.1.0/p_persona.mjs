/** Máscara facetada de papel: uma gaiola de pontos do rosto (testa, sobrancelha, olho, maçã, focinho, queixo) que cada bicho deforma.
 *  Orelha, chifre, juba e presa nascem de uma faceta ou de uma borda que já existe, com os MESMOS vértices: nada fica solto nem atravessado. */
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], nor = a => Math.hypot(...a), uni = a => mul(a, 1 / (nor(a) || 1)), mix = (a, b, t) => add(mul(a, 1 - t), mul(b, t));
const RAD = Math.PI / 180, ERRO = m => { throw new Error(m); };
const PADRAO = { largura: 20, altura: 23, fundo: 1, focinho: { comprimento: 4.5, largura: 1, altura: 1, desce: 0, ponta: .55 }, nariz: 1, testa: 0, sobrancelha: 0, maca: 1, queixo: 1, maxilar: 1, olho: { largura: 3.6, altura: 2.2, inclina: 8, distancia: 7 }, orelha: null, chifre: null, juba: null, presas: 0, bico: false, cores: {} };
const f = (comprimento, largura = 1, altura = 1, desce = 0, ponta = .55) => ({ comprimento, largura, altura, desce, ponta }), ol = (largura, altura, inclina, distancia = 7) => ({ largura, altura, inclina, distancia });
export const BICHOS = {
  gato: { nome: 'Gato', focinho: f(2.6, .95, .85, .2, .7), nariz: .75, queixo: .8, maca: 1.05, olho: ol(3.8, 2.4, 14), orelha: { tipo: 'pontuda', altura: 7, abre: 2, frente: .5 }, cores: { base: '#4b5563', focinho: '#e5e7eb', dentro: '#f9a8d4', nariz: '#f472b6', testa: '#374151' } },
  raposa: { nome: 'Raposa', focinho: f(7.5, .8, .85, 1.4, .42), nariz: .8, queixo: .72, maca: 1.12, olho: ol(3.7, 2, 20), orelha: { tipo: 'pontuda', altura: 8.5, abre: 2.2, frente: .4 }, cores: { base: '#ea6a12', bochecha: '#f7f3ea', focinho: '#f28a35', queixo: '#fbf7ef', dentro: '#3b2a20', nariz: '#1c1917' } },
  lobo: { nome: 'Lobo', focinho: f(7.8, .98, 1, .9, .55), nariz: 1.05, testa: .4, sobrancelha: .8, queixo: .85, maca: 1.1, olho: ol(3.6, 1.9, 18), orelha: { tipo: 'pontuda', altura: 7.2, abre: 1.4, frente: .3 }, presas: 1, cores: { base: '#6b7280', testa: '#3f4650', bochecha: '#c5cad1', focinho: '#aab0b9', queixo: '#e5e7eb', dentro: '#c5cad1', nariz: '#111827' } },
  urso: { nome: 'Urso', focinho: f(4.6, 1.25, 1.05, .3, .8), nariz: 1.35, testa: 1, queixo: 1.05, maca: 1.05, olho: ol(3.4, 2.2, 4), orelha: { tipo: 'redonda', altura: 4.6, abre: 1.2, frente: .2 }, cores: { base: '#8b5a2b', focinho: '#d6b088', dentro: '#5b3716', nariz: '#1c1410' } },
  panda: { nome: 'Panda', focinho: f(3.4, 1.15, .95, .2, .85), nariz: 1.1, testa: 1.2, queixo: 1.08, maca: 1.12, olho: ol(3.4, 2.6, -12), orelha: { tipo: 'redonda', altura: 4.4, abre: 1.4, frente: .2 }, cores: { base: '#f8fafc', olhos: '#1f2937', dentro: '#111827', orelha: '#111827', nariz: '#111827' } },
  coelho: { nome: 'Coelho', focinho: f(2.6, 1.05, 1, .2, .85), nariz: .7, queixo: .85, maca: 1.02, testa: .5, olho: ol(3.5, 2.7, 4), orelha: { tipo: 'longa', altura: 15, abre: 1.2, frente: .2 }, cores: { base: '#f3efe9', dentro: '#f5b5c3', nariz: '#ec7f98', focinho: '#ffffff' } },
  porco: { nome: 'Porco', focinho: f(4.6, 1.3, 1.1, -.4, 1.25), nariz: 1.9, queixo: 1.1, maca: 1.15, testa: .5, olho: ol(3.4, 2.2, 2), orelha: { tipo: 'caida', altura: 5.5, abre: 2.2, frente: 3.2 }, cores: { base: '#f4a6b8', focinho: '#f7b9c7', dentro: '#d97891', nariz: '#e07f97' } },
  tigre: { nome: 'Tigre', focinho: f(4.2, 1.2, 1, .4, .8), nariz: 1.1, testa: .6, sobrancelha: .4, queixo: 1, maca: 1.12, olho: ol(3.7, 2, 14), orelha: { tipo: 'redonda', altura: 4.4, abre: 1.6, frente: .2 }, presas: 1, cores: { base: '#f08a1d', testa: '#1f1a17', bochecha: '#fff7ea', focinho: '#fff7ea', queixo: '#fff7ea', dentro: '#fff7ea', nariz: '#c2546a' } },
  leao: { nome: 'Leão', focinho: f(5, 1.2, 1.05, .6, .75), nariz: 1.2, testa: .5, sobrancelha: .6, queixo: 1.05, maca: 1, olho: ol(3.6, 2, 10), orelha: { tipo: 'redonda', altura: 4, abre: 1.6, frente: .3 }, juba: { altura: 6.5, dentes: 2 }, cores: { base: '#e0a03a', focinho: '#f3d08a', queixo: '#f7e2b5', juba: '#8a4b12', juba2: '#b4651b', dentro: '#8a4b12', nariz: '#3b2314' } },
  cervo: { nome: 'Cervo', focinho: f(7, .82, .9, 1.2, .7), nariz: 1, queixo: .72, maca: .98, olho: ol(3.5, 2.3, 8), orelha: { tipo: 'pontuda', altura: 6, abre: 5.5, frente: .6 }, chifre: { tipo: 'galhada', comprimento: 17, abre: 7, tras: 2, grossura: .75 }, cores: { base: '#a8703c', focinho: '#d9b083', queixo: '#ead5b8', dentro: '#ead5b8', nariz: '#2a1a10', chifre: '#6b4a2b' } },
  touro: { nome: 'Touro', focinho: f(6.4, 1.25, 1.15, 1, .95), nariz: 1.5, testa: .8, sobrancelha: .8, queixo: .95, maca: 1, olho: ol(3.5, 2, 10), orelha: { tipo: 'pontuda', altura: 2.8, abre: 5.5, frente: .6 }, chifre: { tipo: 'curvo', comprimento: 14, abre: 9, tras: -1, grossura: .8 }, cores: { base: '#4a2f22', focinho: '#c9a084', dentro: '#c9a084', nariz: '#2a1812', chifre: '#efe3c8' } },
  dragao: { nome: 'Dragão', focinho: f(8, 1.1, 1, .6, .7), nariz: 1.2, testa: .6, sobrancelha: 1.6, queixo: .9, maca: 1.15, olho: ol(3.8, 1.7, 24), chifre: { tipo: 'curvo', comprimento: 16, abre: 4, tras: 9, grossura: .55 }, juba: { altura: 4.5, dentes: 1 }, presas: 1.2, cores: { base: '#15803d', testa: '#166534', focinho: '#22a355', queixo: '#a3e635', chifre: '#f1e5bf', juba: '#b91c1c', juba2: '#dc2626', nariz: '#0f5132' } },
  coruja: { nome: 'Coruja', focinho: f(3.6, .6, .8, 2.6, .12), bico: true, nariz: .4, testa: .3, sobrancelha: 1.1, queixo: .85, maca: 1.1, olho: ol(3.8, 3.4, 6), orelha: { tipo: 'pontuda', altura: 4.4, abre: 2.4, frente: .4 }, cores: { base: '#8d6a45', olhos: '#ecd9b8', bochecha: '#c9a876', dentro: '#5a3f26', focinho: '#f0a72e', nariz: '#d98a12' } },
  corvo: { nome: 'Corvo e médico da peste', focinho: f(16, .72, .8, 4.5, .1), bico: true, nariz: .4, testa: .2, queixo: .7, maca: .95, olho: ol(3.6, 3.2, 0), cores: { base: '#2b2f3a', focinho: '#454b5a', nariz: '#1a1d25', olhos: '#5a6172' } },
  oni: { nome: 'Oni', focinho: f(2.2, 1.35, .9, -.2, 1.1), nariz: 1.5, testa: .9, sobrancelha: 1.8, queixo: 1.12, maca: 1.12, olho: ol(3.8, 1.7, 20), chifre: { tipo: 'reto', comprimento: 9, abre: 1.8, tras: -1, grossura: .75 }, presas: 2, cores: { base: '#b91c1c', testa: '#991b1b', nariz: '#7f1d1d', chifre: '#f3e3b3', presa: '#fffbeb' } },
  caveira: { nome: 'Caveira', focinho: f(1.5, 1.2, 1.15, -.3, 1), nariz: 1.4, testa: 1.6, sobrancelha: .9, queixo: .85, maca: .92, maxilar: .82, olho: ol(4.2, 3.4, -6), cores: { base: '#f3efe2', olhos: '#d9d2bd', nariz: '#26231c', queixo: '#e6dfca' } },
  anubis: { nome: 'Anúbis', focinho: f(9.5, .72, .8, 1.5, .55), nariz: .9, queixo: .66, maca: .92, olho: ol(3.8, 1.8, 16), orelha: { tipo: 'longa', altura: 14, abre: 1.6, frente: .3 }, cores: { base: '#1f2430', olhos: '#d4a017', dentro: '#d4a017', nariz: '#0b0d12', focinho: '#2b3242' } },
  unicornio: { nome: 'Unicórnio', focinho: f(8.5, .92, 1.05, 2.4, .85), nariz: 1.1, queixo: .75, maca: .92, olho: ol(3.5, 2.4, 6), orelha: { tipo: 'pontuda', altura: 5.5, abre: 1, frente: .4 }, chifre: { tipo: 'unico', comprimento: 14, tras: -4, grossura: .8 }, cores: { base: '#fbf7ff', focinho: '#f6dff0', dentro: '#f3b6dc', nariz: '#e79ac7', chifre: '#f5c542' } },
};
/** Cada faceta da metade direita, com a região a que pertence. A outra metade é o espelho exato. */
const METADE = [
  ['testa', 'M1 M2 C1'], ['testa', 'C1 M2 F1'], ['testa', 'C1 F1 T1'], ['testa', 'M2 M3 BI'], ['testa', 'M2 BI F1'], ['base', 'F1 BI BP'], ['base', 'F1 BP BO'], ['base', 'F1 BO T1'], ['base', 'T1 BO S1'], ['focinho', 'M3 M4 BI'],
  ['olhos', 'BI E1 BP'], ['olhos', 'E1 E2 BP'], ['olhos', 'BP E2 BO'], ['olhos', 'BO E2 E3'], ['olhos', 'BO E3 K'], ['olhos', 'E3 E4 K'], ['olhos', 'E4 U1 K'], ['olhos', 'BI M4 E1'], ['olhos', 'M4 E4 E1'], ['olhos', 'M4 U1 E4'],
  ['base', 'S1 BO K'], ['base', 'S1 K S2'], ['focinho', 'M4 M5 U1'], ['focinho', 'U1 M5 U2'], ['focinho', 'M5 M6 N1'], ['focinho', 'M5 N1 U2'], ['nariz', 'N1 M6 M7'], ['focinho', 'N1 M7 M8'], ['focinho', 'N1 M8 L1'], ['focinho', 'U2 N1 L1'],
  ['bochecha', 'U1 U2 K'], ['bochecha', 'K U2 CK'], ['bochecha', 'U2 L1 CK'], ['bochecha', 'K CK S2'], ['bochecha', 'S2 CK J1'], ['queixo', 'M8 M9 J3'], ['queixo', 'M8 J3 L1'], ['queixo', 'L1 J3 CK'], ['bochecha', 'CK J3 J2'], ['bochecha', 'CK J2 J1'], ['queixo', 'M9 M10 J3'], ['queixo', 'M10 J2 J3'],
].map(([g, s]) => [g, s.split(' ')]);
const BORDA = ['M1', 'C1', 'T1', 'S1', 'S2', 'J1', 'J2', 'M10'];
function pontos(p) {
  const X = p.largura / 20.4, Y = p.altura / 22.7, Fo = p.focinho, w = Fo.largura, h = Fo.altura, z0 = 4.6, tz = z0 + Fo.comprimento, d = -Fo.desce, pt = Fo.ponta, nz = p.nariz, q = p.queixo, mx = p.maxilar, k = p.maca, tt = p.testa, sb = p.sobrancelha, meio = t => z0 + Fo.comprimento * t;
  const P = {
    M1: [0, 12.3 + .3 * tt, -3.6], C1: [4.9, 12 + .2 * tt, -4.4], M2: [0, 8.6 + .4 * tt, 2.7 + .7 * tt], F1: [4.1, 7.9 + .3 * tt, 1.9 + .5 * tt], T1: [8.4, 7.2, -3], M3: [0, 4.3, 4.4 + .25 * tt], BI: [1.75, 3.5 + .1 * sb, 4.9 + .5 * sb], BP: [4.9, 4.3 + .35 * sb, 4.2 + .6 * sb], BO: [7.7, 3.3 + .3 * sb, 1.5 + .3 * sb], S1: [9.9, 2.4, -3.2], M4: [0, 1.0, 4.7],
    K: [6.7 * k, -2.1, 3.1], S2: [10.2 * k, -2.4, -2.6], U1: [1.95 * (w + 1) / 2, -1.2, 4.7], M5: [0, -1.3 + .3 * h + d * .3, meio(.45) + .5 * h], U2: [2.5 * w * (.55 + .45 * Math.max(pt, .4)), -3.5 + d * .45, meio(.42)], M6: [0, -2.7 + .3 * h + d, tz], N1: [2.3 * w * pt * (.55 + .45 * nz), -3.1 - .1 * nz + .3 * h + d, tz - .45], M7: [0, -3.4 - .95 * nz + d, tz - .15], M8: [0, -5.5 - .55 * h + d * .9, meio(.66)], L1: [3.1 * w * (.7 + .3 * pt), -5.6 - .4 * h + d * .35, meio(.16) - .5],
    CK: [6 * k * (.6 + .4 * mx), -5.4, 2.2], M9: [0, -8.3 - .5 * h, 4.2 + Fo.comprimento * .13], J3: [2.7 * q, -8.7 - .4 * h, 2.9 + Fo.comprimento * .05], M10: [0, -10.8, -.6], J2: [5 * q, -9.6, -1.8], J1: [8.5 * q * mx * .5 + 8.5 * mx * .5, -6.6, -2.8],
  };
  // olho: retângulo exato num plano que acompanha o rosto, na distância certa entre as pupilas
  const o = p.olho, g = 26 * RAD, u0 = [Math.cos(g), 0, -Math.sin(g)], c = o.inclina * RAD, u = add(mul(u0, Math.cos(c)), [0, Math.sin(c), 0]), v = add(mul(u0, -Math.sin(c)), [0, Math.cos(c), 0]), e = [o.distancia / 2 + .95, 1.0, 3.75], pe = (a, b) => add(e, add(mul(u, a * o.largura / 2 / X), mul(v, b * o.altura / 2 / Y)));
  P.E1 = pe(-1, 1); P.E2 = pe(1, 1); P.E3 = pe(1, -1); P.E4 = pe(-1, -1);
  // a sobrancelha e a maçã abrem espaço quando o olho é grande ou muito inclinado
  for (const [a, b] of [['BP', 'E1'], ['BP', 'E2'], ['BO', 'E2'], ['BI', 'E1']]) P[a][1] = Math.max(P[a][1], P[b][1] + (a === 'BP' ? 1.1 : a === 'BI' ? .9 : .35)); P.K[1] = Math.min(P.K[1], P.E3[1] - 1.3, P.E4[1] - 1.3); P.U1[1] = Math.min(P.U1[1], P.E4[1] - .9); P.BO[0] = Math.max(P.BO[0], P.E2[0] + .9);
  for (const n in P) P[n] = [P[n][0] * X, P[n][1] * Y, (P[n][2] + 3) * p.fundo - 3];
  return P;
}
/** Junta por nome: o mesmo nome é o mesmo vértice, em qualquer peça. */
class Malha {
  constructor() { this.V = []; this.F = []; this.g = []; this.id = new Map(); }
  v(n, p) { if (!this.id.has(n)) { this.id.set(n, this.V.length); this.V.push(p); } return this.id.get(n); }
  face(g, a, b, c) { this.F.push([a, b, c]); this.g.push(g); }
  tira(a, b, c) { const k = this.F.findIndex(q => q.includes(a) && q.includes(b) && q.includes(c)); if (k < 0) ERRO('faceta não encontrada'); const f = this.F[k]; this.F.splice(k, 1); this.g.splice(k, 1); return f; }
}
function orelha(m, p, s, n) {
  const o = p.orelha, id = q => m.id.get(q + s), V = q => m.V[id(q)], sx = s === 'd' ? 1 : -1, [c, a, b] = o.tipo === 'abano' ? ['T1', 'BO', 'S1'] : ['C1', 'F1', 'T1'], f = m.tira(id(c), id(a), id(b)), C = V(c), A = V(a), B = V(b), base = mul(add(add(A, B), C), 1 / 3), alto = o.altura, ab = o.abre * sx, tr = o.frente; let aro;
  if (o.tipo === 'pontuda') aro = [add(base, [ab, alto + 1, tr])];
  else if (o.tipo === 'redonda') aro = [[-.85, .72, 0], [-.05, 1, .1], [.9, .55, .1]].map(q => add(base, [sx * (q[0] * alto * .62) + ab * q[1], alto * q[1] + .6, tr]));
  else if (o.tipo === 'longa') aro = [[-1.35, .5], [-.5, 1], [1.2, .55]].map(q => add(base, [sx * q[0] * 1.25 + ab * q[1], alto * q[1], tr - 1.2 * q[1]]));
  else if (o.tipo === 'caida') aro = [add(base, [sx * -.6, alto * .62, 1.4]), add(base, [ab, alto * .28, tr + 2.2])];
  else if (o.tipo === 'abano') aro = [[.35, .75, -.6], [1, .85, -1], [1.15, -.1, -1], [.6, -.9, -.6]].map(q => add(base, [sx * q[0] * alto, q[1] * alto, q[2] * 2]));
  else ERRO("'orelha.tipo' precisa ser pontuda, redonda, longa, caida ou abano");
  const R = [id(a), ...aro.map((q, i) => m.v(`o${i}${s}`, q)), id(b)], topo = aro.reduce((a, b) => add(a, b), [0, 0, 0]).map(v => v / aro.length), D = m.v('od' + s, add(mix(mix(A, B, .5), topo, o.tipo === 'pontuda' ? .28 : .4), [0, 0, -1.1])), Q = m.v('oq' + s, add(mix(mix(C, mix(A, B, .5), .3), topo, .45), [0, 0, -1.5]));
  for (let i = 0; i + 1 < R.length; i++) { m.face('dentro', D, R[i], R[i + 1]); m.face('orelha', Q, R[i + 1], R[i]); }
  m.face('dentro', D, id(b), id(a)); m.face('orelha', Q, id(a), id(c)); m.face('orelha', Q, id(c), id(b));
}
/** Encolhe uma faceta e faz crescer dela um tubo que afina seguindo o caminho. */
function haste(m, tri, nome, cam, g, gros, fecha = .02) {
  const f = m.tira(...tri), gi = m.F.length, P = f.map(i => m.V[i]), c = mul(add(add(P[0], P[1]), P[2]), 1 / 3); let ant = P.map((q, i) => m.v(`${nome}b${i}`, mix(c, q, gros)));
  for (let i = 0; i < 3; i++) { const j = (i + 1) % 3; m.face('testa', f[i], f[j], ant[j]); m.face('testa', f[i], ant[j], ant[i]); }
  const n0 = uni(cruz(sub(P[1], P[0]), sub(P[2], P[0]))), an = []; let base = ant.map(i => sub(m.V[i], c)), dir = n0;
  for (let k = 0; k < cam.length; k++) {
    const q = add(c, cam[k].p), t = uni(sub(k + 1 < cam.length ? add(c, cam[k + 1].p) : q, k ? add(c, cam[k - 1].p) : c)), ei = cruz(dir, t), s = nor(ei), co = dot(dir, t);
    if (s > 1e-6) { const e = mul(ei, 1 / s); base = base.map(b => add(add(mul(b, co), mul(cruz(e, b), s)), mul(e, dot(e, b) * (1 - co)))); } dir = t;
    if (k === cam.length - 1) { const z = m.v(`${nome}p`, q); for (let i = 0; i < 3; i++) m.face(g, ant[i], ant[(i + 1) % 3], z); break; }
    const nv = base.map((b, i) => m.v(`${nome}${k}_${i}`, add(q, mul(b, cam[k].r)))); for (let i = 0; i < 3; i++) { const j = (i + 1) % 3; m.face(g, ant[i], ant[j], nv[j]); m.face(g, ant[i], nv[j], nv[i]); an.push([ant[i], ant[j], nv[j], k, i]); } ant = nv;
  }
  return an;
}
function chifre(m, p, s) {
  const o = p.chifre, sx = s === 'd' ? 1 : -1, L = o.comprimento, id = q => m.id.get(/^M/.test(q) ? q : q + s), r = t => 1 - .72 * t; let cam;
  if (o.tipo === 'reto') cam = [{ p: [sx * o.abre * .45, L * .5, -o.tras * .5], r: r(.5) }, { p: [sx * o.abre, L, -o.tras] }];
  else if (o.tipo === 'curvo') cam = [.28, .55, .8, 1].map(t => ({ p: [sx * o.abre * Math.sin(t * 1.75), o.tras > 3 ? L * .8 * Math.sin(t * 1.25) : L * (.12 * t + .62 * t * t * t) + 1.2 * t, -o.tras * (o.tras > 3 ? t * t : t)], r: r(t) }));
  else if (o.tipo === 'galhada') cam = [.2, .45, .72, 1].map(t => ({ p: [sx * (1 + o.abre * Math.sin(t * 1.5)), L * t, -o.tras * t], r: r(t * .8) }));
  else ERRO("'chifre.tipo' precisa ser reto, curvo, galhada ou unico");
  // o chifre sai reto da testa e só depois faz a curva
  { const t = [id('M2'), id('F1'), id('C1')].map(i => m.V[i]); let n = uni(cruz(sub(t[1], t[0]), sub(t[2], t[0]))); if (n[2] < 0) n = mul(n, -1); n = uni(add(n, [sx * .35, o.tras > 3 ? .7 : .25, 0])); const q = mul(n, 1.5 * o.grossura + .5); cam = [{ p: q, r: .94 }, ...cam.map(c => ({ ...c, p: add(c.p, mul(q, .8)) }))]; }
  const an = haste(m, [id('M2'), id('F1'), id('C1')], 'h' + s, cam, 'chifre', .62 * o.grossura);
  if (o.tipo === 'galhada') [[2, [.6, 3.0, 3.6]], [3, [2.8, 3.0, 1.4]]].forEach(([k, d], j) => {   // pontas laterais nascem da faceta mais virada para fora
    const seg = an.filter(a => a[3] === k), pts = [...new Set(seg.flatMap(a => a.slice(0, 3)))].map(i => m.V[i]), eixo = mul(pts.reduce(add), 1 / pts.length), c = seg.map(a => { const t = [a[0], a[1], a[2]], P = t.map(i => m.V[i]); let n = uni(cruz(sub(P[1], P[0]), sub(P[2], P[0]))); if (dot(n, sub(P[0], eixo)) < 0) n = mul(n, -1); return [dot(n, uni([sx * d[0], 0, d[2]])), t]; }).sort((a, b) => b[0] - a[0])[0][1], f = m.tira(...c), P = f.map(i => m.V[i]), z = m.v(`g${j}${s}`, add(mul(add(add(P[0], P[1]), P[2]), 1 / 3), [sx * d[0], d[1], d[2]])); for (let i = 0; i < 3; i++) m.face('chifre', f[i], f[(i + 1) % 3], z); });
}
/** Peça central: abre um losango numa aresta do meio do rosto e faz crescer dele um tubo de 4 lados, sempre simétrico. */
function central(m, nome, a, b, k, cam, gros, g, tampa = false) {
  const I = q => m.id.get(q), A = m.V[I(a)], B = m.V[I(b)], K = m.V[I(k + 'd')]; m.tira(I(a), I(b), I(k + 'd')); m.tira(I(a), I(b), I(k + 'e'));
  const y = mix(A, B, .5), l = mix(y, K, Math.min(.62, .5 * gros)), a1 = m.v(nome + 'a', mix(A, B, .1)), d1 = m.v(nome + 'd', mix(A, B, .9)), R = m.v(nome + 'r', l), E = m.v(nome + 'l', [-l[0], l[1], l[2]]), W = l[0], H = nor(sub(A, B)) * .4;
  for (const [x, q] of [[R, 'd'], [E, 'e']]) { const kk = I(k + q); m.face(REG[k] ?? 'base', I(a), a1, x); m.face(REG[k] ?? 'base', I(a), x, kk); m.face(REG[k] ?? 'base', x, d1, kk); m.face(REG[k] ?? 'base', d1, I(b), kk); }
  let ant = [a1, R, d1, E], up = uni(sub(A, B));
  cam.forEach((c, i) => {
    const q = add(y, c.p), t = uni(sub(i + 1 < cam.length ? add(y, cam[i + 1].p) : q, i ? add(y, cam[i - 1].p) : y)); up = uni(sub(up, mul(t, dot(up, t))));
    if (i === cam.length - 1 && !tampa) { const z = m.v(nome + 'p', q); for (let j = 0; j < 4; j++) m.face(g, ant[j], ant[(j + 1) % 4], z); return; }
    const nv = [add(q, mul(up, H * c.r)), add(q, [W * c.r, 0, 0]), add(q, mul(up, -H * c.r)), add(q, [-W * c.r, 0, 0])].map((v, j) => m.v(`${nome}${i}_${j}`, v));
    // diagonais espelhadas, para os dois lados ficarem iguais
    [[0, 1, 1], [1, 2, 0], [2, 3, 1], [3, 0, 0]].forEach(([j, z, d]) => { if (d) { m.face(g, ant[j], ant[z], nv[z]); m.face(g, ant[j], nv[z], nv[j]); } else { m.face(g, ant[j], ant[z], nv[j]); m.face(g, ant[z], nv[z], nv[j]); } });
    ant = nv; if (i === cam.length - 1) { m.face('nariz', nv[0], nv[1], nv[2]); m.face('nariz', nv[0], nv[2], nv[3]); }
  });
}
const REG = { BI: 'testa', C1: 'testa', N1: 'focinho', J3: 'queixo' };
function juba(m, p) {
  const o = p.juba, B = [...BORDA.map(n => m.id.get(/^M/.test(n) ? n : n + 'd')), ...BORDA.slice(1, -1).reverse().map(n => m.id.get(n + 'e'))], N = B.length; let k = 0;
  for (let i = 0; i < N; i++) {
    const a = B[i], b = B[(i + 1) % N]; if (p.orelha && (i === 1 || i === N - 2)) continue; const A = m.V[a], C = m.V[b], c = mul(add(A, C), .5), fo = uni([c[0], c[1] - .5, 0]), cim = c[1] > 9 ? .75 : 1, z = m.v('jp' + i, add(c, add(mul(fo, o.altura * cim * (i % 2 ? 1 : .86)), [0, 0, -1.6]))), r = m.v('jr' + i, add(c, add(mul(fo, o.altura * .22), [0, 0, 1.0]))), g = Math.min(i, N - 1 - i) % 2 ? 'juba2' : 'juba'; m.face(g, a, r, b); m.face(g, a, z, r); m.face(g, r, z, b); k++;
  }
}
/** Todas as facetas viradas para fora, espalhando a partir da testa pelas arestas comuns. */
function orientar(m) {
  const ar = new Map(); m.F.forEach((q, i) => q.forEach((a, k) => { const b = q[(k + 1) % 3], c = a < b ? a + '_' + b : b + '_' + a; (ar.get(c) ?? ar.set(c, []).get(c)).push(i); })); const f0 = m.F.findIndex(q => q.every(i => m.V[i][1] > 2) && q.includes(m.id.get('M2'))), n = q => cruz(sub(m.V[q[1]], m.V[q[0]]), sub(m.V[q[2]], m.V[q[0]])); if (n(m.F[f0])[2] < 0) m.F[f0].reverse(); const feito = new Set([f0]), fila = [f0];
  while (fila.length) { const i = fila.pop(), q = m.F[i]; for (let k = 0; k < 3; k++) { const a = q[k], b = q[(k + 1) % 3]; for (const j of ar.get(a < b ? a + '_' + b : b + '_' + a)) if (!feito.has(j)) { const r = m.F[j]; if (r.some((x, z) => x === a && r[(z + 1) % 3] === b)) r.reverse(); feito.add(j); fila.push(j); } } }
  return { soltas: m.F.length - feito.size, demais: [...ar.values()].filter(x => x.length > 2).length, borda: [...ar.values()].filter(x => x.length === 1).length, ar };
}
/** Duas facetas se atravessam? Testa cada lado de uma contra a outra. */
function cruza(A, B) {
  const lado = (T, U) => { const n = cruz(sub(U[1], U[0]), sub(U[2], U[0])), L = nor(n); if (L < 1e-9) return false; for (let i = 0; i < 3; i++) { const a = T[i], b = T[(i + 1) % 3], da = dot(n, sub(a, U[0])) / L, db = dot(n, sub(b, U[0])) / L; if (da * db >= -1e-10 || Math.min(Math.abs(da), Math.abs(db)) < 1e-6) continue; const q = mix(a, b, da / (da - db)); let ok = true; for (let k = 0; k < 3; k++) if (dot(n, cruz(sub(U[(k + 1) % 3], U[k]), sub(q, U[k]))) / L < 1e-5) ok = false; if (ok) return true; } return false; };
  return lado(A, B) || lado(B, A);
}
export function conferir(V, F) {
  const cx = F.map(f => { const P = f.map(i => V[i]); return [0, 1, 2].map(k => [Math.min(...P.map(q => q[k])), Math.max(...P.map(q => q[k]))]); }), at = []; let ang = 180, are = 0;
  F.forEach((f, i) => { const P = f.map(q => V[q]); are += nor(cruz(sub(P[1], P[0]), sub(P[2], P[0]))) / 2; for (let k = 0; k < 3; k++) ang = Math.min(ang, Math.acos(Math.max(-1, Math.min(1, dot(uni(sub(P[(k + 1) % 3], P[k])), uni(sub(P[(k + 2) % 3], P[k])))))) / RAD); for (let j = 0; j < i; j++) { if (cx[i].some((c, k) => c[0] > cx[j][k][1] || c[1] < cx[j][k][0])) continue; const co = f.filter(q => F[j].includes(q)).length; if (co < 2 && cruza(P, F[j].map(q => V[q]))) at.push([j, i]); } });
  return { atravessando: at, menor_angulo: ang, area: are };
}
export function gerar(bicho, ajuste = {}) {
  const b = typeof bicho === 'string' ? BICHOS[bicho] ?? ERRO(`'bicho' precisa ser ${Object.keys(BICHOS).join(', ')}`) : bicho ?? {}, p = structuredClone({ ...PADRAO, ...b }); for (const o of [ajuste]) for (const k in o) p[k] = o[k] && typeof o[k] === 'object' && !Array.isArray(o[k]) && p[k] ? { ...p[k], ...o[k] } : o[k];
  const P = pontos(p), m = new Malha(); for (const [g, t] of METADE) { const c = t.map(n => m.v(/^M/.test(n) ? n : n + 'd', P[n])); m.face(g, ...c); const e = t.map(n => m.v(/^M/.test(n) ? n : n + 'e', /^M/.test(n) ? P[n] : [-P[n][0], P[n][1], P[n][2]])); m.face(g, ...e.reverse()); }
  if (p.orelha) for (const s of 'de') orelha(m, p, s);
  if (p.chifre?.tipo === 'unico') { const o = p.chifre; central(m, 'u', 'M2', 'M3', 'BI', [[0, .5, .75], [0, 1, 3 - o.tras]].map(([, t, z]) => ({ p: [0, o.comprimento * t, z === .75 ? (3 - o.tras) * .5 : z], r: .5 })), o.grossura, 'chifre');
  } else if (p.chifre) for (const s of 'de') chifre(m, p, s);
  // peças do meio do rosto: chifre no focinho, tromba ou nariz comprido, crista e barbicha
  if (p.chifreNasal) central(m, 'n', 'M5', 'M6', 'N1', [{ p: [0, p.chifreNasal * .5, .8], r: .55 }, { p: [0, p.chifreNasal, -.6] }], 1, 'chifre');
  if (p.tromba) { const t = p.tromba, L = t.comprimento, a0 = (t.sobe ?? 0) * RAD, q = [0, 0, 0], cam = []; for (let k = 1; k <= 5; k++) { const a = a0 - (t.desce ?? 60) * RAD * Math.min(1, k / 4); q[1] += Math.sin(a) * L / 5; q[2] += Math.cos(a) * L / 5; cam.push({ p: [...q], r: 1 - (1 - (t.ponta ?? .6)) * k / 5 }); } central(m, 't', 'M6', 'M7', 'N1', cam, t.grossura ?? 1, 'tromba', true); }
  if (p.crista) { const h = p.crista.altura, n = p.crista.pontas ?? 3; [['M2', 'M3', 'BI', .8], ['M1', 'M2', 'C1', 1]].slice(p.chifre?.tipo === 'unico' ? 1 : 0).slice(0, n).forEach(([a, b, k, e], i) => central(m, 'c' + i, a, b, k, [{ p: [0, h * e * (i ? 1 : .8), i ? -.6 : h * .35] }], .75, 'crista')); }
  if (p.barba) central(m, 'b', 'M9', 'M10', 'J3', [{ p: [0, -p.barba * .5, .6], r: .7 }, { p: [0, -p.barba, 0] }], 1.1, 'barba');
  if (p.juba) juba(m, p);
  if (p.presas) for (const s of 'de') { const sx = s === 'd' ? 1 : -1, k = Math.abs(p.presas), i = q => m.id.get(/^M/.test(q) ? q : q + s), f = m.tira(i('M8'), i('J3'), i('L1')), Q = f.map(q => m.V[q]), c = add(mul(m.V[i('L1')], .55), add(mul(m.V[i('M8')], .25), mul(m.V[i('J3')], .2))), n = f.map((_, j) => m.v(`d${j}${s}`, mix(c, Q[j], .24))), cima = p.presaCima ?? p.presas > 1.5 ? 1 : -1, t = m.v('dp' + s, add(c, [sx * .2, cima * 1.5 * k, 1.3])); for (let j = 0; j < 3; j++) { const z = (j + 1) % 3; m.face('queixo', f[j], f[z], n[z]); m.face('queixo', f[j], n[z], n[j]); m.face('presa', n[j], n[z], t); } }
  const o = orientar(m), usados = [...new Set(m.F.flat())].sort((a, b) => a - b), nv = new Map(usados.map((q, i) => [q, i])), V = usados.map(i => m.V[i]), F = m.F.map(q => q.map(i => nv.get(i))), C = { base: '#d9c7a8', presa: '#fffdf5', ...p.cores }, pad = { testa: 'base', olhos: 'base', bochecha: 'base', focinho: 'base', queixo: 'base', nariz: 'focinho', orelha: 'base', dentro: 'orelha', chifre: 'base', juba: 'base', juba2: 'juba', crista: 'juba', tromba: 'focinho', barba: 'juba', presa: 'base' }, cor = g => C[g] ?? cor(pad[g]);
  return { nome: p.nome ?? 'Máscara', V, F, regiao: m.g, cores: m.g.map(cor), topo: o, param: p, olhos: ['d', 'e'].map(s => ['E1', 'E2', 'E3', 'E4'].map(n => nv.get(m.id.get(n + s)))) };
}
