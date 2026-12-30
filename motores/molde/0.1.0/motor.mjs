/* MOLDE: Abre qualquer objeto 3D em peças de papel com vinco, número e aba de cola, separadas por cor e arrumadas nas folhas. */
import * as M from './p_molde.mjs';
import { arred, num, malha, falha } from './p_conf.mjs';
function calcular(e) {
  const [V, F0] = malha(e), folha = e.folha ?? 'A4', t = { A4: [19, 27.7], A3: [27.7, 40], carta: [19.6, 25.9] }[folha] ?? falha("'folha' precisa ser A4, A3 ou carta"), esc = num(e, 'escala', .001, 1000, 1), cor0 = e.cores ?? F0.map(() => '#ffffff'); if (!Array.isArray(cor0) || cor0.length !== F0.length || !cor0.every(c => /^#[0-9a-f]{6}$/i.test(c))) falha("'cores' precisa ter uma cor #rrggbb por face");
  const F = [], cores = []; F0.forEach((f, i) => { for (let k = 1; k + 1 < f.length; k++) { F.push([f[0], f[k], f[k + 1]]); cores.push(cor0[i]); } }); if (F.length > 3000) falha('até 3000 facetas'); const W = V.map(v => v.map(x => x * esc)), d = M.abrir(W, F, { largura: t[0], altura: t[1], aba: num(e, 'aba_cm', .2, 2, .7), cores }), c = M.conferirMolde(d, W, F);
  return { folhas: d.folhas.length, pecas: d.pecas.filter(p => !p.tira).length, tirinhas: d.pecas.filter(p => p.tira).length, colagens: d.cortes.length, vincos: d.pecas.reduce((s, p) => s + p.vincos.filter(v => v.tipo !== 'plano').length, 0), corte_cm: arred(d.cortes.reduce((s, q) => s + 2 * q.comprimento, 0), 1), erro_maximo_mm: arred(c.erro_cm * 10, 6), sobrepostas: c.sobrepostas, todas_as_faces: c.todas_uma_vez, svg: e.svg === false ? [] : d.folhas.map((_, k) => M.svg(d, k)) };
}
export function executar(entrada, parametros) {
  if (!entrada || typeof entrada !== 'object' || Array.isArray(entrada)) return { erro: 'entrada precisa ser um objeto' };
  try { return calcular(entrada, parametros ?? {}); } catch (x) { return { erro: `${x.name}: ${x.message}` }; }
}
