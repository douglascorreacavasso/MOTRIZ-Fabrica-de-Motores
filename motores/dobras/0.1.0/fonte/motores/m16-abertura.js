/* M16 — Abertura da vela com vinco que rola
 *
 * Passo 12 do barco: puxa-se o papel do fundo, a vela (o "chapeuzinho") deixa de ser
 * uma folha dobrada e vira uma pirâmide, e o casco cede papel para ela.
 *
 * Por que precisa de um motor próprio: no meio da quilha os vincos se cruzam em 90°.
 * Com vincos fixos e faces rígidas, a vela só abriria com o casco colado nela. No papel
 * de verdade o vinco da quilha ROLA: o fundo vira uma ponta e parte do casco passa a
 * ser vela. Aqui isso é exato: a cada instante o papel é cortado na quilha daquele
 * instante e cada pedaço só gira, sem esticar.
 *
 * Medidas em unidades de h (meia diagonal da vela). Em cada quarto do barco:
 *   O  topo da vela      A  canto da vela (plano z=0)     K  fundo da quilha (plano x=0)
 *   T  meio da borda do casco (plano x=0)                 S  ponta do barco (plano z=0)
 *   mu   abertura da vela: ângulo entre o eixo e a linha O-K
 *   psi  abertura do casco: ângulo entre a vertical e a linha K-T
 *   k    quanto a quilha já rolou: |OK| = 1+k e |KT| = 1-k
 * A folha impõe |AT| = raiz(2), o que dá a relação fechada
 *   psi = atan(k / tan mu) + atan2((1+k)cos mu - 1/cos mu, (1+k) sen mu)
 */
import { ap2, centro, det2, rigido, comp3, vizinhanca } from './m11-estados.js';

const M16_R2 = Math.SQRT2;

export function m16Psi(k, mu) {
  return Math.atan2(k, Math.tan(mu)) +
    Math.atan2((1 + k) * Math.cos(mu) - 1 / Math.cos(mu), (1 + k) * Math.sin(mu));
}

function m16Rolagem(mu, psi) {
  let a = 0, b = 1;
  if (m16Psi(a, mu) > psi || m16Psi(b, mu) < psi) throw new Error("M16: abertura impossível para esta folha");
  for (let i = 0; i < 60; i++) { const m = (a + b) / 2; m16Psi(m, mu) > psi ? b = m : a = m; }
  return (a + b) / 2;
}

/* Pontos do quarto direito da frente, com O na origem. */
export function m16Pontos(mu, psi) {
  mu = Math.max(mu, 1e-7);
  const k = m16Rolagem(mu, psi);
  const ca = Math.SQRT1_2 / Math.cos(mu);
  const A = [M16_R2 * Math.sqrt(1 - ca * ca), -M16_R2 * ca, 0];
  const K = [0, -(1 + k) * Math.cos(mu), (1 + k) * Math.sin(mu)];
  const T = [0, K[1] + (1 - k) * Math.cos(psi), K[2] + (1 - k) * Math.sin(psi)];
  const r2 = 4 - T[2] * T[2], dx = A[0], dy = A[1] - T[1], d = Math.hypot(dx, dy);
  const a = (r2 - 2 + d * d) / (2 * d), b = Math.sqrt(r2 - a * a);
  const S = [(a * dx - b * dy) / d, T[1] + (a * dy + b * dx) / d, 0];
  return { k, O: [0, 0, 0], A, K, T, S };
}

/* Acrescenta o passo ao modelo `n`, logo depois do corpo do barco.
 * h: tamanho da vela; frente(face): pertence ao lado da frente; de: ângulo em que o corpo parou. */
export function abrirVela(n, { h, frente, de, mu, psi }, dados) {
  const ult = n.passos[n.passos.length - 1], base = ult.de, fim = n.s;
  const psi0 = Math.PI - de;
  const info = n.faces.map((f, i) => {
    const c = ap2(f.iso[base], centro(f.P)), g = f.g[base];
    return { tipo: g === "vela" ? "v" : g[0], z: frente(f) ? 1 : -1, x: c[0] < 0 ? -1 : 1 };
  });
  const quadro = (t, esp = 6e-4) => {
    const Q = m16Pontos(mu * t, psi0 + (psi - psi0) * t), { k } = Q;
    const p3 = (P, q) => [P[0] * q.x * h, P[1] * h, P[2] * q.z * h];
    const mapa = {};
    for (const x of [-1, 1]) for (const z of [-1, 1]) {
      const q = { x, z }, id = "" + x + z, A2 = [x * h, -h];
      // o papel é o mesmo; o que muda é a que plano cada pedaço pertence
      mapa["v" + id] = rigido([[0, 0], A2, [0, -h * (1 + k)]], [Q.O, Q.A, Q.K].map(P => p3(P, q)));
      mapa["c" + id] = rigido([[0, -2 * h], A2, [0, -h * (1 + k)]], [Q.T, Q.A, Q.K].map(P => p3(P, q)));
      mapa["a" + id] = rigido([[0, -2 * h], A2, [0, 0]], [Q.T, Q.A, Q.S].map(P => p3(P, q)));
    }
    const faces = [], poses = [], nivel = [], tipo = [];
    const poe = (f, i, P, tp) => {
      const o = info[i], rolou = tp === "v", e = rolou ? base : fim, c = f.iso[base], niv = n.nivel[e][i];
      faces.push({ P, iso: [f.iso[e]] });
      nivel.push(niv);
      tipo.push({ ...o, tipo: tp, orig: i });
      poses.push({
        M: comp3(mapa[tp + o.x + o.z], { R: [c[0], c[1], 0, c[2], c[3], 0, 0, 0, det2(c)], t: [c[4], c[5], 0] }),
        off: esp * det2(f.iso[e]) * niv, oz: 0
      });
    };
    n.faces.forEach((f, i) => {
      const o = info[i];
      if (o.tipo !== "c" || k < 1e-6) return poe(f, i, f.P, o.tipo);
      // corta a face do casco na quilha deste instante (linha A-K)
      const lado = P => { const q = ap2(f.iso[base], P); return q[1] + h + k * (h - Math.abs(q[0])); };
      const cima = [], baixo = [];
      f.P.forEach((P, j) => {
        const N = f.P[(j + 1) % f.P.length], a = lado(P), b = lado(N), z = 1e-10;
        if (a >= -z) cima.push(P);
        if (a <= z) baixo.push(P);
        if ((a > z && b < -z) || (a < -z && b > z)) {
          const u = a / (a - b), C = [P[0] + u * (N[0] - P[0]), P[1] + u * (N[1] - P[1])];
          cima.push(C); baixo.push(C);
        }
      });
      if (cima.length > 2 && cima.some(P => lado(P) > 1e-10)) poe(f, i, cima, "v");
      if (baixo.length > 2 && baixo.some(P => lado(P) < -1e-10)) poe(f, i, baixo, "c");
    });
    const vizinhos = vizinhanca(faces), dobrada = [];
    for (const v of vizinhos) {
      const a = tipo[v.a], b = tipo[v.b];
      const meio = a.x !== b.x && a.z === b.z;
      const plano = det2(faces[v.a].iso[0]) * det2(faces[v.b].iso[0]) > 0;
      // cor da emenda: fora da vela aparece um lado do papel; fora do casco, o outro
      const quilha = a.z === b.z && a.x === b.x && a.tipo !== b.tipo && a.tipo !== "a" && b.tipo !== "a";
      if ((meio && plano) || (quilha && !plano)) {
        const foraDaVela = a.z * det2(n.faces[a.orig].iso[base]) > 0 ? 0 : 1;
        v.cor = a.tipo === "v" && b.tipo === "v" ? foraDaVela : 1 - foraDaVela;
      }
      dobrada.push(!plano || meio);
    }
    // risco leve onde o papel já teve vinco; dentro da mesma face não existe emenda visível
    const marca = vizinhos.map(v => tipo[v.a].tipo !== tipo[v.b].tipo || tipo[v.a].x !== tipo[v.b].x);
    return {
      Q, tipo, t: poses,
      m: { faces: faces.map(f => ({ P: f.P, iso: [f.iso[0], f.iso[0]] })), vizinhos, nivel: [nivel, nivel], dobrada: [marca, dobrada] }
    };
  };
  n.passos.push({ texto: "", dur: 2.4, vista: "aberto", extra: {}, ...dados, de: fim, para: fim, quadro });
  return n;
}
