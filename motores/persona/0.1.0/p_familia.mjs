/** Lê o nome e as peças de uma família da enciclopédia e devolve os ajustes da máscara facetada; null quando a família pede outra casca (asa, capuz, capacete, faixa). */
import { BICHOS } from './p_persona.mjs';
import { pintar } from './p_cores.mjs';
const PARECIDO = [[/caveira|esqueleto|lich|ceifador/, 'caveira'], [/oni\b|hannya|diabo|dem[oô]nio/, 'oni'], [/porco|javali/, 'porco'], [/raposa|kitsune|furão|chacal/, 'raposa'], [/lobo|lobisomem|cachorro|hiena/, 'lobo'], [/panda/, 'panda'], [/urso|hamster|cobaia|tanuki|lontra|guaxinim|chinchila/, 'urso'], [/coelho/, 'coelho'], [/tigre|leopardo|guepardo|smilodon/, 'tigre'], [/le[aã]o/, 'leao'], [/gato|bastet|felin/, 'gato'], [/anúbis/, 'anubis'], [/cervo|alce|rena|bode|carneiro|ovelha|lhama|alpaca|girafa/, 'cervo'], [/touro|vaca|búfalo|minotauro|rinoceronte|hipopótamo/, 'touro'], [/unic|cavalo|burro|pônei|zebra|centauro/, 'unicornio'], [/coruja/, 'coruja'], [/corvo|médico|pelicano|tucano|quetzal|pterano/, 'corvo']];
const num = (o, k, v) => { o[k] = v; };
export function deFamilia(fam) {
  const nome = fam.nome.toLowerCase(), pecas = fam.pecas.map(p => p.nome.toLowerCase()), t = pecas.join('; ');
  if (!['animal', 'aviária', 'reptiliana', 'humanoide'].includes(fam.base) || /asa(s)?\b|capuz|visor|abertura|espiral facet|pernas laterais|pinças|discos oculares; mand|engrenag|tubos laterais|olhos em (torres|hastes)|serpentes|boca tubular/.test(t) || /fantasma|polvo|lula|robô|mecha|joaninha|libélula/.test(nome)) return null;
  const pare = PARECIDO.find(([r]) => r.test(nome))?.[1], p = structuredClone(BICHOS[pare] ?? { focinho: { comprimento: 3.4, largura: 1, altura: 1, desce: .2, ponta: .75 }, nariz: 1, olho: { largura: 3.6, altura: 2.2, inclina: 6, distancia: 7 }, cores: {} }), f = p.focinho; p.nome = fam.nome; delete p.orelha; if (!/leão/.test(nome)) delete p.juba; delete p.chifre; p.presas = 0; p.bico = false; if (!pare) p.cores = {};
  if (!pare && fam.base === 'humanoide') { Object.assign(f, { comprimento: 2.6, largura: .62, altura: .8, desce: .6, ponta: .75 }); p.nariz = .9; p.testa = .7; }
  if (!pare && fam.base === 'reptiliana') { Object.assign(f, { comprimento: 6, largura: 1.15, altura: .95, desce: .4, ponta: .85 }); num(p, 'sobrancelha', .8); }
  if (fam.base === 'aviária' && pare !== 'coruja' && pare !== 'corvo') { Object.assign(f, { comprimento: 6, largura: .72, altura: .85, desce: 2, ponta: .15 }); p.nariz = .45; p.testa = .4; p.queixo = .8; p.maca = 1.05; p.bico = true; p.olho = { largura: 3.6, altura: 2.7, inclina: 4, distancia: 7 }; }
  for (const q of pecas) {
    const g = /grande|ampl|alta|alto|longa|longo|larg/.test(q), c = /pequen|curt|discret/.test(q);
    if (/orelha|penacho/.test(q)) p.orelha = /leque|circular|redonda|arredond/.test(q) ? { tipo: 'redonda', altura: c ? 3.8 : g ? 6.2 : 4.8, abre: 1.5, frente: .2 } : /caída/.test(q) ? { tipo: 'caida', altura: 7, abre: 2.4, frente: 2.6 } : /longa|folha/.test(q) && !/rena/.test(nome) ? { tipo: 'longa', altura: fam.base === 'humanoide' ? 8 : 12, abre: fam.base === 'humanoide' ? 4.5 : 1.6, frente: .3 } : /lateral|laterais|horizontal|tubular|larga/.test(q) ? { tipo: 'pontuda', altura: 3, abre: 5.2, frente: .6 } : /elefante/.test(nome) ? { tipo: 'abano', altura: 11 } : { tipo: 'pontuda', altura: c ? 4.6 : /alta/.test(q) ? 8.4 : 6.4, abre: 1.8, frente: .4 };
    if (/galhad/.test(q)) p.chifre = { tipo: 'galhada', comprimento: 17, abre: 7, tras: 2, grossura: .75 };
    else if (/ossicone/.test(q)) p.chifre = { tipo: 'reto', comprimento: 5.5, abre: .6, tras: 0, grossura: .6 };
    else if (/antena/.test(q)) p.chifre = { tipo: 'reto', comprimento: c ? 7 : 12, abre: 3.5, tras: -2, grossura: .34 };
    else if (/chifre nasal/.test(q)) p.chifreNasal = 6; else if (/três chifres/.test(q)) { p.chifreNasal = 4; p.chifre = { tipo: 'curvo', comprimento: 12, abre: 4, tras: -1, grossura: .7 }; }
    else if (/chifre (frontal|central)/.test(q)) p.chifre = { tipo: 'unico', comprimento: /demônio|besouro/.test(nome) ? 10 : 14, tras: -4, grossura: .9 };
    else if (/chifre/.test(q)) p.chifre = /curto|fino|sobre os olhos|retos/.test(q) ? { tipo: 'reto', comprimento: /fino/.test(q) ? 11 : 6.5, abre: 1.8, tras: -1, grossura: .7 } : /lateral|laterais|bovin|largo/.test(q) ? { tipo: 'curvo', comprimento: 13, abre: 9, tras: -1, grossura: .8 } : { tipo: 'curvo', comprimento: 14, abre: 4.5, tras: 8, grossura: .55 };
    if (/tromba/.test(q)) { if (/cilíndrica|larga/.test(q)) p.nariz = 1.9; else { p.tromba = { comprimento: c ? 5 : /fina/.test(q) ? 9 : 17, desce: /fina/.test(q) ? 35 : 88, sobe: 0, ponta: .5, grossura: /fina/.test(q) ? .5 : 1.1 }; f.comprimento = 3.6; f.ponta = 1; p.nariz = 1.5; } }
    if (/nariz (longo|alongado)/.test(q)) p.tromba = { comprimento: /longo/.test(q) ? 11 : 6, desce: -4, sobe: 0, ponta: .45, grossura: .9 };
    if (/nariz (volum|larg|redondo)/.test(q)) p.nariz = 1.7;
    if (/focinho|bico/.test(q)) { const b = /bico/.test(q); if (/alongad|longo|comprid|crocodil/.test(q)) f.comprimento = b ? 14 : 9.5; else if (c) f.comprimento = b ? 4 : 3; if (/larg|robust|em u|achatad/.test(q)) { f.largura = b ? 1.2 : 1.25; f.ponta = b ? .75 : .95; } if (/estreit|fino|cônic/.test(q)) { f.largura = .8; f.ponta = .5; } if (/rombo|oval|bipart/.test(q)) f.ponta = .9; if (/adunc|curv|falcão/.test(q)) { f.desce = b ? 3.4 : 1.5; f.ponta = .12; } if (/dobrado/.test(q)) { f.desce = 5; f.comprimento = 9; } if (/achatad/.test(q)) { f.altura = .6; f.desce = 1.6; } if (/reto/.test(q)) f.desce = 1; }
    if (/crista|crina|topete|penas? (ang|lat)|leque superior|placas superiores|chama/.test(q)) p.crista = { altura: /alta|leque|chama|placas/.test(q) ? 7 : c ? 3.4 : 5 };
    if (/juba|escudo|coroa|caraç|leque|chamas|pena|adornos|espinhos|raios/.test(q) && !/crista|penacho|orelha/.test(q)) p.juba = { altura: /curt|lateral|angular/.test(q) ? 3.4 : 6, dentes: 1 };
    if (/presa/.test(q)) { p.presas = /longa/.test(q) ? 3.2 : /inferior|lateral|curva/.test(q) ? 2.4 : 1.2; p.presaCima = /inferior|lateral|curva/.test(q); } if (/dente|incisiv/.test(q)) { p.presas = 1; p.presaCima = false; }
    if (/barba|barbela|queixo (pont|proj|long|afil)|bolsa|carúncula/.test(q)) p.barba = /queixo/.test(q) ? 2.6 : 5;
    if (/sobrancelh|supraocular|oculares/.test(q)) p.sobrancelha = 1.7; if (/bochecha|maçãs/.test(q)) p.maca = /estreit/.test(q) ? .92 : 1.17; if (/testa|cúpula|crânio/.test(q)) p.testa = /alta|alto|cúpula|volum/.test(q) ? 2.6 : 1.2;
    if (/mand[ií]bula|maxilar|queixo/.test(q)) p.queixo = /larg|quadr|robust|pesad|exager/.test(q) ? 1.25 : /estreit|afil|fin|pequen|pont/.test(q) ? .72 : 1; if (/olhos? (grande|salient|compost|redond)|órbitas (ampl|grand|larg)/.test(q)) p.olho = { ...p.olho, altura: 3.1, largura: 3.9 }; if (/olhos (estreit|along|amendo|inclin)|angular/.test(q) && /olho|órbita/.test(q)) p.olho = { ...p.olho, altura: 1.8, inclina: 18 };
  }
  if (p.chifre?.tipo === 'unico' && p.chifreNasal) delete p.chifreNasal; if (p.tromba) { delete p.chifreNasal; p.presas = 0; if (p.nome !== 'Mosquito') p.nariz = 1.4; } if (p.chifre?.tipo === 'galhada' && p.orelha) p.orelha = { tipo: 'pontuda', altura: 6, abre: 5.5, frente: .6 };
  // sapo e parentes: olho saltado vira um calombo no alto da cabeça
  if (/^(sapo|rã)$/.test(nome)) { p.orelha = { tipo: 'redonda', altura: 3.6, abre: .4, frente: 1.2 }; p.maca = 1.18; }
  const marcante = pare || p.orelha || p.chifre || p.crista || p.juba || p.tromba || p.barba || p.bico || p.chifreNasal || f.comprimento > 5; if (!marcante) return null;
  return pintar(p, fam.nome);
}
