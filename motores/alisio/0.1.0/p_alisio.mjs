/** ALÍSIO: avião de papel em fatias. A massa sai das camadas da folha dobrada; cada fatia da asa sente o próprio vento; o ar muda com altura, umidade e chão. */
import { papel, ar, sorteio } from './p_papel.mjs';
const RAD = Math.PI / 180, X = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const corda = (pts, y) => { const xs = []; for (let i = 0; i < pts.length; i++) { const a = pts[i], b = pts[(i + 1) % pts.length]; if (a[1] <= y && b[1] > y || b[1] <= y && a[1] > y) xs.push(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0])); } xs.sort((p, q) => p - q); return xs.length > 1 ? { le: xs[0], c: xs.at(-1) - xs[0] } : { le: 0, c: 0 }; };
/** Dobra a folha de verdade (cantos do bico, meio e asas) e devolve onde cada pedaço de papel foi parar. */
export function camadas(a) {
  let ym = 0, xm = 0; for (const [x, y] of a.pts) { ym = Math.max(ym, y); xm = Math.max(xm, x); } const k = a.quilha ?? 25, xt = Math.max(1, a.pts.filter(q => q[1] >= ym - .5)[0][0]), W2 = ym + k, H = xm, n = 70, nx = n, ny = Math.max(12, Math.round(n * W2 / H)), dA = H / nx * W2 / ny, p = [], L = Math.hypot(xt, W2), u = [xt / L, W2 / L]; let fora = 0;
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { let x = (i + .5) * H / nx, y = (j + .5) * W2 / ny; const lado = u[0] * y - u[1] * x; let dob = false; // canto além da linha bico → borda: reflete
    if (lado > 0) { const d = 2 * (x * u[0] + y * u[1]); [x, y] = [d * u[0] - x, d * u[1] - y]; dob = true; }
    if (y > k) { const c = corda(a.pts, y - k); if (x < c.le - 1 || x > c.le + c.c + 1) { fora++; continue; } p.push([x, y - k, 0, dob]); } else p.push([x, 0, Math.abs(y) - k, dob]); }
  return { p, dA, k, ym, xm, folha: [2 * W2, H], recorte: fora * dA * 2 };
}
export function aviao(a, amb = {}) {
  const pap = papel({ tipo: amb.papel, gramatura: amb.gramatura ?? a.gsm, umidade: amb.umidade }), C = camadas(a), N = amb.fatias ?? 12, dy = C.ym / N, fat = []; let S = 0, mac = 0; for (let i = 0; i < N; i++) { const y = (i + .5) * dy, c = corda(a.pts, y); if (c.c <= 0) continue; const s = c.c * dy / 1e6; fat.push({ y: y / 1000, le: c.le / 1000, c: c.c / 1000, s }); S += s; mac += s * c.c / 1000; }
  mac /= S; const b = 2 * C.ym / 1000, AR = b * b / (2 * S), mp = pap.massa_m2 * C.dA / 1e6; let m = 0, mx = 0, mz = 0, g0 = (a.diedro ?? 0) * RAD, las = (a.lastro ?? 0) / 1000; for (const [x, y, z] of C.p) { m += 2 * mp; mx += 2 * mp * x / 1000; mz += 2 * mp * (y ? y * Math.sin(g0) : z) / 1000; } const papelMassa = m; m += las; mx += las * .06 * C.xm / 1000; mz -= las * C.k / 2000; const xcg = a.cg ?? mx / m, zcg = mz / m; let Ix = 1e-9, Iy = 1e-9, Iz = 1e-9; for (const [x, y, z] of C.p) { const X0 = x / 1000 - xcg, Y = y / 1000 * Math.cos(g0), Z = (y ? y * Math.sin(g0) : z) / 1000 - zcg; Ix += 2 * mp * (Y * Y + Z * Z); Iy += 2 * mp * (X0 * X0 + Z * Z); Iz += 2 * mp * (X0 * X0 + Y * Y); } { const X0 = .06 * C.xm / 1000 - xcg; Iy += las * X0 * X0; Iz += las * X0 * X0; }
  if (a.massa) { const f = a.massa / m; m = a.massa; Ix *= f; Iy *= f; Iz *= f; }
  // rigidez da dobra da asa e da própria asa: a asa sobe quando carrega peso
  const cam = 1 + C.p.filter(q => q[1] && q[3]).length / Math.max(1, C.p.filter(q => q[1] && !q[3]).length), Lr = C.xm / 1000, kasa = 1 / (1 / (pap.vinco * cam * Lr) + C.ym / 1000 / (6 * pap.rigidez_n(cam) * Lr));
  return { a, pap, fat, S: 2 * S, b, mac, AR, m, xcg, zcg, Ix, Iy, Iz, L: Lr, k: C.k / 1000, g0, prof: (a.prof ?? 3) * RAD, kasa, camadas: cam, papelMassa, folha: C.folha, recorte: C.recorte / 1e6, forma: a.forma ?? .01, dam: 1.2 * Math.PI / 4 };
}
/** Placa fina: colado, com vórtice de borda nas asas curtas, e estolado; valores da placa medida por Li e colegas (JFM, 2022) no limite de asa comprida. */
export function placa(AR, al, Re, forma = .01) {
  const s = Math.sin(al), c = Math.cos(al), aa = Math.min(Math.abs(al), Math.PI - Math.abs(al)), Kp = 2 * Math.PI * AR / (2 + Math.sqrt(4 + 1.46 * AR * AR)), cur = 1 / (1 + (AR / 2) ** 2), a0 = (14 + 18 * cur) * RAD, f = .5 * (1 - Math.tanh((aa - a0) / (6 * RAD))), col = Kp * s * Math.abs(c) + Math.PI * cur * s * Math.abs(s), est = 1.9 * s; const fr = .2 + .25 / (1 + (AR / 1.3) ** 2), Rm = Math.max(200, Re), cd0 = 2 * 1.328 / Math.sqrt(Rm) * (1 + 1.7 / Math.sqrt(Rm)) * 1.1 + forma;
  return { cn: f * col + (1 - f) * est, ca: cd0 * c * (.4 + .6 * f), cp: Math.min(.5, f * Math.min(.5, fr + 3.5 * (1 - cur) * aa * aa) + (1 - f) * (.5 - .2 * (1 - aa / (Math.PI / 2)))), kp: Kp, colado: f };
}
function forcas(G, v, w, A, gam, chao) {
  const F = [0, 0, 0], M = [0, 0, 0]; let est = 0, up = 0; const cg = Math.cos(gam), sg = Math.sin(gam);
  const soma = (r, f) => { const t = X(r, f); for (let i = 0; i < 3; i++) { F[i] += f[i]; M[i] += t[i]; } };
  for (const s of G.fat) for (const e of [1, -1]) {
    const n = [0, -e * sg, cg], r0 = [G.xcg - s.le - .5 * s.c, e * s.y * cg, s.y * sg - G.zcg], wr = X(w, r0), u = [v[0] + wr[0], v[1] + wr[1], v[2] + wr[2]], vn = u[1] * n[1] + u[2] * n[2], U2 = u[0] * u[0] + vn * vn, al = Math.atan2(-vn, u[0]), Re = Math.sqrt(U2) * s.c / A.nu, p = placa(G.AR, al, Re, G.forma), q = .5 * A.rho * U2 * s.s;
    // perto do chão a esteira não desce: menos arrasto para a mesma sustentação
    const cn = p.cn * (1 + .12 * chao), rx = al > Math.PI / 2 || al < -Math.PI / 2 ? 1 - p.cp : p.cp, x = G.xcg - s.le - rx * s.c, fn = q * cn, fa = -q * p.ca + fn * Math.sin(Math.abs(al)) * Math.sign(fn * al || 1) * .35 * chao * (Math.abs(al) < .4 ? 1 : 0); soma([x, r0[1], r0[2]], [fa, fn * n[1], fn * n[2]]);
    // borda de trás levantada: empurra a cauda para baixo
    if (G.prof) { const z = -q * p.kp * .4 * Math.sin(G.prof) * p.colado * Math.max(0, Math.cos(al)); soma([G.xcg - s.le - .65 * s.c, r0[1], r0[2]], [-Math.abs(z) * Math.sin(G.prof), z * n[1], z * n[2]]); }
    if (p.colado < .5) est++; up += Math.max(0, fn) * s.y;
  }
  const nq = 4, ARq = Math.max(.1, 2 * G.k / G.L); if (G.k > 0) for (let i = 0; i < nq; i++) { const xi = (i + .5) / nq * G.L, r = [G.xcg - xi, 0, -G.k / 2 - G.zcg], wr = X(w, r), ux = v[0] + wr[0], uy = v[1] + wr[1], U2 = ux * ux + uy * uy, be = Math.atan2(uy, ux), p = placa(ARq, be, Math.sqrt(U2) * G.L / A.nu, 0), q = .5 * A.rho * U2 * G.k * G.L / nq * .6; soma(r, [-q * p.ca, -q * p.cn, 0]); }
  return { F, M, est: est / (2 * G.fat.length), up };
}
/** Voo de planeio equilibrado: ângulo, velocidade e quantos metros anda por metro que desce. */
export function planeio(G, amb = {}) {
  const A = ar(amb), g = amb.g ?? 9.81, mom = (al, V, gam) => { const v = [V * Math.cos(al), 0, -V * Math.sin(al)], r = forcas(G, v, [0, 0, 0], A, gam, 0); return { cm: -r.M[1], F: Math.hypot(r.F[0], r.F[2]), L: r.F[0] * Math.sin(al) + r.F[2] * Math.cos(al), D: -(r.F[0] * Math.cos(al) - r.F[2] * Math.sin(al)), up: r.up }; };
  let V = 4, gam = G.g0, m = null; for (let it = 0; it < 12; it++) { let a = null; for (let d = -4; d < 34; d += .5) { const x = mom(d * RAD, V, gam).cm, y = mom((d + .5) * RAD, V, gam).cm; if (x > 0 && y <= 0) { a = (d + .5 * x / (x - y || 1)) * RAD; break; } } if (a === null) return { equilibrio: false, motivo: mom(8 * RAD, V, gam).cm > 0 ? 'cauda pesada: levanta o bico e estola' : 'bico pesado: mergulha' }; m = { al: a, ...mom(a, V, gam) }; V = Math.min(40, V * Math.sqrt(G.m * g / m.F)); gam = G.g0 + Math.min(.7, m.up / 2 / G.kasa * (G.m * g / m.F)); }
  return { equilibrio: m.L > 0, motivo: m.L > 0 ? 'planeia' : 'bico pesado: mergulha', alfa_graus: m.al / RAD, velocidade: V, planeio: m.L / m.D, desce: V * Math.sin(Math.atan2(m.D, m.L)), diedro_em_voo_graus: gam / RAD };
}
/** Procura o clipe no bico e a borda de trás que dão o melhor planeio; confere cada finalista voando de verdade. */
export function acertar(a, amb = {}, alvo = 'distancia') {
  const L = []; for (const lastro of [0, .25, .5, .75, 1, 1.5, 2, 3]) for (const prof of [0, 1, 2, 3, 5, 7, 10]) { const G = aviao({ ...a, lastro, prof }, amb), p = planeio(G, amb); if (p.equilibrio && p.alfa_graus < 16) L.push({ lastro, prof, p, G }); }
  L.sort((x, y) => alvo === 'tempo' ? x.p.desce - y.p.desce : y.p.planeio - x.p.planeio); let m = null; for (const c of L.slice(0, 10)) for (const angulo of alvo === 'tempo' ? [5, 25, 45] : [0, 6, 12]) { const velocidade = Math.min(alvo === 'tempo' ? 14 : 10, c.p.velocidade * (alvo === 'tempo' ? 2.2 : 1.15)), v = voar(c.G, { ...amb, velocidade, angulo, altura: amb.altura ?? 1.8 }), n = alvo === 'tempo' ? v.tempo : v.dist; if (!m || n > m.nota) m = { nota: n, lastro: c.lastro, prof: c.prof, angulo, velocidade, planeio: c.p, distancia: v.dist, tempo: v.tempo }; } return m;
}
const mq = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
export const rot = (q, v) => { const c = [q[1] * v[2] - q[2] * v[1] + q[3] * v[0], q[2] * v[0] - q[0] * v[2] + q[3] * v[1], q[0] * v[1] - q[1] * v[0] + q[3] * v[2]]; return [v[0] + 2 * (q[1] * c[2] - q[2] * c[1]), v[1] + 2 * (q[2] * c[0] - q[0] * c[2]), v[2] + 2 * (q[0] * c[1] - q[1] * c[0])]; };
export function voar(G, p = {}, lim) {
  const A = ar(p), g = p.g ?? 9.81, R = sorteio(p.semente ?? 1), th = (p.angulo ?? 5) * RAD, v0 = p.velocidade ?? 5, h0 = p.altura ?? 1.8, W10 = p.vento ?? [0, 0, 0], z0 = p.rugosidade ?? .03, w0 = Math.hypot(...W10), sig = (p.rajada ?? 0) / 100 * (.3 + .45 * w0), Lt = 6, dt = p.passo ?? .002, inc = (p.inclina ?? 0) * RAD, m = G.m, term = p.termica ?? 0;
  let pos = [0, 0, h0], vel = [v0 * Math.cos(th), 0, v0 * Math.sin(th)], q = mq([0, -Math.sin(th / 2), 0, Math.cos(th / 2)], [Math.sin(inc / 2), 0, 0, Math.cos(inc / 2)]), w = [0, 0, 0], gam = G.g0, gd = 0, tb = [0, 0, 0], t = 0, n = 0, est = 0, alt = h0, vm = v0, bordo = false; const tr = [], Tm = p.tempo_maximo ?? 40; let lanc = p.impulso ?? 0;
  while (pos[2] > 0 && t < Tm) {
    // vento cresce com a altura e a turbulência tem memória, em vez de ondas repetidas
    const ga = pos[2] > z0 ? Math.log((pos[2] + z0) / z0) / Math.log(10 / z0 + 1) : 0, Va = Math.max(1, Math.hypot(...vel)), ex = Math.exp(-dt * Va / Lt), sg = Math.sqrt(1 - ex * ex); if (sig) for (let i = 0; i < 3; i++) tb[i] = tb[i] * ex + sig * [1, .8, .5][i] * sg * R.n(); const vz = Math.min(1, pos[2] / 3), ven = [W10[0] * ga + tb[0], W10[1] * ga + tb[1], W10[2] * vz + tb[2] * vz + term * vz], rel = [vel[0] - ven[0], vel[1] - ven[1], vel[2] - ven[2]], vb = rot([-q[0], -q[1], -q[2], q[3]], rel), V = Math.hypot(...vb), hb = 16 * Math.max(.01, pos[2]) / G.b, chao = 1 - hb * hb / (1 + hb * hb), r = forcas(G, vb, w, A, gam, chao), F = rot(q, r.F), ac = [F[0] / m, F[1] / m, F[2] / m - g];
    if (lim) for (const e of [0, 1]) { const d = pos[e] - lim[e], x = Math.abs(d) - 210; if (x > 0) { ac[e] -= Math.sign(d) * x * 1.2; bordo = true; } }
    // massa de ar que a placa arrasta freia só a aceleração perpendicular à asa
    const ma = G.dam * A.rho * G.S * G.mac * .5, nb = rot(q, [0, 0, 1]), an = ac[0] * nb[0] + ac[1] * nb[1] + ac[2] * nb[2], k = an * (1 / (1 + ma / m) - 1); for (let i = 0; i < 3; i++) { ac[i] += k * nb[i]; vel[i] += ac[i] * dt; pos[i] += vel[i] * dt; }
    const Ia = ma * G.b * G.b / 16, Ib = ma * G.mac * G.mac / 12, I = [G.Ix + Ia, G.Iy + Ib, G.Iz]; w[0] += dt * (r.M[0] - (I[2] - I[1]) * w[1] * w[2]) / I[0]; w[1] += dt * (r.M[1] - (I[0] - I[2]) * w[2] * w[0]) / I[1]; w[2] += dt * (r.M[2] - (I[1] - I[0]) * w[0] * w[1]) / I[2]; for (let i = 0; i < 3; i++) w[i] = Math.max(-80, Math.min(80, w[i]));
    const d = mq(q, [w[0], w[1], w[2], 0]); q = q.map((x, i) => x + .5 * dt * d[i]); const nq = Math.hypot(...q); q = q.map(x => x / nq);
    const alvo = G.g0 + Math.max(-.3, Math.min(.9, r.up / 2 / G.kasa)); gam += (alvo - gam) * Math.min(1, dt / .03);
    t += dt; n++; alt = Math.max(alt, pos[2]); vm = Math.max(vm, V); est += r.est > .5; if (n % (p.cada ?? 10) === 0) tr.push({ t, p: [...pos], v: [...vel], V, q: [...q], al: Math.atan2(-vb[2], vb[0]), diedro: gam });
  }
  const dist = Math.hypot(pos[0], pos[1]); return { tempo: t, dist: pos[0] < 0 ? -dist : dist, x: pos[0], y: pos[1], alt, vmax: vm, estol: est / n, tr, bordo, ar: A };
}
