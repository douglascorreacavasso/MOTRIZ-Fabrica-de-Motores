// Barco de papel classico, a partir de um retangulo A4 (largura 1, altura raiz de 2).
import { Papel, ap2, centro } from '../motores/m11-estados.js'; import { abrirAchatar, casco } from '../motores/m13-compostas.js'; import { abrirVela } from '../motores/m16-abertura.js';
export function barco() { const H = Math.SQRT1_2, h = .5, b = H-h, P = new Papel([[-.5,-H],[.5,-H],[.5,H],[-.5,H]]); const sup = f => centro(f.P)[1] > 0, em = (f, s) => ap2(f.iso[s], centro(f.P));
  P.dobrar('Dobre a folha ao meio, de cima para baixo', [{ p: [-1,0], q: [1,0], move: [0,1] }], { texto: 'A dobra fica no alto.' });
  P.dobrar('Leve as duas pontas de cima até o centro', [{ p: [0,0], q: [-1,-1], move: [-.5,0] }, { p: [0,0], q: [1,-1], move: [.5,0] }], { texto: 'Embaixo sobra uma tira.' });
  const y = -h, x = .5-b; P.dobrar('Dobre os cantinhos da tira da frente', [{ p: [-.5,y], q: [-x,-H], move: [-.5,-H], sel: sup }, { p: [.5,y], q: [x,-H], move: [.5,-H], sel: sup }], { texto: 'Assim nada sobra para fora do triângulo depois.', dur: .8 });
  P.dobrar('Suba a tira da frente', [{ p: [-1,y], q: [1,y], move: [0,-H], sel: sup }]);
  P.dobrar('Atrás: dobre os cantinhos', [{ p: [-.5,y], q: [-x,-H], move: [-.5,-H], sel: f => !sup(f), frente: false }, { p: [.5,y], q: [x,-H], move: [.5,-H], sel: f => !sup(f), frente: false }], { vista: 'tras', dur: .8 });
  P.dobrar('Atrás: suba a tira', [{ p: [-1,y], q: [1,y], move: [0,-H], sel: f => !sup(f), frente: false }], { vista: 'tras', texto: 'Pronto, um chapéu.' });
  const s6 = P.s, atras = f => !sup(f) && em(f, 1) && em(f, 2)[1] < 9 && ehFundo(P, f); void s6;
  abrirAchatar(P, f => !atras(f), { titulo: 'Abra o chapéu e achate para o outro lado', texto: 'Frente e fundo viram os lados. O triângulo vira um quadrado.', dur: 1.6, vista: 'baixo' });
  const s7 = P.s, fr1 = f => em(f, s7-1)[0] > 0, m = -h*Math.SQRT1_2;
  P.dobrar('Suba a ponta de baixo, só a da frente', [{ p: [-1,m], q: [1,m], move: [0,-1], sel: fr1 }]);
  P.dobrar('Atrás: suba a outra ponta', [{ p: [-1,m], q: [1,m], move: [0,-1], sel: f => !fr1(f), frente: false }], { vista: 'tras' });
  abrirAchatar(P, fr1, { titulo: 'Abra e achate de novo', texto: 'Sai um quadrado menor.', dur: 1.6, vista: 'baixo' });
  const s9 = P.s, fr2 = f => em(f, s9-1)[0] > 0, aba = f => em(f, s7)[1] < m;
  casco(P, { h: h/2, frente: fr2, aba, ate: Math.PI*.70 }, { titulo: 'Puxe as duas pontas para fora', texto: 'O corpo vira para cima e a vela aparece no meio.', dur: 2.2, vista: 'final' });
  P.fechar();
  // passo 12: 32,77 graus deixa a base da vela quadrada
  return abrirVela(P, { h: h/2, frente: fr2, de: Math.PI*.70, mu: Math.acos(Math.SQRT1_2**.5), psi: 32*Math.PI/180 }, { titulo: 'Puxe o papel do fundo e abra a vela', texto: 'O chapeuzinho do meio se abre e o fundo do casco vira ponta. Barco pronto.', dur: 4, vista0: [24,-34] }); }
// no chapeu, o fundo e' a parte de baixo da folha que nao foi trazida para a frente pelas pontas dobradas
function ehFundo(P, f) { const c = ap2(f.iso[1], centro(f.P)); return Math.abs(c[0]) < -c[1]; }
