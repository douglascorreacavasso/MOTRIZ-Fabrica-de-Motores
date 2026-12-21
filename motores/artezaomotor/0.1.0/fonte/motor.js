import {bancadas,envelopeBancada,enquadrarBancada,criarCenario,orientarFerramenta,liberarCenario} from './bancadas-v36.mjs';
import {novoAdaptativo,qualidadeAdaptativa} from './mobile-v26.mjs';
import {perfilRender} from './mobile-v19.mjs';
// MOTOR 3D COMUM DO ARTESÃO (Claude, 03/12/2026).
// Tudo que é fio, cordão, arame ou linha é um tubo (CatmullRom + TubeGeometry) que cresce seguindo uma GUIA 3D.
// Um passo = { titulo, texto, mao:'direita'|'esquerda'|null, ferramenta, fileira, acoes:[ {tipo:'corda'|'objeto'|'gesto', alvo, guia:[[x,y,z]...]} ],
//              antes?(estado), depois?(estado) }.
// A pessoa segura a bolinha da ponta (ou o objeto), arrasta e solta: o progresso anda pela guia conforme a proximidade na tela
// (só para a frente; pode ser em várias arrastadas). O z da guia dá o "por cima/por baixo". Arrastar o fundo gira a câmera 360°.
// O mesmo ESTADO (sem three.js) alimenta: a cena 3D, o painel «GIF» 2D que repete o passo e as figuras do manual em PDF.
import * as THREE from '../vendor/three/three.module.min.js';
import { OrbitControls } from '../vendor/three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from '../vendor/three/addons/environments/RoomEnvironment.js';

// ---------------------------------------------------------------- geometria de caminhos
export const v3 = p => (p.isVector3 ? p.clone() : new THREE.Vector3(p[0], p[1], p[2] || 0));
export function comprimentos(pts) { const c = [0]; for (let i = 1; i < pts.length; i++) c.push(c[i - 1] + dist(pts[i - 1], pts[i])); return c; }
function dist(a, b) { return Math.hypot(a[0] - b[0], a[1] - b[1], (a[2] || 0) - (b[2] || 0)); }
export function amostrar(pts, cum, t) {
  if (pts.length === 1) return pts[0].slice();
  const L = cum[cum.length - 1] * Math.min(1, Math.max(0, t));
  let lo=1,hi=cum.length-1; while(lo<hi){let mid=(lo+hi)>>1;if(cum[mid]<L)lo=mid+1;else hi=mid;}const i=lo;
  const seg = cum[i] - cum[i - 1] || 1, u = (L - cum[i - 1]) / seg, a = pts[i - 1], b = pts[i];
  return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, (a[2] || 0) + ((b[2] || 0) - (a[2] || 0)) * u];
}
export function prefixo(pts, cum, t) {
  if (t <= 0) return [pts[0]];
  if (t >= 1) return pts;
  const L = cum[cum.length - 1] * t, out = [pts[0]];
  for (let i = 1; i < pts.length; i++) { if (cum[i] < L) out.push(pts[i]); else break; }
  out.push(amostrar(pts, cum, t)); return out;
}
// ajudantes para os ateliês montarem guias
export const G = {
  linha(a, b, n = 8) { const o = []; for (let i = 0; i <= n; i++) { const t = i / n; o.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (a[2] || 0) + ((b[2] || 0) - (a[2] || 0)) * t]); } return o; },
  bezier(a, c1, c2, b, n = 16) {
    const o = []; for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t; o.push([0, 1, 2].map(k => u * u * u * (a[k] || 0) + 3 * u * u * t * (c1[k] || 0) + 3 * u * t * t * (c2[k] || 0) + t * t * t * (b[k] || 0))); } return o;
  },
  // circunferência no plano dado por eixo ('x','y','z'), começando no ângulo a0
  circulo(c, r, eixo = 'z', n = 32, a0 = 0, voltas = 1, fechar = true) {
    const o = []; const tot = fechar ? n : n - 1;
    for (let i = 0; i <= tot; i++) { const a = a0 + i / n * Math.PI * 2 * voltas, ca = Math.cos(a) * r, sa = Math.sin(a) * r;
      o.push(eixo === 'z' ? [c[0] + ca, c[1] + sa, c[2] || 0] : eixo === 'y' ? [c[0] + ca, c[1], (c[2] || 0) + sa] : [c[0], c[1] + ca, (c[2] || 0) + sa]); }
    return o;
  },
  // hélice em volta do segmento a→b (enrolar fio em volta de outro fio, do aro, do mandril…)
  helice(a, b, r, voltas, n = 0, fase = 0, sentido = 1) {
    const A = v3(a), B = v3(b), d = B.clone().sub(A), L = d.length(); d.normalize();
    const tmp = Math.abs(d.y) < .9 ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, 0, 0);
    const u = new THREE.Vector3().crossVectors(d, tmp).normalize(), w = new THREE.Vector3().crossVectors(d, u).normalize();
    n = n || Math.max(12, Math.round(voltas * 18)); const o = [];
    for (let i = 0; i <= n; i++) { const t = i / n, ang = fase + sentido * t * voltas * Math.PI * 2;
      const p = A.clone().addScaledVector(d, L * t).addScaledVector(u, Math.cos(ang) * r).addScaledVector(w, Math.sin(ang) * r); o.push([p.x, p.y, p.z]); }
    return o;
  },
  // de a para b passando por cima (+z) ou por baixo (−z) de cada x cruzado (lista de {x, por:'cima'|'baixo'})
  cruzar(a, b, cruzes, h = 0.45, n = 24) {
    const o = [];
    for (let i = 0; i <= n; i++) {
      const t = i / n, x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t;
      let z = (a[2] || 0) + ((b[2] || 0) - (a[2] || 0)) * t;
      for (const c of cruzes) { const s = Math.abs(b[0] - a[0]) / Math.max(1, cruzes.length + 1); const k = Math.exp(-((x - c.x) ** 2) / (2 * (s * .45 + .15) ** 2)); z += (c.por === 'baixo' ? -h : h) * k; }
      o.push([x, y, z]);
    }
    return o;
  },
  juntar(...listas) { const o = []; for (const l of listas) for (const p of l) { const u = o[o.length - 1]; if (!u || dist(u, p) > 1e-4) o.push(p); } return o; },
  deslocar(pts, d) { return pts.map(p => [p[0] + d[0], p[1] + d[1], (p[2] || 0) + (d[2] || 0)]); },
};

// ---------------------------------------------------------------- ESTADO (puro, sem three.js)
// receita = { titulo, fios:[{id,cor,raio,mat,pontos,cauda?}], formas:[...], objetos:[{id,formas,pos,rot,visivel}], passos:[...], camera:{pos,alvo}, animar?(t,estado) }
export class Estado {
  constructor(receita) { this.r = receita; this.resetar(); }
  resetar() {
    this.fios = new Map(); this.objetos = new Map(); this.formas = []; this.versao = (this.versao || 0) + 1; this.extra = {};
    for (const f of this.r.fios || []) this.fios.set(f.id, { def: f, pontos: f.pontos.map(p => p.slice()), cor: f.cor, raio: f.raio || .12, mat: f.mat || 'fio', cauda: f.cauda || null, visivel: f.visivel !== false, sujo: true });
    for (const fo of this.r.formas || []) this.formas.push(Object.assign({}, fo));
    for (const o of this.r.objetos || []) this.objetos.set(o.id, { def: o, formas: o.formas, pos: (o.pos || [0, 0, 0]).slice(), rot: (o.rot || [0, 0, 0]).slice(), visivel: o.visivel !== false });
    this.passo = 0; this._preparado = -1;
  }
  fio(id) { return this.fios.get(id); }
  objeto(id) { return this.objetos.get(id); }
  addFio(f) { this.fios.set(f.id, { def: f, pontos: f.pontos.map(p => p.slice()), cor: f.cor, raio: f.raio || .12, mat: f.mat || 'fio', cauda: f.cauda || null, visivel: true, sujo: true }); this.versao++; }
  addForma(fo) { this.formas.push(fo); this.versao++; }
  remover(id) { const n = this.formas.length; this.formas = this.formas.filter(f => f.id !== id && !(f.grupo && f.grupo === id)); if (n !== this.formas.length) this.versao++; }
  addObjeto(o) { this.objetos.set(o.id, { def: o, formas: o.formas, pos: (o.pos || [0, 0, 0]).slice(), rot: (o.rot || [0, 0, 0]).slice(), visivel: o.visivel !== false }); this.versao++; }
  // aplica uma ação até t (0..1). commit=true grava de vez.
  acao(ac, t, commit) {
    if (!ac.guia || !ac.guia.length) return;
    ac._cum = ac._cum || comprimentos(ac.guia);
    if(ac.tipo==='gesto'){if(!commit&&ac.preview)ac.preview(this,t);return;}
    if (ac.tipo === 'corda') {
      const f = this.fios.get(ac.alvo); if (!f) return;
      f.parcial = commit ? null : prefixo(ac.guia, ac._cum, t); f.sujo = true;
      if (commit) { for (const p of ac.guia) { const u = f.pontos[f.pontos.length - 1]; if (!u || dist(u, p) > 1e-4) f.pontos.push(p.slice()); } if (ac.cauda !== undefined) f.cauda = ac.cauda; }
    } else if (ac.tipo === 'objeto') {
      const o = this.objetos.get(ac.alvo); if (!o) return;
      if (ac._pos0 === undefined) ac._pos0 = null;
      o.pos = amostrar(ac.guia, ac._cum, t); o.visivel = true;
      if (ac.rot) { const [r0, r1] = ac.rot; o.rot = r0.map((v, i) => v + (r1[i] - v) * t); }
      this.versao++;
    }
  }
  prepararPasso() {
    const p=this.r.passos[this.passo];
    if(!p||this._preparado===this.passo)return false;
    if(p.antes)p.antes(this);
    this._preparado=this.passo;return true;
  }
  aplicarPasso(i) {
    const p = this.r.passos[i]; if (!p || i!==this.passo) throw Error("Operação fora da sequência");
    this.prepararPasso();
    for (const ac of p.acoes || []) this.acao(ac, 1, true);
    if (p.depois) p.depois(this);
    this.passo = i + 1;
  }
  irPara(n) { if(!Number.isInteger(n)||n<0||n>this.r.passos.length)throw Error("Passo inválido"); this.resetar(); const r = this.r; if (r.inicio) r.inicio(this); for (let i = 0; i < n && i < r.passos.length; i++) this.aplicarPasso(i); this.passo = Math.min(n, r.passos.length); }
  pontosFio(f) {
    let pts = f.parcial ? f.pontos.concat(f.parcial.slice(1)) : f.pontos;
    if (f.cauda && pts.length) { const u = pts[pts.length - 1]; pts = pts.concat([[u[0] + f.cauda[0] * .5, u[1] + f.cauda[1] * .5, (u[2] || 0) + f.cauda[2] * .5], [u[0] + f.cauda[0], u[1] + f.cauda[1], (u[2] || 0) + f.cauda[2]]]); }
    return pts;
  }
}

// ---------------------------------------------------------------- materiais
const METAIS = { cobre: '#b8703f', latao: '#c9a24a', aluminio: '#c9ccd1', prata: '#dfe2e6', aco: '#9aa0a8', ouro: '#d4af37' };
export { METAIS };
const cacheMat = new Map();
let normalTecidoV35,veiosMadeiraV36;
function texturaMadeiraV36(){if(veiosMadeiraV36)return veiosMadeiraV36;let n=128,a=new Uint8Array(n*n*4);for(let y=0;y<n;y++)for(let x=0;x<n;x++){let u=x/n,v=y/n,onda=2*Math.PI*(u*10+.15*Math.sin(v*Math.PI*6)+.08*Math.sin(v*Math.PI*14)),l=Math.round(240+9*Math.sin(onda)+4*Math.sin(onda*2));let k=(y*n+x)*4;a[k]=l;a[k+1]=l;a[k+2]=l;a[k+3]=255;}let t=new THREE.DataTexture(a,n,n,THREE.RGBAFormat);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.colorSpace=THREE.SRGBColorSpace;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=THREE.LinearFilter;t.generateMipmaps=true;t.needsUpdate=true;return veiosMadeiraV36=t;}
function texturaFibraV35(){if(normalTecidoV35)return normalTecidoV35;const s=64,a=new Uint8Array(s*s*4);for(let y=0;y<s;y++)for(let x=0;x<s;x++){let k=(y*s+x)*4;a[k]=128+Math.round(24*Math.sin(x*Math.PI/4));a[k+1]=128+Math.round(24*Math.sin(y*Math.PI/4));a[k+2]=249;a[k+3]=255;}let t=new THREE.DataTexture(a,s,s,THREE.RGBAFormat);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(9,5);t.magFilter=THREE.LinearFilter;t.minFilter=THREE.LinearMipmapLinearFilter;t.generateMipmaps=true;t.needsUpdate=true;normalTecidoV35=t;return t;}
function material(mat, cor) {
  const k = mat + cor; if (cacheMat.has(k)) return cacheMat.get(k);
  const c = new THREE.Color(cor || '#cccccc'); let m;
  switch (mat) {
    case 'metal': m = new THREE.MeshStandardMaterial({ color: c, metalness: 1, roughness: .26 }); break;
    case 'madeira': m = new THREE.MeshStandardMaterial({ color: c, roughness: .78,map:texturaMadeiraV36() }); break;
    case 'argila': m = new THREE.MeshStandardMaterial({ color:c,roughness:.94,metalness:0,side:THREE.DoubleSide });break;
    case 'vidro': m = new THREE.MeshStandardMaterial({ color: c, roughness: .12, metalness: .05 }); break;
    case 'plastico': m = new THREE.MeshStandardMaterial({ color: c, roughness: .35 }); break;
    case 'fio': case 'la': case 'tecido': m = new THREE.MeshPhysicalMaterial({color:c,roughness:.86,metalness:0,sheen:.75,sheenColor:c.clone().lerp(new THREE.Color('#ffffff'),.55),sheenRoughness:.95,normalMap:texturaFibraV35(),normalScale:new THREE.Vector2(.35,.35),side:mat==='tecido'?THREE.DoubleSide:THREE.FrontSide});break;
    case 'pena': m = new THREE.MeshStandardMaterial({ color: c, roughness: .9, side: THREE.DoubleSide, transparent: true, opacity: .92 }); break;
    case 'fantasma': m = new THREE.MeshStandardMaterial({ color: c, roughness: .5, transparent: true, opacity: .28, depthWrite: false }); break;
    default: m = new THREE.MeshStandardMaterial({ color: c, roughness: .8 });
  }
  cacheMat.set(k, m); return m;
}
function tuboGeo(pts, raio, fechado) {
  // Reject invalid coordinates and remove repeated path samples before computing the frame.
  if(!Array.isArray(pts)||pts.some(p=>!Array.isArray(p)||p.length<2||p.some(x=>!Number.isFinite(x)))||!Number.isFinite(raio)||raio<=0)return new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute([],3));
  pts=pts.filter((p,i)=>i===0||dist(p,pts[i-1])>1e-6);
  if(fechado&&pts.length>2&&dist(pts[0],pts.at(-1))<1e-6)pts=pts.slice(0,-1);
  if(pts.length<2){if(pts.length===1){let g=new THREE.SphereGeometry(raio,12,8);g.translate(...v3(pts[0]).toArray());return g;}return new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute([],3));}
  fechado=!!fechado&&pts.length>=3;
  const curva = new THREE.CatmullRomCurve3(pts.map(v3), fechado, 'centripetal');
  const seg = Math.min(1400, Math.max(8, Math.round(pts.length * 3)));
  return new THREE.TubeGeometry(curva, seg, raio, 8, !!fechado);
}
// Projeção local triplanar por triângulo: mantém escala da textura em cm.
function uvPoligonoV36(g,radial=false){const p=g.getAttribute('position'),n=g.getAttribute('normal'),uv=[];for(let i=0;i<p.count;i+=3){let tmp=[],circ=radial&&Math.abs(n.getY(i))<.999;for(let j=i;j<i+3;j++){let nx=n.getX(j),ny=n.getY(j),nz=n.getZ(j),x=Math.abs(nx),y=Math.abs(ny),z=Math.abs(nz),px=p.getX(j),py=p.getY(j),pz=p.getZ(j);if(circ){let L=Math.hypot(px,pz),h=Math.hypot(nx,nz);if(L>1e-8&&h>1e-8){let sign=px*nx+pz*nz>=0?1:-1;n.setXYZ(j,sign*px/L*h,ny,sign*pz/L*h);}tmp.push([Math.atan2(pz,px)/(Math.PI*2)+.5,py/8]);}else if(x>=y&&x>=z)tmp.push([pz/8,py/8]);else if(y>=z)tmp.push([px/8,pz/8]);else tmp.push([px/8,py/8]);}if(circ&&Math.max(...tmp.map(q=>q[0]))-Math.min(...tmp.map(q=>q[0]))>.5)for(let q of tmp)if(q[0]<.5)q[0]++;uv.push(...tmp.flat());}n.needsUpdate=true;g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));}

// V37: triangulação robusta de polígonos; não cria triângulos com vértices repetidos ou área zero.
export function triangulosSuperficie(pts){if(!Array.isArray(pts)||pts.length<3||pts.some(p=>!Array.isArray(p)||p.length!==3||p.some(x=>!Number.isFinite(x))))return [];let a=pts.filter((p,i)=>!i||dist(p,pts[i-1])>1e-8);if(a.length>3&&dist(a[0],a.at(-1))<1e-8)a.pop();if(a.length<3)return [];let n=new THREE.Vector3();for(let i=0;i<a.length;i++){let p=a[i],q=a[(i+1)%a.length];n.x+=(p[1]-q[1])*(p[2]+q[2]);n.y+=(p[2]-q[2])*(p[0]+q[0]);n.z+=(p[0]-q[0])*(p[1]+q[1])}let ax=[Math.abs(n.x),Math.abs(n.y),Math.abs(n.z)],drop=ax.indexOf(Math.max(...ax)),axes=[0,1,2].filter(i=>i!==drop);let ids=a.length===3?[[0,1,2]]:THREE.ShapeUtils.triangulateShape(a.map(p=>new THREE.Vector2(p[axes[0]],p[axes[1]])),[]);let out=[];for(let [i,j,k] of ids){let v=v3(a[j]).sub(v3(a[i])).cross(v3(a[k]).sub(v3(a[i])));if(v.lengthSq()<1e-18)continue;if(v.dot(n)<0)[j,k]=[k,j];out.push(...a[i],...a[j],...a[k])}return out;}
// forma → Object3D
export function formaMesh(fo) {
  const m = material(fo.mat || 'fio', fo.cor);
  switch (fo.tipo) {
    case 'tubo': return new THREE.Mesh(tuboGeo(fo.pts, fo.raio || .1, fo.fechado), m);
    case 'esfera': { const g = new THREE.Mesh(new THREE.SphereGeometry(fo.r, 20, 14), m); g.position.copy(v3(fo.c)); if (fo.escala) g.scale.set(...fo.escala); return g; }
    case 'cilindro': {
      const a = v3(fo.a), b = v3(fo.b), d = b.clone().sub(a), L = d.length();
      const g = new THREE.Mesh(new THREE.CylinderGeometry(fo.r2 ?? fo.r, fo.r, L, 20, 1, false), m);
      g.position.copy(a.clone().add(b).multiplyScalar(.5)); g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return g;
    }
    case 'toro': { const g = new THREE.Mesh(new THREE.TorusGeometry(fo.R, fo.r, 12, 64), m); g.position.copy(v3(fo.c)); if (fo.rot) g.rotation.set(...fo.rot); return g; }
    case 'caixa': { const g = new THREE.Mesh(new THREE.BoxGeometry(...fo.s), m); g.position.copy(v3(fo.c)); if (fo.rot) g.rotation.set(...fo.rot); return g; }
    case 'poligono': { // polígono plano (tecido, asa, pena)
      const geo = new THREE.BufferGeometry(); const pos = triangulosSuperficie(fo.pts);
      geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.computeVertexNormals(); uvPoligonoV36(geo,fo.radialV36===true); return new THREE.Mesh(geo, m);
    }
    case 'pena': { // haste + palheta em leque
      const g = new THREE.Group(); const a = v3(fo.a), b = v3(fo.b), d = b.clone().sub(a);
      g.add(new THREE.Mesh(tuboGeo([fo.a, fo.b], .04), material('fio', '#e8e2d8')));
      const sh = new THREE.Shape(); const L = d.length(), W = fo.largura || 1;
      sh.moveTo(0, 0); sh.bezierCurveTo(W, L * .2, W * .9, L * .8, 0, L); sh.bezierCurveTo(-W * .9, L * .8, -W, L * .2, 0, 0);
      const p = new THREE.Mesh(new THREE.ShapeGeometry(sh, 16), material('pena', fo.cor)); p.position.copy(a);
      p.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()); g.add(p); return g;
    }
  }
  return new THREE.Group();
}

// ---------------------------------------------------------------- painel GIF 2D (e figuras do PDF)
export class Gif {
  constructor(canvas) { this.cv = canvas; this.ctx = canvas.getContext('2d'); this.cam = new THREE.PerspectiveCamera(38, canvas.width / canvas.height, .1, 2000); }
  posicionar(camDef) { const c = this.cam; c.aspect = this.cv.width / this.cv.height; c.position.copy(v3(camDef.pos)); c.lookAt(v3(camDef.alvo)); c.updateProjectionMatrix(); c.updateMatrixWorld(); }
  // desenha o estado + (opcional) o passo animado até t
  desenhar(est, passo, t, opts = {}) {
    const ctx = this.ctx, W = this.cv.width, H = this.cv.height, cam = this.cam;
    ctx.fillStyle = opts.fundo || '#efebe6'; ctx.fillRect(0, 0, W, H);
    const prims = []; const V = new THREE.Vector3();
    const proj = p => { V.set(p[0], p[1], p[2] || 0).project(cam); const vz = V.z; V.set(p[0], p[1], p[2] || 0).applyMatrix4(cam.matrixWorldInverse); return [(V.x * 0 + 0), 0, 0, -V.z, vz]; };
    const tela = p => { V.set(p[0], p[1], p[2] || 0); const d = V.clone().applyMatrix4(cam.matrixWorldInverse).z; V.project(cam); return [(V.x + 1) / 2 * W, (1 - V.y) / 2 * H, -d]; };
    const escala = H / (2 * Math.tan(cam.fov * Math.PI / 360));
    const linha = (pts, raio, cor, fechado, alfa = 1) => {
      if (pts.length > 500) { const passo = Math.ceil(pts.length / 500); pts = pts.filter((_, i) => i % passo === 0 || i === pts.length - 1); }
      const sp = pts.map(tela); if (fechado) sp.push(sp[0]);
      for (let i = 1; i < sp.length; i++) { const a = sp[i - 1], b = sp[i]; if (a[2] <= 0 || b[2] <= 0) continue; const z = (a[2] + b[2]) / 2; prims.push({ z, tipo: 'l', a, b, w: Math.max(1, raio * 2 * escala / z), cor, alfa }); }
    };
    const transformar = (o, p) => { const e = new THREE.Euler(...o.rot); V.set(p[0], p[1], p[2] || 0).applyEuler(e); return [V.x + o.pos[0], V.y + o.pos[1], V.z + o.pos[2]]; };
    const formas2d = (fo, tr = p => p) => {
      switch (fo.tipo) {
        case 'tubo': linha(fo.pts.map(tr), fo.raio || .1, fo.cor, fo.fechado, fo.mat === 'fantasma' ? .3 : 1); break;
        case 'esfera': { const c = tela(tr(fo.c)); if (c[2] > 0) prims.push({ z: c[2], tipo: 'c', c, r: Math.max(1.5, fo.r * escala / c[2] * (fo.escala ? (fo.escala[0] + fo.escala[1]) / 2 : 1)), cor: fo.cor }); break; }
        case 'cilindro': linha([tr(fo.a), tr(fo.b)], fo.r, fo.cor, false); break;
        case 'toro': { const pts = G.circulo([0, 0, 0], fo.R, 'z', 48).map(p => { const e = new THREE.Euler(...(fo.rot || [0, 0, 0])); V.set(...p).applyEuler(e); return tr([V.x + fo.c[0], V.y + fo.c[1], V.z + (fo.c[2] || 0)]); }); linha(pts, fo.r, fo.cor, true); break; }
        case 'caixa': { const c = tela(tr(fo.c)); if (c[2] > 0) prims.push({ z: c[2] + 1e-3, tipo: 'r', c, w: fo.s[0] * escala / c[2], h: fo.s[1] * escala / c[2], cor: fo.cor }); break; }
        case 'poligono': { const sp = fo.pts.map(p => tela(tr(p))); const z = sp.reduce((s, p) => s + p[2], 0) / sp.length; const shade=opts.bancada&&fo.radialV36?(()=>{let a=v3(tr(fo.pts[0])),b=v3(tr(fo.pts[1])).sub(a),c=v3(tr(fo.pts[2])).sub(a),n=b.cross(c).normalize(),view=cam.position.clone().sub(a).normalize();if(n.dot(view)<0)return null;return .58+.42*Math.max(0,n.dot(new THREE.Vector3(-.38,.63,.68).normalize()));})():1;if(shade===null)break;prims.push({ z: z + (fo.atras || 0), tipo: 'p', sp, cor: fo.cor,shade,radial:!!(opts.bancada&&fo.radialV36) }); break; }
        case 'pena': { const a = tela(tr(fo.a)), b = tela(tr(fo.b)); prims.push({ z: (a[2] + b[2]) / 2, tipo: 'pena', a, b, w: (fo.largura || 1) * escala / a[2], cor: fo.cor }); break; }
      }
    };
    for (const fo of est.formas) formas2d(fo);
    for (const o of est.objetos.values()) if (o.visivel) for (const fo of o.formas) formas2d(fo, p => transformar(o, p));
    for (const f of est.fios.values()) if (f.visivel) { const pts = est.pontosFio(f); if (pts.length > 1) linha(pts, f.raio, f.cor, false); }
    // guias do passo animado + mão
    let mao = null;
    if (passo && passo.acoes && passo.acoes.length) {
      const n = passo.acoes.length, k = Math.min(n - 1, Math.floor(t * n)), tt = t * n - k;
      passo.acoes.forEach((ac, i) => {
        if (!ac.guia) return; ac._cum = ac._cum || comprimentos(ac.guia);
        const feito = i < k ? 1 : i === k ? tt : 0;
        if (ac.tipo === 'corda') { const f = est.fios.get(ac.alvo); const pts = prefixo(ac.guia, ac._cum, feito); if (feito > 0) linha(pts, f ? f.raio : .1, f ? f.cor : '#d9534f', false); }
        else if (ac.tipo === 'objeto') { const o = est.objetos.get(ac.alvo); if (o) { const p = amostrar(ac.guia, ac._cum, feito); const fake = { rot: ac.rot ? ac.rot[0].map((v, j) => v + (ac.rot[1][j] - v) * feito) : o.rot, pos: p }; for (const fo of o.formas) formas2d(fo, q => transformar(fake, q)); } }
        // guia restante, tracejada
        const sp = ac.guia.map(tela); prims.push({ z: -1, tipo: 'g', sp, ini: Math.floor(feito * (sp.length - 1)) });
        if (i === k) mao = tela(amostrar(ac.guia, ac._cum, feito));
      });
    }
    prims.sort((a, b) => b.z - a.z);
    const sombra = (cor, f) => { const n = parseInt(cor.slice(1), 16); const r = (n >> 16 & 255) * f, g = (n >> 8 & 255) * f, b = (n & 255) * f; return `rgb(${r | 0},${g | 0},${b | 0})`; };
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    for (const p of prims) {
      if (p.tipo === 'l') {
        ctx.globalAlpha = p.alfa; ctx.strokeStyle = sombra(p.cor, .55); ctx.lineWidth = p.w + 1.6; ctx.beginPath(); ctx.moveTo(p.a[0], p.a[1]); ctx.lineTo(p.b[0], p.b[1]); ctx.stroke();
        ctx.strokeStyle = p.cor; ctx.lineWidth = p.w; ctx.stroke(); ctx.globalAlpha = 1;
      } else if (p.tipo === 'c') {
        const g = ctx.createRadialGradient(p.c[0] - p.r * .35, p.c[1] - p.r * .35, p.r * .1, p.c[0], p.c[1], p.r);
        g.addColorStop(0, '#ffffff'); g.addColorStop(.25, p.cor); g.addColorStop(1, sombra(p.cor, .55));
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.c[0], p.c[1], p.r, 0, Math.PI * 2); ctx.fill();
      } else if (p.tipo === 'r') { ctx.fillStyle = p.cor; ctx.fillRect(p.c[0] - p.w / 2, p.c[1] - p.h / 2, p.w, p.h); }
      else if (p.tipo === 'p') { ctx.fillStyle = p.radial?sombra(p.cor,p.shade):p.cor; ctx.beginPath(); p.sp.forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath(); ctx.fill(); ctx.strokeStyle = p.radial?ctx.fillStyle:'rgba(0,0,0,.18)'; ctx.lineWidth = p.radial?.6:1; ctx.stroke(); }
      else if (p.tipo === 'pena') { const dx = p.b[0] - p.a[0], dy = p.b[1] - p.a[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L * p.w, ny = dx / L * p.w; ctx.fillStyle = p.cor; ctx.beginPath(); ctx.moveTo(p.a[0], p.a[1]); ctx.bezierCurveTo(p.a[0] + nx + dx * .2, p.a[1] + ny + dy * .2, p.b[0] + nx * .9 - dx * .2, p.b[1] + ny * .9 - dy * .2, p.b[0], p.b[1]); ctx.bezierCurveTo(p.b[0] - nx * .9 - dx * .2, p.b[1] - ny * .9 - dy * .2, p.a[0] - nx + dx * .2, p.a[1] - ny + dy * .2, p.a[0], p.a[1]); ctx.fill(); }
    }
    for (const p of prims) if (p.tipo === 'g') { // guia por cima de tudo
      ctx.setLineDash([5, 5]); ctx.strokeStyle = 'rgba(217,83,79,.75)'; ctx.lineWidth = 2; ctx.beginPath();
      for (let i = p.ini; i < p.sp.length; i++) i > p.ini ? ctx.lineTo(p.sp[i][0], p.sp[i][1]) : ctx.moveTo(p.sp[i][0], p.sp[i][1]); ctx.stroke(); ctx.setLineDash([]);
      const u = p.sp[p.sp.length - 1], w = p.sp[Math.max(0, p.sp.length - 3)], ang = Math.atan2(u[1] - w[1], u[0] - w[0]);
      ctx.fillStyle = 'rgba(217,83,79,.9)'; ctx.beginPath(); ctx.moveTo(u[0], u[1]); ctx.lineTo(u[0] - 11 * Math.cos(ang - .45), u[1] - 11 * Math.sin(ang - .45)); ctx.lineTo(u[0] - 11 * Math.cos(ang + .45), u[1] - 11 * Math.sin(ang + .45)); ctx.fill();
    }
    if (mao && opts.mao !== false) { ctx.font = '26px "Segoe UI Emoji",sans-serif'; ctx.fillText(ICONE_FERRAMENTA[passo.ferramenta] || '👆', mao[0] - 8, mao[1] + 22); }
    if (opts.rotulo) { ctx.fillStyle = 'rgba(40,36,32,.75)'; ctx.font = '600 13px "Segoe UI",sans-serif'; ctx.fillText(opts.rotulo, 10, H - 10); }
  }
}
export const ICONE_FERRAMENTA = { mao: '👆', tesoura: '✂️', agulha: '🪡', gancho: '🪝', alicate: '🔧', bisnaga: '🧴', fio: '🧵', conta: '📿', pinca: '🤏' };

// ---------------------------------------------------------------- MOTOR 3D (cena + interação)
export class Motor {
  constructor(host, gifCanvas, ganchos = {}) {
    this.host = host; this.g = ganchos; this.velocidade = 1; this.qualidade='equilibrado';
    let r;try{r=new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });}catch(error){
      const cv=document.createElement('canvas'),projection=new Gif(cv);let ratio=1;
      this.projecao=projection;host.dataset.renderizador='projecao';
      r={domElement:cv,setPixelRatio(v){ratio=v},setSize(w,h){cv.width=Math.max(1,Math.round(w*ratio));cv.height=Math.max(1,Math.round(h*ratio));},getContext(){return {isContextLost:()=>false}},render:()=>{},dispose:()=>{}};
    }this.renderer=r;
    r.setPixelRatio(perfilRender(this.qualidade,devicePixelRatio||1).dpr); r.outputColorSpace = THREE.SRGBColorSpace; r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.05;
    host.appendChild(r.domElement);r.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();host.classList.add('az-contexto-perdido');});r.domElement.addEventListener('webglcontextrestored',()=>{host.classList.remove('az-contexto-perdido');this._medir();});
    this.scene = new THREE.Scene();this.scene.background=new THREE.Color("#e8d5bf");
    if(!this.projecao){const pm = new THREE.PMREMGenerator(r); const room=new RoomEnvironment(); this.scene.environment = pm.fromScene(room, .04).texture; room.dispose?.();pm.dispose();}
    this.scene.add(new THREE.HemisphereLight('#fff6ee', '#3a3633', .55));
    const sol = new THREE.DirectionalLight('#ffffff', 1.4); sol.position.set(6, 12, 10); this.scene.add(sol);
    this.camera = new THREE.PerspectiveCamera(38, 1, .05, 3000); this.camera.position.set(0, 0, 30);
    // nosso pointerdown é registrado ANTES do OrbitControls: se pegou a bolinha, ele não gira a câmera
    r.domElement.addEventListener('pointerdown', e => this._down(e));
    r.domElement.addEventListener('pointermove', e => this._move(e));
    r.domElement.addEventListener('lostpointercapture', e => this._up(e));
    addEventListener('blur',()=>{this.arrastando=false;this.ponteiro=null;this.controls.enabled=true;});
    addEventListener('pointerup', e => this._up(e)); addEventListener('pointercancel', e => this._up(e));
    this.controls = new OrbitControls(this.camera, r.domElement); this.controls.enableDamping = true; this.controls.dampingFactor = .12;
    this.raiz = new THREE.Group(); this.scene.add(this.raiz);
    this.mFios = new Map(); this.mFormas = new THREE.Group(); this.mObjetos = new Map(); this.raiz.add(this.mFormas);
    // guia luminosa + pontinhos andando + seta + alça
    this.mGuia = new THREE.Group(); this.scene.add(this.mGuia);
    this.alca = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), new THREE.MeshBasicMaterial({ color: '#ef8a4c', transparent: true, opacity: .85, depthTest: false }));
    this.alca.renderOrder = 10; this.scene.add(this.alca);
    this.anelAlca = new THREE.Mesh(new THREE.RingGeometry(1.25, 1.55, 32), new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: .7, depthTest: false, side: THREE.DoubleSide }));
    this.anelAlca.renderOrder = 11; this.scene.add(this.anelAlca);
    this.pontinhos = []; for (let i = 0; i < 6; i++) { const s = new THREE.Mesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshBasicMaterial({ color: '#ffd2a8', transparent: true, opacity: .9, depthTest: false })); s.renderOrder = 9; this.scene.add(s); this.pontinhos.push(s); }
    this.seta = new THREE.Mesh(new THREE.ConeGeometry(1, 2.4, 16), new THREE.MeshBasicMaterial({ color: '#d9534f', transparent: true, opacity: .9, depthTest: false })); this.seta.renderOrder = 10; this.scene.add(this.seta);
    this.gif = gifCanvas ? new Gif(gifCanvas) : null;
    this.arrastando = false; this.auto = null; this.t0 = performance.now(); this.gifT = 0;
    new ResizeObserver(() => this._medir()).observe(host); this._medir();
    this._loop = this._loop.bind(this); requestAnimationFrame(this._loop);
  }
  _medir() { const w = this.host.clientWidth, h = this.host.clientHeight; if(!w||!h)return; this.renderer.setSize(w, h, false); const prior=this.camera.aspect;this.camera.aspect=w/h;this.camera.updateProjectionMatrix();if(this.envelopeV36&&prior>this.camera.aspect&&!this.host.classList.contains('direto-ativo')){const old=enquadrarBancada(this.envelopeV36,prior,this.camera.fov),fit=enquadrarBancada(this.envelopeV36,this.camera.aspect,this.camera.fov),d=this.camera.position.clone().sub(this.controls.target);if(d.length()>0&&fit.dist>old.dist){this.camera.position.copy(this.controls.target).add(d.multiplyScalar(fit.dist/old.dist));this.controls.maxDistance=Math.max(this.controls.maxDistance,this.camera.position.distanceTo(this.controls.target)*1.2);this.controls.update();}} }
  carregar(receita, passo = 0) {
    this._estGif = null;this.diretoPontaV36=null;this.rotacaoV36=0;this.raiz.rotation.set(0,0,0); this.receita = receita; this.est = new Estado(receita); this.escalaAlca = receita.escalaAlca || .35;
    if(this.cenarioV36){this.scene.remove(this.cenarioV36.g);liberarCenario(this.cenarioV36);}
    const final=new Estado(receita);final.irPara(receita.passos.length);this.envelopeV36=envelopeBancada(receita,final);
    if(bancadas[receita.tipo]){this.cenarioV36=criarCenario(receita.tipo,this.envelopeV36,receita.camera||{pos:[0,0,30],alvo:[0,0,0]});this.scene.add(this.cenarioV36.g);this.scene.background=new THREE.Color(this.cenarioV36.def[3]);this.host.dataset.bancadaV36=receita.tipo;}
    this.camPadrao(); this.irPara(passo);
  }
  camPadrao() {const c=this.receita.camera||{pos:[0,0,30],alvo:[0,0,0]},e=this.envelopeV36;const fit=e?enquadrarBancada(e,this.camera.aspect,this.camera.fov):null;let direction=v3(c.pos).sub(v3(c.alvo)).normalize();if(direction.lengthSq()<.1)direction.set(0,0,1);const center=fit?.center||v3(c.alvo),d=Math.max(v3(c.pos).distanceTo(v3(c.alvo)),fit?.dist||0);this.camera.position.copy(center).addScaledVector(direction,d);this.controls.target.copy(center);this.controls.minDistance=Math.max(.5,(fit?.radius||d/4)*1.15);this.controls.maxDistance=Math.max(this.controls.minDistance+1,d*3.4);this.camera.near=Math.max(.025,d/500);this.camera.far=Math.max(3000,d*12);this.camera.updateProjectionMatrix();this.controls.enablePan=false;this.controls.update();if(this.gif)this.gif.posicionar(c);}

  irPara(n) {
    this.auto = null; this.arrastando = false; this.ponteiro=null; this.controls.enabled = true; this.est.irPara(n); this.est.prepararPasso(); this.a = 0; this.p = 0; this._sync(true); this._guia(); this.g.mudou && this.g.mudou(this);
  }
  get passoAtual() { return this.receita.passos[this.est.passo]; }
  get total() { return this.receita.passos.length; }
  get terminou() { return this.est.passo >= this.total; }
  acaoAtual() { const p = this.passoAtual; return p && p.acoes ? p.acoes[this.a] : null; }
  // ---------- sincroniza malhas a partir do estado
  _sync(tudo) {
    if(this.projecao)return;
    const est = this.est;
    if (tudo || this._ver !== est.versao) {
      this._ver = est.versao;
      this.mFormas.children.forEach(c => c.traverse(o => (o.geometry && o.geometry.dispose(),o.isInstancedMesh&&o.dispose()))); this.mFormas.clear();
      // Agrupar caixas por material/cor para evitar milhares de draw calls em tecido/mosaico.
      const grupos=new Map(),polys=new Map();for(const fo of est.formas){if(fo.tipo==='poligono'){const k=JSON.stringify([fo.mat||'fio',fo.cor]);if(!polys.has(k))polys.set(k,[]);polys.get(k).push(fo);continue;}if(fo.tipo!=='caixa'||fo.rot){this.mFormas.add(formaMesh(fo));continue;}const key=JSON.stringify([fo.mat||'fio',fo.cor,fo.s]);if(!grupos.has(key))grupos.set(key,[]);grupos.get(key).push(fo);}
      for(const group of polys.values()){const fo=group[0],geo=new THREE.BufferGeometry(),pos=[];for(const f of group)pos.push(...triangulosSuperficie(f.pts));geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));geo.computeVertexNormals();uvPoligonoV36(geo,fo.radialV36===true);this.mFormas.add(new THREE.Mesh(geo,material(fo.mat||'fio',fo.cor)));}
      for(const grupo of grupos.values()){const fo=grupo[0];if(grupo.length<3){for(const f of grupo)this.mFormas.add(formaMesh(f));continue;}const mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(...fo.s),material(fo.mat||'fio',fo.cor),grupo.length),m=new THREE.Matrix4();grupo.forEach((f,i)=>mesh.setMatrixAt(i,m.makeTranslation(...f.c)));mesh.instanceMatrix.needsUpdate=true;this.mFormas.add(mesh);}
      for (const [id, o] of est.objetos) {
        let g = this.mObjetos.get(id);
        if (!g || g.userData.def !== o.def || g.userData.formas !== o.formas) { if (g) {g.traverse(o=>o.geometry?.dispose());this.raiz.remove(g);} g = new THREE.Group(); g.userData.def = o.def; g.userData.formas = o.formas; for (const fo of o.formas) g.add(formaMesh(fo)); this.mObjetos.set(id, g); this.raiz.add(g); }
      }
      for (const [id, g] of this.mObjetos) if (!est.objetos.has(id)) { g.traverse(o=>o.geometry?.dispose());this.raiz.remove(g); this.mObjetos.delete(id); }
    }
    for (const [id, o] of est.objetos) { const g = this.mObjetos.get(id); if (g) { g.position.set(...o.pos); g.rotation.set(...o.rot); g.visible = o.visivel; } }
    for (const [id, f] of est.fios) {
      let m = this.mFios.get(id);
      if (!f.visivel) { if (m) m.visible = false; continue; }
      if (!m) { m = new THREE.Mesh(new THREE.BufferGeometry(), material(f.mat, f.cor)); this.mFios.set(id, m); this.raiz.add(m); }
      m.visible = true;
      if (f.sujo || tudo) { const pts = est.pontosFio(f); m.geometry.dispose(); m.geometry = tuboGeo(pts, f.raio, false); m.material = material(f.mat, f.cor); f.sujo = false; }
    }
    for (const [id, m] of this.mFios) if (!est.fios.has(id)) { this.raiz.remove(m); m.geometry.dispose(); this.mFios.delete(id); }
  }
  _guia() {
    if(this.projecao){const ac=this.acaoAtual();if(ac?.guia)ac._cum??=comprimentos(ac.guia);return;}
    this.mGuia.children.forEach(c => {c.geometry.dispose();c.material.dispose();}); this.mGuia.clear();
    if(this.somenteVer){this.alca.visible=this.anelAlca.visible=this.seta.visible=false;this.pontinhos.forEach(s=>s.visible=false);return;}
    const ac = this.acaoAtual(); this.alca.visible = this.anelAlca.visible = this.seta.visible = !!ac; this.pontinhos.forEach(s => s.visible = !!ac);
    if (!ac || !ac.guia) return;
    ac._cum = ac._cum || comprimentos(ac.guia);
    const rest = prefixo(ac.guia.slice().reverse(), comprimentos(ac.guia.slice().reverse()), 1 - this.p).reverse();
    if (rest.length > 1) {
      const m = new THREE.Mesh(tuboGeo(rest, this.escalaAlca * .18, false), new THREE.MeshBasicMaterial({ color: '#ef8a4c', transparent: true, opacity: .45, depthTest: false }));
      m.renderOrder = 8; this.mGuia.add(m);
    }
    const fim = v3(ac.guia[ac.guia.length - 1]), ant = v3(ac.guia[Math.max(0, ac.guia.length - 3)]);
    this.seta.position.copy(fim); this.seta.scale.setScalar(this.escalaAlca * .55);
    this.seta.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), fim.clone().sub(ant).normalize());
  }
  // ---------- interação
  _telaDe(p, rect=null) { const v = v3(p).project(this.camera); const r = rect || this.renderer.domElement.getBoundingClientRect(); return [(v.x + 1) / 2 * r.width + r.left, (1 - v.y) / 2 * r.height + r.top, v.z]; }
  zoomOficina(fator) { const d=this.camera.position.clone().sub(this.controls.target); const L=d.length(); if(L>0)this.camera.position.copy(this.controls.target).add(d.multiplyScalar(Math.max(this.controls.minDistance||2,Math.min(this.controls.maxDistance||180,L*fator))/L));this.controls.update(); }
  _down(e) {
    if(this.modoOrbita)return;
    const ac = this.acaoAtual(); if (!ac || this.auto || this.arrastando || !e.isPrimary) return;
    const ponta = amostrar(ac.guia, ac._cum || (ac._cum = comprimentos(ac.guia)), this.p), s = this._telaDe(ponta);
    if (Math.hypot(e.clientX - s[0], e.clientY - s[1]) < (e.pointerType==='touch'?44:34)) {
      e.stopImmediatePropagation(); e.preventDefault(); this.arrastando = true; this.ponteiro=e.pointerId; this.controls.enabled = false;
      try { this.renderer.domElement.setPointerCapture(e.pointerId); } catch (x) { }
      this.g.movimento?.({tipo:"inicio",acao:this.a,progresso:this.p});
      this.g.inicioArrasto && this.g.inicioArrasto(this);
    }
  }
  _move(e) {
    if(this.modoOrbita)return;
    const ac = this.acaoAtual(); if (!ac || (this.arrastando && e.pointerId!==this.ponteiro)) return;
    if (!this.arrastando) { // cursor de mão quando passa por cima da bolinha
      const s = this._telaDe(amostrar(ac.guia, ac._cum || (ac._cum = comprimentos(ac.guia)), this.p));
      this.renderer.domElement.style.cursor = Math.hypot(e.clientX - s[0], e.clientY - s[1]) < 34 ? 'grab' : ''; return;
    }
    // procura, na guia à frente, o ponto cuja projeção fica mais perto do mouse
    const rect=this.renderer.domElement.getBoundingClientRect();
    const n = Math.max(40, Math.min(400, ac.guia.length * 6)); let melhor = this.p, dmin = 1e9;
    for (let i = 0; i <= n; i++) { const t = this.p + (Math.min(1, this.p + .3) - this.p) * i / n; const s = this._telaDe(amostrar(ac.guia, ac._cum, t),rect); const d = Math.hypot(e.clientX - s[0], e.clientY - s[1]); if (d < dmin) { dmin = d; melhor = t; } }
    const aceito=dmin < (e.pointerType==='touch'?48:30) && melhor > this.p; this.g.movimento?.({tipo:'arraste',acao:this.a,progresso:this.p,distancia_px:dmin,delta:aceito?melhor-this.p:0,aceito}); if(aceito)this._avancar(melhor-this.p);
  }
  _up(e) { if (this.arrastando && e.pointerId===this.ponteiro) { this.ponteiro=null; this.arrastando = false; this.controls.enabled = true; this.g.movimento?.({tipo:"fim",acao:this.a,progresso:this.p}); this.g.fimArrasto && this.g.fimArrasto(this); } }
  _avancar(dp) {
    const ac = this.acaoAtual(); if (!ac) return;
    this.p = Math.min(1, this.p + dp); this.est.acao(ac, this.p, false); this._sync(false); this._guia();
    this.g.progresso && this.g.progresso(this);
    if (this.p >= .995) this._concluirAcao();
  }
  _concluirAcao() {
    const origem=this.auto?'assistido':'manual'; const ps = this.passoAtual, ac = this.acaoAtual(); this.est.acao(ac, 1, true);
    this.a++; this.p = 0;
    if (this.a >= ps.acoes.length) {
      // passo concluído: aplica depois() e vai ao próximo
      if (ps.depois) ps.depois(this.est);
      this.est.passo++; this.a = 0; this.arrastando = false; if(this.ponteiro!==null&&this.ponteiro!==undefined&&this.renderer.domElement.hasPointerCapture(this.ponteiro))this.renderer.domElement.releasePointerCapture(this.ponteiro); this.ponteiro=null; this.controls.enabled = true;
      this.est.prepararPasso();
      const fil = ps.fileira;
      if (this.auto && this.auto.ate === 'passo') this.auto = null;
      if (this.auto && this.auto.ate === 'fileira' && (!this.passoAtual || this.passoAtual.fileira !== fil)) this.auto = null;
      this.g.passoFeito && this.g.passoFeito(this, ps, origem);
    }
    this._sync(false); this._guia(); this.g.mudou && this.g.mudou(this);
  }
  // começar um passo novo (antes) quando se chega nele por irPara: Estado.irPara não roda o antes do passo atual
  prepararAtual() { this.est.prepararPasso(); }
  fazerSozinho(ate = 'passo') { if (this.somenteVer||this.terminou) return; if (!this.acaoAtual()) { this.pular(); return; } this.auto = { ate }; }
  pular() { if (this.somenteVer||this.terminou) return; const ps=this.passoAtual; this.irPara(this.est.passo + 1); this.g.passoFeito && this.g.passoFeito(this,ps,'assistido'); }
  voltar() { if(this.somenteVer)return;this.g.movimento?.({tipo:"desfazer",acao:this.a,progresso:this.p}); if (this.est.passo > 0 || this.a > 0 || this.p > 0) this.irPara(Math.max(0, this.a > 0 || this.p > 0 ? this.est.passo : this.est.passo - 1)); }
  _loop(t) {
    requestAnimationFrame(this._loop);
    if (!this.receita || this.host.closest('[hidden]') || document.hidden || this.renderer.getContext().isContextLost()) {this._tAnt=t;return;}
    const perf=perfilRender(this.qualidade==='auto'?(this.efetiva||'equilibrado'):this.qualidade,devicePixelRatio||1);
    if(t-(this._tAnt||0)<1000/perf.fps-1)return;
    const intervalo=t-(this._tAnt||t),dt=Math.min(.08,intervalo/1000);this._tAnt=t; if(this.qualidade==='auto'){this.adaptativo??=novoAdaptativo();let q=qualidadeAdaptativa(this.adaptativo,intervalo,perf.fps);if(q!==this.efetiva){this.efetiva=q;this.renderer.setPixelRatio(perfilRender(q,devicePixelRatio||1).dpr);this._medir();this.host.dataset.qualidadeEfetiva=q;}}
    if (this.auto && this.acaoAtual()) { const ac = this.acaoAtual(); const L = ac._cum ? ac._cum[ac._cum.length - 1] : 10; this._avancar(dt * this.velocidade * Math.max(.35, 7 / Math.max(L, 1))); }
    else if (this.auto && !this.acaoAtual() && !this.terminou) { const ps = this.passoAtual; if (ps && (!ps.acoes || !ps.acoes.length)) { this.pular(); if (this.auto && this.auto.ate === 'passo') this.auto = null; } }
    if (this.receita && this.receita.animar) { this.receita.animar(t / 1000, this.est); this._sync(false); }
    this.controls.update();
    // alça e pontinhos
    const ac = this.acaoAtual();
    if (!this.somenteVer && ac && ac.guia) {
      const k = this.escalaAlca, dist = this.camera.position.distanceTo(this.controls.target) / 30;
      const p = amostrar(ac.guia, ac._cum, this.p); this.alca.position.set(...p); this.alca.scale.setScalar(k * .55 * dist);
      this.anelAlca.position.set(...p); this.anelAlca.scale.setScalar(k * .55 * dist * (1 + .12 * Math.sin(t / 300))); this.anelAlca.quaternion.copy(this.camera.quaternion);
      this.pontinhos.forEach((s, i) => { const u = this.p + (1 - this.p) * (((t / 1600) + i / this.pontinhos.length) % 1); s.position.set(...amostrar(ac.guia, ac._cum, u)); s.scale.setScalar(k * .17 * dist); });
      const sp = this._telaDe(p); this.g.mao && this.g.mao(sp, this.passoAtual);
    } else this.g.mao && this.g.mao(null);
    if(this.rotacaoV36&&!this.projecao&&this.host.classList.contains("direto-ativo"))this.raiz.rotation.y=(this.raiz.rotation.y+dt*this.rotacaoV36*Math.PI*2)%(Math.PI*2);else this.raiz.rotation.y=0;
    if(this.cenarioV36){const tool=this.cenarioV36.tool;if(this.diretoPontaV36){const p=this.diretoPontaV36;orientarFerramenta(tool,p,[p[0]-.5,p[1]-.7,p[2]],this.camera);}else if(!this.somenteVer&&ac?.guia?.length>1){const cum=ac._cum??(ac._cum=comprimentos(ac.guia));orientarFerramenta(tool,amostrar(ac.guia,cum,this.p),amostrar(ac.guia,cum,Math.min(1,this.p+.04)),this.camera);}else tool.visible=false;}
    if(this.projecao)this.desenharProjecao();else this.renderer.render(this.scene, this.camera);
    // GIF: repete o passo atual (estado ANTES do passo) em ~3 s
    if (!this.somenteVer && this.gif && this.receita && this.gif.cv.getClientRects().length && t - (this._tGif || 0) > perf.gifMs) {
      this._tGif = t;
      if (!this._estGif || this._estGifPasso !== this.est.passo) { this._estGif = new Estado(this.receita); this._estGif.irPara(this.est.passo); this._estGif.prepararPasso(); this._estGifPasso = this.est.passo; }
      const ps = this.passoAtual, dur = ps && ps.acoes ? 1800 + 900 * ps.acoes.length : 2000;
      const u = ((t % (dur + 700)) / dur);
      this._estGif.fios.forEach(f => f.parcial = null);
      let gifEstado=this._estGif; if(ps && (!ps.acoes?.length || ps.acoes.every(a=>a.tipo==='gesto')) && u>.65){if(!this._estGifDepois||this._estGifDepoisPasso!==this.est.passo||this._estGifDepois.r!==this.receita){this._estGifDepois=new Estado(this.receita);this._estGifDepois.irPara(this.est.passo+1);this._estGifDepoisPasso=this.est.passo;}gifEstado=this._estGifDepois;} this.gif.desenhar(gifEstado, ps, Math.min(1, u), { rotulo: ps ? `passo ${this.est.passo + 1} de ${this.total}` : 'pronto' });
    }
  }
  desenharProjecao(guia=true){const gif=this.projecao;this.camera.updateMatrixWorld();gif.cam=this.camera;gif.desenhar(this.est,null,0,{fundo:this.cenarioV36?.def[3]||'#303238',bancada:true});if(this.diretoPontaV36){const ctx=gif.ctx,rect=this.renderer.domElement.getBoundingClientRect(),sx=gif.cv.width/Math.max(1,rect.width),sy=gif.cv.height/Math.max(1,rect.height),[x,y]=this._telaDe(this.diretoPontaV36,rect);ctx.beginPath();ctx.arc((x-rect.left)*sx,(y-rect.top)*sy,6*sx,0,Math.PI*2);ctx.fillStyle='#fff';ctx.fill();ctx.strokeStyle='#774b36';ctx.lineWidth=2;ctx.stroke();}const ac=this.acaoAtual();if(guia&&!this.somenteVer&&ac?.guia){const ctx=gif.ctx,rect=this.renderer.domElement.getBoundingClientRect(),sx=gif.cv.width/Math.max(1,rect.width),sy=gif.cv.height/Math.max(1,rect.height),project=p=>{const [x,y]=this._telaDe(p,rect);return [(x-rect.left)*sx,(y-rect.top)*sy]};const rem=prefixo(ac.guia.slice().reverse(),comprimentos(ac.guia.slice().reverse()),1-this.p).reverse();ctx.strokeStyle='#ffb46f';ctx.lineWidth=2*sx;ctx.setLineDash([5*sx,4*sx]);ctx.beginPath();rem.forEach((p,i)=>{const q=project(p);i?ctx.lineTo(...q):ctx.moveTo(...q)});ctx.stroke();ctx.setLineDash([]);const q=project(amostrar(ac.guia,ac._cum,this.p));ctx.fillStyle='#ff904d';ctx.beginPath();ctx.arc(...q,8*sx,0,2*Math.PI);ctx.fill();ctx.strokeStyle='#fff';ctx.stroke();}}
  foto(w = 640, h = 480) { if(this.projecao){const cv=document.createElement('canvas');cv.width=w;cv.height=h;const gif=new Gif(cv);gif.cam=this.camera.clone();gif.cam.aspect=w/h;gif.cam.updateProjectionMatrix();gif.cam.updateMatrixWorld();gif.desenhar(this.est,null,0,{fundo:'#303238'});return cv.toDataURL('image/jpeg',.88);} const guias=[this.mGuia,this.alca,this.anelAlca,this.seta,...this.pontinhos]; const vis=guias.map(g=>g.visible); guias.forEach(g=>g.visible=false); // imagem da cena 3D (capa do manual)
    const ow = this.renderer.domElement.width, oh = this.renderer.domElement.height; this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
    this.renderer.render(this.scene, this.camera); const url = this.renderer.domElement.toDataURL('image/jpeg', .88); this._medir(); guias.forEach((g,i)=>g.visible=vis[i]); return url;
  }
  destruir() { liberarCenario(this.cenarioV36);this.renderer.dispose(); this.host.innerHTML = ''; }
}
