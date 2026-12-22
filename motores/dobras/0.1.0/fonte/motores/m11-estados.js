// M11 - Papel por estados planos. O papel e' um conjunto de faces; cada estado guarda, por face, a isometria exata
// papel -> plano e a ordem de camadas. Um PASSO liga dois estados por um movimento em que cada face so gira e anda (nunca estica).
// Isometria 2D: [a,b,c,d,tx,ty]  (x,y) -> (a x + b y + tx, c x + d y + ty).   Transformacao 3D: {R:[9], t:[3]} aplicada a (x,y,0) do estado.
export const ID2 = [1,0,0,1,0,0];
export const ap2 = (m, p) => [m[0]*p[0]+m[1]*p[1]+m[4], m[2]*p[0]+m[3]*p[1]+m[5]];
export const comp2 = (m, n) => [m[0]*n[0]+m[1]*n[2], m[0]*n[1]+m[1]*n[3], m[2]*n[0]+m[3]*n[2], m[2]*n[1]+m[3]*n[3], m[0]*n[4]+m[1]*n[5]+m[4], m[2]*n[4]+m[3]*n[5]+m[5]];
export const det2 = m => m[0]*m[3]-m[1]*m[2];
export const espelho = (p, q) => { const l = Math.hypot(q[0]-p[0], q[1]-p[1]), x = (q[0]-p[0])/l, y = (q[1]-p[1])/l, a = 2*x*x-1, b = 2*x*y; return [a, b, b, -a, p[0]-a*p[0]-b*p[1], p[1]-b*p[0]+a*p[1]]; };
/** isometria 2D que leva os 3 pontos p nos 3 pontos q */
export const iso2 = (p, q) => { const u = [p[1][0]-p[0][0], p[1][1]-p[0][1]], v = [p[2][0]-p[0][0], p[2][1]-p[0][1]], U = [q[1][0]-q[0][0], q[1][1]-q[0][1]], V = [q[2][0]-q[0][0], q[2][1]-q[0][1]], D = u[0]*v[1]-u[1]*v[0]; const a = (U[0]*v[1]-V[0]*u[1])/D, b = (V[0]*u[0]-U[0]*v[0])/D, c = (U[1]*v[1]-V[1]*u[1])/D, d = (V[1]*u[0]-U[1]*v[0])/D; return [a, b, c, d, q[0][0]-a*p[0][0]-b*p[0][1], q[0][1]-c*p[0][0]-d*p[0][1]]; };
const sub = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], cr = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], uni = a => { const l = Math.hypot(...a); return a.map(q => q/l); };
export const ID3 = { R: [1,0,0,0,1,0,0,0,1], t: [0,0,0] };
export const ap3 = (T, p) => { const z = p[2] ?? 0, { R, t } = T; return [R[0]*p[0]+R[1]*p[1]+R[2]*z+t[0], R[3]*p[0]+R[4]*p[1]+R[5]*z+t[1], R[6]*p[0]+R[7]*p[1]+R[8]*z+t[2]]; };
export const comp3 = (A, B) => { const R = []; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) R.push(A.R[3*i]*B.R[j]+A.R[3*i+1]*B.R[3+j]+A.R[3*i+2]*B.R[6+j]); return { R, t: ap3(A, B.t) }; };
/** giro de ang em torno da reta p->q (3D) */
export const giro3 = (p, q, ang) => { const k = uni(sub(q, p)), c = Math.cos(ang), s = Math.sin(ang), v = 1-c, [x, y, z] = k, R = [c+x*x*v, x*y*v-z*s, x*z*v+y*s, y*x*v+z*s, c+y*y*v, y*z*v-x*s, z*x*v-y*s, z*y*v+x*s, c+z*z*v], T = { R, t: [0,0,0] }, r = ap3(T, p); T.t = sub(p, r); return T; };
/** movimento rigido que leva o triangulo plano (3 pontos 2D) no triangulo 3D congruente */
export const rigido = (p, q) => { const b = (o, a, c) => { const x = uni(sub(a, o)), z = uni(cr(sub(a, o), sub(c, o))); return [x, cr(z, x), z]; }, P = p.map(a => [a[0], a[1], a[2] ?? 0]), A = b(...P), B = b(...q), R = []; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) R.push(B[0][i]*A[0][j]+B[1][i]*A[1][j]+B[2][i]*A[2][j]); const T = { R, t: [0,0,0] }; T.t = sub(q[0], ap3(T, P[0])); return T; };
export const lado = (p, q, r) => (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);
export const centro = P => { let A = 0, x = 0, y = 0; for (let i = 0; i < P.length; i++) { const [a, b] = P[i], [c, d] = P[(i+1)%P.length], w = a*d-c*b; A += w; x += w*(a+c); y += w*(b+d); } return [x/(3*A), y/(3*A)]; };
const EPS = 1e-9;
export class Papel {
  /** faces[i] = {P: poligono no papel, iso: [por estado], f: {} marcas} ; ordem[s] = ids da FRENTE para o FUNDO */
  constructor(P) { this.faces = [{ P, iso: [ID2] }]; this.ordem = [[0]]; this.passos = []; }
  get s() { return this.ordem.length-1; }
  img(i, s = this.s) { const f = this.faces[i]; return f.P.map(p => ap2(f.iso[s], p)); }
  meio(i, s = this.s) { return ap2(this.faces[i].iso[s], centro(this.faces[i].P)); }
  /** corta as faces escolhidas pela reta (p,q) dada no plano do estado atual. Vale para todo o historico */
  cortar(p, q, sel = () => true) { const N = this.faces.length; for (let i = 0; i < N; i++) { const f = this.faces[i]; if (!sel(f, i)) continue; const Q = this.img(i), L = Math.hypot(q[0]-p[0], q[1]-p[1]), d = Q.map(r => { const v = lado(p, q, r)/L; return Math.abs(v) < EPS ? 0 : v; }); if (!(d.some(v => v > 0) && d.some(v => v < 0))) continue;
      const A = [], B = []; for (let k = 0; k < Q.length; k++) { const n = (k+1)%Q.length; if (d[k] >= 0) A.push(f.P[k]); if (d[k] <= 0) B.push(f.P[k]); if (d[k]*d[n] < 0) { const t = d[k]/(d[k]-d[n]), r = [f.P[k][0]+t*(f.P[n][0]-f.P[k][0]), f.P[k][1]+t*(f.P[n][1]-f.P[k][1])]; A.push(r); B.push(r); } }
      f.P = A; const j = this.faces.length; this.faces.push({ P: B, iso: [...f.iso], g: f.g && [...f.g] }); for (const o of this.ordem) o.splice(o.indexOf(i)+1, 0, j); } return this; }
  /** Cria o estado seguinte. grupo(f,i) -> nome; def[nome] = {iso2?: isometria aplicada depois da atual}; blocos = nomes da frente para o fundo.
   *  A ordem dentro do bloco se mantem, ou inverte se o grupo virou de lado. mover(t) -> {nome: transformacao 3D} */
  passo({ titulo, texto = '', grupo, def, blocos, mover, vista = null, dur = 1, extra = {}, pivo = false }) {
    const s = this.s, G = this.faces.map((f, i) => grupo(f, i)); this.faces.forEach((f, i) => { if (!(G[i] in def)) throw new Error('face sem grupo: '+G[i]); f.iso.push(def[G[i]] ? comp2(def[G[i]], f.iso[s]) : f.iso[s]); });
    const o = []; for (const b of blocos) { const l = this.ordem[s].filter(i => (Array.isArray(b) ? b : [b]).includes(G[i])); const nome = Array.isArray(b) ? b[0] : b; if (def[nome] && det2(def[nome]) < 0) l.reverse(); o.push(...l); } if (o.length !== this.faces.length) throw new Error('blocos incompletos em '+titulo+': '+o.length+' de '+this.faces.length);
    this.ordem.push(o); this.passos.push({ titulo, texto, grupoDe: grupo, chave: null, de: s, para: s+1, mover, vista, dur, extra, pivo }); this.faces.forEach((f, i) => (f.g ??= [])[s] = G[i]); return this; }
  /** Dobra(s) simples: [{p,q, move:[x,y] ponto do lado que se mexe, sel, frente:true|false}] simultaneas */
  dobrar(titulo, ds, o = {}) { for (const d of ds) this.cortar(d.p, d.q, d.sel); const s = this.s, g = (f) => { const c = ap2(f.iso[s], centro(f.P)); for (let k = 0; k < ds.length; k++) { const d = ds[k]; if ((!d.sel || d.sel(f)) && lado(d.p, d.q, c)*lado(d.p, d.q, d.move) > 0) return 'm'+k; } return 'fixo'; };
    const def = { fixo: null }; ds.forEach((d, k) => def['m'+k] = espelho(d.p, d.q)); const fr = ds.map((d, k) => 'm'+k).filter((_, k) => ds[k].frente !== false), tr = ds.map((d, k) => 'm'+k).filter((_, k) => ds[k].frente === false);
    const ang = o.angulo ?? Math.PI; return this.passo({ titulo, ...o, pivo: true, grupo: g, def, blocos: [...fr, 'fixo', ...tr], mover: t => { const r = { fixo: ID3 }; ds.forEach((d, k) => { const sg = Math.sign(lado(d.p, d.q, d.move))*(d.frente === false ? -1 : 1); r['m'+k] = giro3([...d.p, 0], [...d.q, 0], sg*ang*t); }); return r; } }); }
  /** desfaz o ultimo passo: volta ao estado anterior com o movimento ao contrario (vinco marcado) */
  abrir(titulo, o = {}) { const p = this.passos[this.passos.length-1], s = this.s; this.faces.forEach(f => { f.iso.push(f.iso[p.de]); f.g[s] = f.g[p.de]; }); this.ordem.push([...this.ordem[p.de]]); const e = f => f.g[p.de]; void e; this.passos.push({ titulo, texto: '', dur: .6, vista: p.vista, extra: {}, pivo: p.pivo, ...o, de: s, para: s+1, volta: p.de, mover: t => p.mover(1-t) }); return this; }
  /** termina o preparo: nivela camadas, liga vizinhos */
  fechar() { this.vizinhos = vizinhanca(this.faces); this.nivel = this.ordem.map((_, s) => niveis(this, s)); this.dobrada = this.ordem.map((_, s) => this.vizinhos.map(v => det2(this.faces[v.a].iso[s])*det2(this.faces[v.b].iso[s]) < 0)); return this; }
  /** Nas dobras simples o maco gira em torno da SUPERFICIE da pilha: oz = altura do eixo, off = distancia ate ele.
   *  transformacao 3D (papel -> espaco) da face i no passo k, instante t; tambem o deslocamento de camada */
  pose(k, t, h = 0) { const p = this.passos[k], T = p.mover(t), base = p.volta ?? p.de; return this.faces.map((f, i) => { const m = f.iso[base], M = comp3(T[f.g[p.de]], { R: [m[0], m[1], 0, m[2], m[3], 0, 0, 0, det2(m)], t: [m[4], m[5], 0] }); const a = det2(f.iso[p.de])*this.nivel[p.de][i], b = det2(f.iso[p.para])*this.nivel[p.para][i]; if (p.pivo && det2(f.iso[p.de])*det2(f.iso[p.para]) < 0) { const z0 = this.nivel[p.de][i], z1 = this.nivel[p.para][i]; return { M, off: h*det2(f.iso[p.de])*(z0-z1)/2, oz: h*(z0+z1)/2 }; } return { M, off: h*(a+(b-a)*t), oz: 0 }; }); }
}
/** segmentos comuns entre faces do papel (aceita vertices em T) */
export function vizinhanca(F) { const E = [], V = []; F.forEach((f, i) => f.P.forEach((p, k) => E.push([p, f.P[(k+1)%f.P.length], i]))); const borda = [];
  E.forEach(([p, q, i], x) => { const L = Math.hypot(q[0]-p[0], q[1]-p[1]), u = [(q[0]-p[0])/L, (q[1]-p[1])/L], usado = []; E.forEach(([r, s, j], y) => { if (i === j) return; if (Math.abs(lado(p, q, r))/L > 1e-8 || Math.abs(lado(p, q, s))/L > 1e-8) return; const a = (r[0]-p[0])*u[0]+(r[1]-p[1])*u[1], b = (s[0]-p[0])*u[0]+(s[1]-p[1])*u[1], lo = Math.max(0, Math.min(a, b)), hi = Math.min(L, Math.max(a, b)); if (hi-lo > 1e-7) { usado.push([lo, hi]); if (y > x) V.push({ a: i, b: j, p: [p[0]+u[0]*lo, p[1]+u[1]*lo], q: [p[0]+u[0]*hi, p[1]+u[1]*hi] }); } }); usado.sort((a, b) => a[0]-b[0]); let c = 0; for (const [l, h] of [...usado, [L, L]]) { if (l-c > 1e-7) borda.push({ a: i, p: [p[0]+u[0]*c, p[1]+u[1]*c], q: [p[0]+u[0]*l, p[1]+u[1]*l] }); c = Math.max(c, h); } }); V.borda = borda; return V; }
/** area da intersecao de dois poligonos convexos > eps ? */
export function sobrepoem(A, B, eps = 1e-7) { const o = P => { let a = 0; P.forEach((p, i) => { const q = P[(i+1)%P.length]; a += p[0]*q[1]-q[0]*p[1]; }); return a; }; if (o(A) < 0) A = [...A].reverse(); if (o(B) < 0) B = [...B].reverse(); let R = A; for (let i = 0; i < B.length && R.length; i++) { const p = B[i], q = B[(i+1)%B.length], N = []; for (let k = 0; k < R.length; k++) { const a = R[k], b = R[(k+1)%R.length], x = lado(p, q, a), y = lado(p, q, b); if (x >= 0) N.push(a); if (x*y < 0) { const t = x/(x-y); N.push([a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])]); } } R = N; } return R.length > 2 && Math.abs(o(R))/2 > eps; }
/** altura de cada face na pilha (0 = fundo); faces planas vizinhas ficam no mesmo nivel quando da */
function niveis(P, s) { const n = P.faces.length, I = P.faces.map((_, i) => P.img(i, s)), o = [...P.ordem[s]].reverse(), pos = []; o.forEach((f, k) => pos[f] = k); const pai = I.map((_, i) => i), rz = i => pai[i] === i ? i : (pai[i] = rz(pai[i])); for (const v of P.vizinhos) if (det2(P.faces[v.a].iso[s])*det2(P.faces[v.b].iso[s]) > 0) pai[rz(v.a)] = rz(v.b);
  const S = []; for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) if (pos[i] < pos[j] && sobrepoem(I[i], I[j])) S.push([i, j]); const tenta = c => { const z = new Array(n).fill(0); for (let k = 0; k <= n+1; k++) { let mu = false; for (const [i, j] of S) if (z[c(j)] < z[c(i)]+1) { z[c(j)] = z[c(i)]+1; mu = true; } if (!mu) return I.map((_, i) => z[c(i)]); } return null; }; const z = tenta(rz) ?? tenta(i => i), m = Math.max(...z)/2; return z.map(q => q-m); }
