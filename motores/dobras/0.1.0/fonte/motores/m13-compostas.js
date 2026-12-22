// M13 - Dobras compostas RIGIDAS: colapso da base quadrada, abrir-e-achatar (cone), petala, reversa por dentro e casco do barco.
// Cada uma e' um mecanismo de 1 grau de liberdade resolvido em formula fechada: as faces giram e andam, nunca esticam.
import { ap2, centro, espelho, iso2, ID3, rigido, comp3, giro3, lado } from './m11-estados.js';
const S = Math.SQRT1_2, O3 = [0,0,0], cl = x => Math.max(-1, Math.min(1, x));
const pos = (P, f, s = P.s) => ap2(f.iso[s], centro(f.P));
/** Base quadrada (preliminar). Papel com o centro na origem e os cantos em N,S,L,O. Meias-diagonais ja cortadas. */
export function colapso(P, o) {
  const s2 = [S,-S], n2 = [S,S], so = [-S,-S], no = [-S,S]; const g = f => { const [x, y] = pos(P, f); return Math.abs(x) < -y ? 'S' : Math.abs(x) < y ? 'N' : (x > 0 ? 'L' : 'O')+(y < 0 ? 'b' : 'c'); };
  return P.passo({ ...o, grupo: g, def: { S: null, N: [1,0,0,-1,0,0], Lb: [0,-1,-1,0,0,0], Lc: [0,1,-1,0,0,0], Ob: [0,1,1,0,0,0], Oc: [0,-1,1,0,0,0] }, blocos: ['S', ['Lb','Ob'], ['Lc','Oc'], 'N'], mover: t => {
    const a = t*Math.PI/2, e = 2*Math.atan(Math.sin(a)), Sg = [0,-Math.cos(a),-Math.sin(a)], N = [0,Math.cos(a),-Math.sin(a)], L = [Math.cos(e),0,-Math.sin(e)], W = [-L[0],0,L[2]], m = (q, x) => [x*S, q[1]*S, q[2]*S], G = giro3(O3, [1,0,0], -a), r = (p, q) => comp3(G, rigido([[0,0], ...p], [O3, ...q]));
    return { S: r([[0,-1], s2], [Sg, m(Sg,1)]), N: r([[0,1], n2], [N, m(N,1)]), Lb: r([[1,0], s2], [L, m(Sg,1)]), Lc: r([[1,0], n2], [L, m(N,1)]), Ob: r([[-1,0], so], [W, m(Sg,-1)]), Oc: r([[-1,0], no], [W, m(N,-1)]) }; } });
}
/** Abre um triangulo-chapeu (apice na origem, lados a 45 graus) e achata na outra direcao. frente(f) diz se a face esta na metade da frente. */
export function abrirAchatar(P, frente, o) {
  P.cortar([0,0], [0,-1]); const g = f => (frente(f) ? 'f' : 't')+(pos(P, f)[0] < 0 ? 'e' : 'd'), d = (p, q, a, b) => iso2([[0,0], p, q], [[0,0], a, b]), D = [S,-S], E = [-S,-S], C = [0,-1];
  return P.passo({ ...o, grupo: g, def: { fd: d(D, C, C, E), td: d(D, C, C, D), fe: d(E, C, C, E), te: d(E, C, C, D) }, blocos: ['fd', 'td', 'fe', 'te'].map((x, i) => i === 0 ? ['fd'] : [x]), mover: t => {
    const a = (1-t)*Math.PI/4, b = Math.acos(cl(S/Math.cos(a))), R = [Math.sin(a),-Math.cos(a),0], L = [-R[0],R[1],0], F = [0,-Math.cos(b),Math.sin(b)], B = [0,F[1],-F[2]], G = giro3(O3, [0,1,0], -t*Math.PI/2), r = (p, u, v) => comp3(G, rigido([[0,0], p, C], [O3, u, v])); return t < 1e-9 ? { fd: ID3, td: ID3, fe: ID3, te: ID3 } : { fd: r(D, R, F), td: r(D, R, B), fe: r(E, L, F), te: r(E, L, B) }; } });
}
/** Petala da base passaro. frente: true/false. meia(f): face pertence a essa metade; quad(f): face do quadrante que sobe */
export const PET = (() => { const k = Math.tan(Math.PI/8), p = k/(1+k); return p; })();
export function petala(P, meia, quad, frente, o) {
  const p = PET, z = frente ? 1 : -1, d = [p,-p], e = [-p,-p], T = [0,-1], T1 = [0,1-2*p], X1 = [0,-p]; P.cortar(T, d, meia).cortar(T, e, meia).cortar(e, d, quad);
  const fora = (c, q) => lado(T, q, c)*(q[0] > 0 ? -1 : 1) > 0; const g = f => { const c = pos(P, f); if (!meia(f)) return 'fixo'; const q = c[0] > 0 ? d : e, s = c[0] > 0 ? 'd' : 'e'; if (c[1] < -p*(1+0) || fora(c, q)) { if (fora(c, q)) return (quad(f) ? 'q' : 'r')+s; if (quad(f)) return 'asa'; } return 'fixo'; };
  const X = x => [x*.5,-.5], def = { fixo: null, asa: espelho(e, d) }; for (const [s, q, x] of [['d', d, 1], ['e', e, -1]]) { def['q'+s] = iso2([T, X(x), q], [T1, X1, q]); def['r'+s] = iso2([T, X(x), q], [T, X1, q]); }
  const bl = [['qd','qe'], 'asa', ['rd','re'], 'fixo'];
  return P.passo({ ...o, grupo: g, def, blocos: frente ? bl : [...bl].reverse(), mover: t => { const a = t*Math.PI, q = [0,-p-(1-p)*Math.cos(a), z*(1-p)*Math.sin(a)], r = { fixo: ID3, asa: giro3([...e,0], [...d,0], -z*a) };
    for (const [s, b, x] of [['d', d, 1], ['e', e, -1]]) { if (t < 1e-6) { r['q'+s] = r['r'+s] = ID3; continue; } const B = [...b,0], Y = tresEsferas(q, S, [0,-1,0], S, B, Math.hypot(.5-p, .5-p)), m = [X(x)[0], X(x)[1], 0]; const c = Y.sort((u, v) => (v[0]-u[0])*x)[0]; void m; r['q'+s] = rigido([T, X(x), b], [q, c, B]); r['r'+s] = rigido([T, X(x), b], [[0,-1,0], c, B]); } return r; } });
}
export function tresEsferas(a, ra, b, rb, c, rc) { const s = (u, v) => u.map((q, i) => q-v[i]), d = (u, v) => u[0]*v[0]+u[1]*v[1]+u[2]*v[2], x = s(b, a), l = Math.hypot(...x), ex = x.map(q => q/l), ac = s(c, a), i = d(ex, ac), y = ac.map((q, k) => q-i*ex[k]), m = Math.hypot(...y), ey = y.map(q => q/m), ez = [ex[1]*ey[2]-ex[2]*ey[1], ex[2]*ey[0]-ex[0]*ey[2], ex[0]*ey[1]-ex[1]*ey[0]], X = (ra*ra-rb*rb+l*l)/(2*l), Y = (ra*ra-rc*rc+i*i+m*m-2*i*X)/(2*m), Z = Math.sqrt(Math.max(0, ra*ra-X*X-Y*Y)); return [1, -1].map(g => a.map((q, k) => q+X*ex[k]+Y*ey[k]+g*Z*ez[k])); }
/** Reversa por dentro. K: vertice na espinha; ang(graus): dir da ponta, da linha L e do raio g por onde a aba abre. As duas folhas (frente/tras) abrem
 *  em torno de g ate a ponta poder trocar de lado, e fecham com ela invertida. aba(f): faces das duas folhas; frente(f): folha da frente. resto: 'f'|'t' */
export function reversa(P, { K, ponta, L, g }, aba, frente, o) {
  const G = Math.PI/180, u = a => [Math.cos(a*G), Math.sin(a*G)], v = (a, r = 1) => [K[0]+r*u(a)[0], K[1]+r*u(a)[1]], gu = u(g), sg = Math.sign(gu[0]*u(L)[1]-gu[1]*u(L)[0]), sig = Math.acos(cl(gu[0]*u(L)[0]+gu[1]*u(L)[1])), kap = Math.acos(cl(u(L)[0]*u(ponta)[0]+u(L)[1]*u(ponta)[1])), pu = [-gu[1]*sg, gu[0]*sg];
  P.cortar(K, v(L), aba).cortar(K, v(g), aba); const ld = (a, c) => lado(K, v(a), c); const Gr = f => { const F = frente(f) ? 'f' : 't'; if (!aba(f)) return 'n'+F; const c = pos(P, f); if (ld(L, c)*ld(L, v(ponta)) > 0) return 'p'+F; return ld(g, c)*ld(g, v(L)) > 0 ? 'a'+F : 'n'+F; };
  const M = espelho(K, v(L)), dm = Math.acos(cl(Math.sqrt(Math.max(0, Math.cos(kap)**2-Math.cos(sig)**2))/Math.sin(sig))), a3 = (x, y, z) => [K[0]+x*gu[0]+y*pu[0], K[1]+x*gu[1]+y*pu[1], z];
  return P.passo({ ...o, grupo: Gr, def: { nf: null, nt: null, af: null, at: null, pf: M, pt: M }, blocos: [['nf','af'], ['pf'], ['pt'], ['nt','at']], mover: t => { const d = dm*(t < .5 ? 2*t : 2-2*t), R = Math.hypot(Math.cos(sig), Math.sin(sig)*Math.cos(d)), A = Math.atan2(Math.sin(sig)*Math.cos(d), Math.cos(sig)), h = Math.acos(cl(Math.cos(kap)/R)), e = A+(t < .5 ? h : -h), k3 = [...K,0], D = a3(Math.cos(e), Math.sin(e), 0), r = { nf: ID3, nt: ID3 };
    for (const [n, z] of [['f', 1], ['t', -1]]) { const l = a3(Math.cos(sig), Math.sin(sig)*Math.cos(d), z*Math.sin(sig)*Math.sin(d)); r['a'+n] = rigido([K, v(g), v(L)], [k3, [...v(g),0], l]); const c = [D[0]-k3[0], D[1]-k3[1], D[2]], w = [l[0]-k3[0], l[1]-k3[1], l[2]]; void c; void w; r['p'+n] = rigido([K, v(L), v(ponta)], [k3, l, D]); } return r; } });
}
/** Puxar as pontas do quadradinho: o corpo do barco vira para cima e a vela fica no meio. h = meia altura (AM = h*raiz2). ate = angulo final (PI = plano) */
export function casco(P, { h, frente, aba, ate }, o) {
  P.cortar([-h,-h], [h,-h], f => !aba(f)); const g = f => { const [x, y] = pos(P, f), s = (frente(f) ? 'f' : 't')+(x < 0 ? 'e' : 'd'); return aba(f) ? 'a'+s : y < -h ? 'c'+s : 'vela'; }, m = [1,0,0,-1,0,-2*h], ro = x => iso2([[0,-2*h], [x*h,-h], [0,0]], [[0,0], [x*h,-h], [x*2*h,0]]);
  return P.passo({ ...o, extra: { parcial: ate < Math.PI-1e-9, ...o.extra }, grupo: g, def: { vela: null, cfe: m, cfd: m, cte: m, ctd: m, afe: ro(-1), afd: ro(1), ate: ro(-1), atd: ro(1) }, blocos: [['afe','afd'], ['cfe','cfd'], 'vela', ['cte','ctd'], ['ate','atd']], mover: t => { const a = t*ate, c = Math.cos(a), zb = h*Math.SQRT2/Math.sqrt(1+c*c), r = { vela: ID3 };
    for (const [n, z] of [['f', 1], ['t', -1]]) for (const [s, x] of [['e', -1], ['d', 1]]) { const C = [0,-h-h*c, z*h*Math.sin(a)], M = [x*h,-h,0], D = [0,-h,0], B = [x*(h-zb*c), -h+zb, 0]; r['c'+n+s] = rigido([[0,-2*h], [0,-h], [x*h,-h]], [C, D, M]); r['a'+n+s] = t < 1e-9 ? ID3 : rigido([[0,-2*h], [x*h,-h], [0,0]], [C, M, B]); } return r; } });
}
