/* PLUMA: Gravidade do próprio papel: quanto o origami pesa, se fica em pé, que vento derruba, quanto aguenta em cima e como cai. */
import * as P from './p_pluma.mjs';
import { arred, num, malha, papelDe, falha } from './p_conf.mjs';
function calcular(e) {
  const [V, F] = malha(e), esc = num(e, 'escala', 1e-6, 1000, .01), am = papelDe(e), cam = e.camadas; if (cam !== undefined && (!Array.isArray(cam) || cam.length !== F.length || !cam.every(c => c >= 1 && c <= 200))) falha("'camadas' precisa ter um número por face"); if (F.length > 6000) falha('até 6000 faces');
  const at = num(e, 'atrito', 0, 2, .35), B = P.corpo(V.map(v => v.map(x => x * esc)), F, { ...am, camadas: cam }), q = P.equilibrio(B, { ...am, atrito: at }), c = P.carga(B, am), inc = num(e, 'inclina_graus', -180, 180, 0) * Math.PI / 360, h = num(e, 'queda_m', 0, 20, 0), o = { massa_g: arred(B.massa * 1000, 5), densidade_kg_m3: arred(B.pap.densidade, 1), centro_do_peso: arred(B.centro.map(v => v / esc)), fica_em_pe: q.em_pe, tomba_a_graus: arred(q.inclinacao_graus, 3), vento: q.vento && arred(q.vento, 3), posicoes: q.posicoes.slice(0, 40).map(p => ({ baixo: arred(p.baixo), chance: arred(p.chance), tomba_a_graus: arred(p.inclinacao_graus, 2) })), carga: { aguenta_g: arred(c.aguenta_g, 1), folga: arred(c.folga, 2) } };
  if (h) { const r = P.cair(B, { ...am, altura: h, atrito: at, giro: [Math.sin(inc), 0, 0, Math.cos(inc)] }); o.queda = { chegou_s: arred(r.chegou_s, 3), no_vacuo_s: arred(r.vacuo_s, 3), velocidade: arred(r.velocidade_chegada, 3), energia_mj: arred(r.energia_mJ, 3), parou_s: arred(r.parou_s, 3), virou_graus: arred(r.virou_graus, 1), ficou_em_pe: r.ficou_em_pe, quadros: r.quadros.filter((_, i) => i % 2 === 0).map(k => arred([k.t, ...k.p, ...k.q])) }; } return o;
}
export function executar(entrada, parametros) {
  if (!entrada || typeof entrada !== 'object' || Array.isArray(entrada)) return { erro: 'entrada precisa ser um objeto' };
  try { return calcular(entrada, parametros ?? {}); } catch (x) { return { erro: `${x.name}: ${x.message}` }; }
}
