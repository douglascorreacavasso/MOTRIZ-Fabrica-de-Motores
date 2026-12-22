// Tsuru tradicional. Quadrado com cantos em (0,+-1) e (+-1,0). Metade de baixo do papel (y<0) = camadas da frente.
import { Papel, ap2, centro, ID3 } from '../motores/m11-estados.js'; import { colapso, petala, reversa, PET } from '../motores/m13-compostas.js';
export function tsuru() { const P = new Papel([[0,-1],[1,0],[0,1],[-1,0]]), p = PET, c = f => centro(f.P), fr = f => c(f)[1] < 0, tr = f => !fr(f), S = f => Math.abs(c(f)[0]) < -c(f)[1], N = f => Math.abs(c(f)[0]) < c(f)[1], x = (f) => ap2(f.iso[P.s], c(f))[0];
  const marca = (t, d, o) => P.dobrar(t, [d], o).abrir('Abra', { dur: .5 });
  marca('Dobre na diagonal e marque o vinco', { p: [-1,0], q: [1,0], move: [0,1] }, { dur: .8 });
  marca('Dobre ao meio e marque', { p: [-1,-1], q: [1,1], move: [-1,1] }, { dur: .8 });
  marca('Dobre ao meio no outro sentido e marque', { p: [-1,1], q: [1,-1], move: [1,1] }, { dur: .8 });
  colapso(P, { titulo: 'Junte as quatro pontas embaixo', texto: 'Os vincos fecham sozinhos na base quadrada.', dur: 2, vista: 'baixo' });
  const lat = (s, z) => ({ p: [0,-1], q: [s*p,-p], move: [s*.5,-.5], sel: f => (z ? fr(f) : tr(f)) && x(f)*s > 0, frente: z });
  P.cortar([0,1], [0,-1], f => S(f) || N(f)); P.dobrar('Leve as bordas da frente até o meio', [lat(1, true), lat(-1, true)]).abrir('Abra', { dur: .5 });
  petala(P, fr, S, true, { titulo: 'Puxe a ponta para cima: dobra pétala', texto: 'As laterais fecham junto com o movimento.', dur: 2, vista: 'lado' });
  P.dobrar('Atrás: leve as bordas até o meio', [lat(1, false), lat(-1, false)], { vista: 'tras' }).abrir('Abra', { dur: .5, vista: 'tras' });
  petala(P, tr, N, false, { titulo: 'Atrás: repita a dobra pétala', texto: 'Esta é a base pássaro.', dur: 2, vista: 'trasLado' });
  const t = Math.tan(Math.PI/16), fino = (s, z) => ({ p: [0,-1], q: [s*t,0], move: [s*.3,-.3], sel: f => (z ? fr(f) : tr(f)) && x(f)*s > 0, frente: z });
  P.dobrar('Afine as pernas: bordas da frente até o meio', [fino(1, true), fino(-1, true)]); P.dobrar('Atrás: afine também', [fino(1, false), fino(-1, false)], { vista: 'tras' });
  const K = [0,-.33]; reversa(P, { K, ponta: -90, L: -20, g: 90 }, f => x(f) > 0, fr, { titulo: 'Abra o lado direito e vire a ponta para cima: pescoço', texto: 'Dobra reversa por dentro. A ponta passa entre as duas camadas.', dur: 2.6, vista: 'abre' });
  const dir = f => ap2(f.iso[P.s], c(f)); reversa(P, { K, ponta: -90, L: -158, g: 90 }, f => x(f) < 0 && c(f)[0] < 0, fr, { titulo: 'Faça o mesmo do outro lado: cauda', dur: 2.6, vista: 'abre' }); void dir;
  const a = 50*Math.PI/180, r = .50, K2 = [K[0]+r*Math.cos(a), K[1]+r*Math.sin(a)], sp = P.s, pesc = f => { const q = P.passos.findIndex(k => k.titulo.includes('pescoço')); return f.g[q][0] === 'p' && ap2(f.iso[sp], c(f))[0] > .02; };
  reversa(P, { K: K2, ponta: 50, L: 0, g: -90 }, pesc, fr, { titulo: 'Vire a pontinha do pescoço: cabeça', dur: 1.8, vista: 'cabeca' });
  const y = -.155, asa = f => (S(f) && c(f)[1] < -p) || (N(f) && c(f)[1] > p);
  P.dobrar('Baixe as asas', [{ p: [-1,y], q: [1,y], move: [0,1], sel: f => asa(f) && fr(f) }, { p: [-1,y], q: [1,y], move: [0,1], sel: f => asa(f) && tr(f), frente: false }], { texto: 'Tsuru pronto.', angulo: 1.38, dur: 2, vista: 'final', extra: { parcial: true } });
  void ID3; return P.fechar(); }
