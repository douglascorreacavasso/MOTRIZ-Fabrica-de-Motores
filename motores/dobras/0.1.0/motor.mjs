// DOBRAS: o barco e o tsuru com geometria exata, em qualquer instante de qualquer passo.
// Usa os motores de dobra M11 (estados), M12 (camadas), M13 (dobras compostas), M15 (juiz do movimento) e M16 (abertura da vela).
import { barco } from './fonte/dobras/barco.js';
import { tsuru } from './fonte/dobras/tsuru.js';
import { ap3 } from './fonte/motores/m11-estados.js';
import { conferirCamadas } from './fonte/motores/m12-camadas.js';
import { contar, encolher } from './fonte/motores/m15-juiz-movimento.js';
const FAZ = { barco, tsuru }, pronto = {};
const r = v => Math.round(v * 1e7) / 1e7 + 0;
function calcular(e) {
  if (!Object.hasOwn(FAZ, e.modelo)) throw new Error("'modelo' precisa ser barco ou tsuru");
  const P = pronto[e.modelo] ??= FAZ[e.modelo](), total = P.passos.length, { passo, progresso = 1, espessura = 0 } = e;
  if (!Number.isInteger(passo) || passo < 1 || passo > total) throw new Error(`'passo' precisa ser um inteiro de 1 a ${total}`);
  if (typeof progresso !== 'number' || !(progresso >= 0 && progresso <= 1)) throw new Error("'progresso' precisa ser um número de 0 a 1");
  if (typeof espessura !== 'number' || !(espessura >= 0 && espessura <= .01)) throw new Error("'espessura' precisa ser um número de 0 a 0,01 (fração do tamanho da folha)");
  const k = passo - 1, p = P.passos[k];
  // no passo da vela o vinco rola pelo papel: as faces mudam a cada instante e vêm do próprio quadro
  const noInstante = h => { const q = p.quadro?.(progresso, h); return q ? { F: q.m.faces, T: q.t } : { F: P.faces, T: P.pose(k, progresso, h) }; };
  const pontos = (poli, T) => poli.map(q => { const z = ap3(T.M, [...q, T.off]); z[2] += T.oz; return z; });
  const { F, T } = noInstante(espessura), faces = F.map((f, i) => pontos(f.P, T[i]).map(z => z.map(r)));
  const juiz = noInstante(5e-4), chapas = juiz.F.map((f, i) => { const g = encolher(f.P, 8e-3); return g && { i, V: pontos(g, juiz.T[i]) }; }).filter(Boolean);
  // a regra das camadas vale para papel deitado; no meio do movimento quem confere é o juiz
  const plano = !p.quadro && faces.flat().every(q => Math.abs(q[2]) < 1e-6);
  return { titulo: p.titulo, texto: p.texto ?? '', total_passos: total, total_faces: faces.length, faces, aberta: F.map(f => f.P.map(q => q.map(r))),
    atravessando: contar(chapas).length, erros_de_camada: plano && progresso === 1 && espessura === 0 ? conferirCamadas(P, p.para).length : null };
}
export function executar(entrada, parametros) {
  if (!entrada || typeof entrada !== 'object' || Array.isArray(entrada)) return { erro: 'entrada precisa ser um objeto' };
  try { return calcular(entrada, parametros ?? {}); } catch (x) { return { erro: `${x.name}: ${x.message}` }; }
}
