/** Folha de papel real: peso, espessura, umidade, rigidez e ar em volta. Usado por ALÍSIO (aviões) e PRUMO DE PAPEL (origamis parados). */
export const TIPOS = { // espessura em µm = grama · volume específico; rigidez medida por ISO 2493 no papel de 80 g (110 e 55 mN) e levada aos outros pela espessura
  sulfite: { nome: 'Sulfite', bulk: 1.325, E: 3.7 }, origami: { nome: 'Kami de origami', bulk: 1.2, E: 4 }, seda: { nome: 'Papel de seda', bulk: 1.6, E: 2.4 }, kraft: { nome: 'Kraft', bulk: 1.35, E: 5 }, couche: { nome: 'Couchê', bulk: .85, E: 7 }, cartolina: { nome: 'Cartolina', bulk: 1.3, E: 3.8 }, colorplus: { nome: 'Color Plus', bulk: 1.3, E: 3.8 }, metalizado: { nome: 'Metalizado', bulk: 1.05, E: 5.5 }, aluminio: { nome: 'Folha de alumínio', bulk: .37, E: 60 } };
/** Água que o papel guarda em equilíbrio com o ar (fração do peso seco). */
export const agua = ur => .012 + .075 * Math.min(.95, ur) + .11 * Math.min(.95, ur) ** 6;
export function papel(o = {}) {
  const t = TIPOS[o.tipo ?? 'sulfite']; if (!t) throw new Error("'papel' precisa ser " + Object.keys(TIPOS).join(', ')); const g = o.gramatura ?? 75, ur = (o.umidade ?? 50) / 100, met = o.tipo === 'aluminio', w = agua(ur), w0 = agua(.5), massa = g / 1000 * (met ? 1 : (1 + w) / (1 + w0)), esp = g * t.bulk * 1e-6, E = t.E * 1e9 * (met ? 1 : Math.exp(-9 * (w - w0)));
  const rig = E * esp ** 3 / 12; return { massa_m2: massa, espessura: esp, densidade: massa / esp, E, rigidez: rig, rigidez_n: n => rig * n ** 1.6, vinco: rig / .025, tipo: t.nome };
}
/** Densidade e viscosidade do ar úmido para temperatura (°C), altitude (m) e umidade (%). */
export function ar(o = {}) {
  const T = (o.temperatura ?? 20) + 273.15, h = o.altitude ?? 0, P = 101325 * (1 - 2.25577e-5 * h) ** 5.25588, es = 610.94 * Math.exp(17.625 * (T - 273.15) / (T - 30.11)), pv = Math.min(P, (o.umidade ?? 50) / 100 * es), rho = (P - pv) / (287.058 * T) + pv / (461.495 * T), mu = 1.716e-5 * (T / 273.15) ** 1.5 * (273.15 + 110.4) / (T + 110.4);
  return { rho, mu, nu: mu / rho, pressao: P };
}
export function sorteio(s) { let a = (s ?? 1) >>> 0; const u = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; return { u, n: () => Math.sqrt(-2 * Math.log(1 - u())) * Math.cos(2 * Math.PI * u()) }; }
