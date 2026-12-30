/* ALÍSIO: Voo de avião de papel com o peso das camadas dobradas, cada fatia da asa no próprio vento, chão, umidade, altitude e asa que cede. */
import * as A from './p_alisio.mjs';
import { arred, num, planta, papelDe, falha } from './p_conf.mjs';
function calcular(e) {
  const a = { pts: planta({ pts: e.planta }), quilha: num(e, 'quilha_mm', 0, 150, 25), diedro: num(e, 'diedro_graus', -30, 60, 5), prof: num(e, 'borda_graus', -30, 45, 3), lastro: num(e, 'clipe_g', 0, 50, 0) }, am = papelDe(e), G = A.aviao(a, am), v = e.vento ?? [0, 0, 0]; if (!Array.isArray(v) || v.length !== 3 || !v.every(x => Number.isFinite(x) && Math.abs(x) <= 40)) falha("'vento' precisa ser [x, y, z] em m/s");
  const p = A.planeio(G, am), r = A.voar(G, { ...am, velocidade: num(e, 'velocidade', .2, 40, 7), angulo: num(e, 'angulo_graus', -80, 85, 5), altura: num(e, 'altura_m', .1, 200, 1.8), vento: v, rajada: num(e, 'rajada_pct', 0, 100, 0), semente: num(e, 'semente', 0, 1e9, 1) }), alvo = e.acertar; if (alvo !== undefined && !['distancia', 'tempo'].includes(alvo)) falha("'acertar' precisa ser distancia ou tempo");
  const o = { massa_g: arred(G.m * 1000), centro_do_peso: arred(G.xcg / G.L), area_cm2: arred(G.S * 1e4, 2), alongamento: arred(G.AR), camadas_na_asa: arred(G.camadas, 2), folha_mm: arred(G.folha, 1), planeio: arred(p), distancia_m: arred(r.dist, 3), tempo_s: arred(r.tempo, 3), altura_maxima_m: arred(r.alt, 3), velocidade_maxima: arred(r.vmax, 3), estol_pct: arred(r.estol * 100, 1), pouso: arred([r.x, r.y], 3), trajeto: r.tr.filter((_, i) => i % 5 === 0).map(q => arred([q.t, ...q.p], 3)) }; if (alvo) { const q = A.acertar(a, { ...am, altura: num(e, 'altura_m', .1, 200, 1.8) }, alvo); o.acerto = q ? { clipe_g: q.lastro, borda_graus: q.prof, velocidade: arred(q.velocidade, 2), angulo_graus: q.angulo, distancia_m: arred(q.distancia, 2), tempo_s: arred(q.tempo, 2) } : null; } return o;
}
export function executar(entrada, parametros) {
  if (!entrada || typeof entrada !== 'object' || Array.isArray(entrada)) return { erro: 'entrada precisa ser um objeto' };
  try { return calcular(entrada, parametros ?? {}); } catch (x) { return { erro: `${x.name}: ${x.message}` }; }
}
