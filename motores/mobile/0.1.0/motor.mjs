/* MÓBILE: Móbile de origamis que fica reto: ordem das peças, tamanho das varetas e onde amarrar cada fio. */
import * as P from './p_pluma.mjs';
import { arred, num, papelDe, falha } from './p_conf.mjs';
/** Móbile que fica reto: pesa cada origami, escolhe a ordem e acha onde amarrar cada vareta. */
function calcular(e) {
  const L = e.pecas; if (!Array.isArray(L) || L.length < 2 || L.length > 24) falha("'pecas' precisa ter de 2 a 24 itens"); const am = papelDe(e), v = num(e, 'vareta_g_por_cm', 0, 5, .02), folga = num(e, 'folga_cm', .5, 20, 2), fio = num(e, 'fio_cm', 2, 60, 10);
  let N = L.map((x, i) => { if (!x || typeof x !== 'object') falha(`peça ${i + 1} precisa ser um objeto`); const larg = num(x, 'largura_cm', .5, 80), m = x.massa_g !== undefined ? num(x, 'massa_g', .01, 500) : num(x, 'folha_cm2', 1, 5000) * am.gramatura / 1e4; return { nome: String(x.nome ?? `peça ${i + 1}`), m, raio: larg / 2, alt: num(x, 'altura_cm', .5, 80, larg) }; }); const var_ = [];
  // junta sempre os dois ramos mais leves: as varetas de baixo ficam curtas e a de cima carrega lados parecidos
  while (N.length > 1) { N.sort((a, b) => a.m - b.m); const [a, b] = N.splice(0, 2), c = a.raio + b.raio + folga, mv = v * c, m = a.m + b.m + mv, x = (b.m * c + mv * c / 2) / m, id = `vareta ${var_.length + 1}`; var_.push({ nome: id, comprimento_cm: c, esquerda: a.nome, direita: b.nome, amarrar_a_cm: x, sustenta_g: m, sobra_de_giro_graus: Math.atan2(a.m * x - b.m * (c - x) - mv * (c / 2 - x), m) * 180 / Math.PI }); N.push({ nome: id, m, raio: Math.max(x + a.raio, c - x + b.raio), alt: Math.max(a.alt, b.alt) + fio }); }
  return { massa_total_g: arred(N[0].m), largura_total_cm: arred(2 * N[0].raio, 2), altura_total_cm: arred(N[0].alt, 2), varetas: arred(var_.reverse(), 4) };
}
export function executar(entrada, parametros) {
  if (!entrada || typeof entrada !== 'object' || Array.isArray(entrada)) return { erro: 'entrada precisa ser um objeto' };
  try { return calcular(entrada, parametros ?? {}); } catch (x) { return { erro: `${x.name}: ${x.message}` }; }
}
