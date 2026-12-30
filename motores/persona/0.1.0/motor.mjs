/* PERSONA: Cria máscaras de papel com poucas facetas grandes: focinho, orelhas, chifres e juba nascem do rosto, na mesma malha. */
import * as P from './p_persona.mjs';
import { deFamilia } from './p_familia.mjs';
import { FAMILIAS } from './p_familias.mjs';
import { arred, num, bicho } from './p_conf.mjs';
function calcular(e) {
  const b = bicho(e, P, deFamilia, FAMILIAS), a = e.ajuste ?? {}; if (typeof a !== 'object' || Array.isArray(a)) throw new Error("'ajuste' precisa ser um objeto"); const l = num(e, 'largura_cm', 8, 60, null), m = P.gerar(b, a), c = P.conferir(m.V, m.F), k = l ? l / m.param.largura : 1;
  return { nome: m.nome, vertices: arred(m.V.map(v => v.map(x => x * k))), faces: m.F, regioes: m.regiao, cores: m.cores, olhos: m.olhos, facetas: m.F.length, area_cm2: arred(c.area * k * k, 2), menor_angulo_graus: arred(c.menor_angulo, 2), atravessando: c.atravessando.length, inteira: !m.topo.soltas && !m.topo.demais, montavel: !c.atravessando.length && !m.topo.soltas && !m.topo.demais };
}
export function executar(entrada, parametros) {
  if (!entrada || typeof entrada !== 'object' || Array.isArray(entrada)) return { erro: 'entrada precisa ser um objeto' };
  try { return calcular(entrada, parametros ?? {}); } catch (x) { return { erro: `${x.name}: ${x.message}` }; }
}
