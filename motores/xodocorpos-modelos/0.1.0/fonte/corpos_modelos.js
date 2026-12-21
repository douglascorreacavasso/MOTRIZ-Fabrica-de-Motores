// corpos_modelos.js — monta em 3D os corpos da FÁBRICA (corpos_v2.js): formatos novos e corpos modulares (parte de baixo × parte de cima).
// Escrito pelo Claude em 06/12/2026 (infraestrutura). Lê peças geométricas (rbox, cyl, tcyl, sph, cap, tor, tela) e grupos de animação.
// A evolução continua mandando nas CORES ($1 = cor do corpo, $2 = cor do detalhe) e no tamanho; o formato vem do corpo escolhido.
import * as THREE from 'three';
import { Rosto } from './nucleo/rosto.js';
import { mat, caixa } from './nucleo/pecas.js';
import { CORPOS_V2 } from './corpos_v2.js';
import './player-malhas-core.js';
import './studio-games-mesh.js';
import './studio-games-quality.js';
import './player-texturas-core.js';
import './xodo-body-n4.js';
import './xodo-n5-surface.js';

export const POR_ID = Object.fromEntries(CORPOS_V2.map(c => [c.id, c]));
export const ehModelo = (id) => typeof id === 'string' && Object.hasOwn(POR_ID, id);

const GRAUS = Math.PI / 180;
const cacheGeo = new Map();
const geo = (chave, fab) => { if (!cacheGeo.has(chave)) cacheGeo.set(chave, fab()); return cacheGeo.get(chave); };

// cilindro com borda arredondada (sólido de revolução com perfil em arco)
function cilArredondado(r1, r2, h, raio) {
  const r = Math.max(0, Math.min(raio, r1 * 0.98, r2 * 0.98, h * 0.49)); if (r < h * 0.02) return new THREE.CylinderGeometry(r1, r2, h, 36);
  const pts = []; const hh = h / 2; const N = 5;
  pts.push(new THREE.Vector2(0.0001, -hh));
  for (let i = 0; i <= N; i++) { const a = -Math.PI / 2 + (i / N) * (Math.PI / 2); pts.push(new THREE.Vector2(r1 - r + Math.cos(a) * r, -hh + r + Math.sin(a) * r)); }
  for (let i = 0; i <= N; i++) { const a = (i / N) * (Math.PI / 2); pts.push(new THREE.Vector2(r2 - r + Math.cos(a) * r, hh - r + Math.sin(a) * r)); }
  pts.push(new THREE.Vector2(0.0001, hh));
  return new THREE.LatheGeometry(pts, 40);
}

function corDe(c, c1, c2) { return c === '$1' ? c1 : (c === '$2' ? c2 : new THREE.Color(c).getHex()); }

// Os mapas N5 são realmente amostrados pelo MeshPhysicalMaterial, com reflexo do ambiente PMREM.
// O mesmo pack neutro é compartilhado por toda a família (cor base por peça); não alocar por robô.
let mapasN5=null;
function mapas(){if(mapasN5)return mapasN5;const size=512,pack=globalThis.XodoN5Surface.pack(size),out={};
  for(const [id,buf] of Object.entries(pack.channels)){const t=new THREE.DataTexture(new Uint8Array(buf.buffer,buf.byteOffset,buf.byteLength),size,size,THREE.RGBAFormat);if(id==='albedo')t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=THREE.LinearFilter;t.needsUpdate=true;out[id]=t;}mapasN5=out;return out}
function materialN5(p,cor){const css='#'+new THREE.Color(cor).getHexString(),s=globalThis.XodoBodyN4.surface(p,css),t=mapas(),g=p.g||0;
  return new THREE.MeshPhysicalMaterial({color:cor,map:t.albedo,normalMap:t.normal,normalScale:new THREE.Vector2(s.strength*.45,s.strength*.45),roughnessMap:t.roughness,roughness:Math.min(1,s.roughness*2),metalnessMap:t.metallic,metalness:s.metalness,aoMap:t.ao,aoMapIntensity:.30,clearcoat:s.clearcoat,clearcoatRoughness:.075,ior:1.46,envMapIntensity:1.15,emissive:g?cor:0,emissiveIntensity:g*.9});
}
function malha(p,K,c1,c2){const P=globalThis.PlayerMesh,M=globalThis.XodoBodyN4,cor=corDe(p.c,c1,c2);const m=M.piece(p,2),normal=P.normals(m),uv=P.uv(m),pos=[],norm=[],tex=[];
 for(let i=0;i<m.f.length;i++)for(let j=0;j<3;j++){const k=m.f[i][j];pos.push(...m.v[k].map((v,a)=>(v-p.p[a])*K));norm.push(...normal[k]);tex.push(...uv[i][j]);}
 const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));geometry.setAttribute('normal',new THREE.Float32BufferAttribute(norm,3));geometry.setAttribute('uv',new THREE.Float32BufferAttribute(tex,2));geometry.setAttribute('uv1',new THREE.Float32BufferAttribute(tex,2));geometry.setAttribute('uv2',new THREE.Float32BufferAttribute(tex,2));geometry.computeBoundingSphere();
 const mesh=new THREE.Mesh(geometry,materialN5(p,cor));mesh.position.set(...p.p.map(v=>v*K));return mesh;
}
// monta o corpo. forma = {corpo:{cor, cor2, tam, rosto, modelo}} (corpo.modelo = id da fábrica)
export function montarCorpoModelo(chave, forma, p) {
  const spec = POR_ID[p.modelo]; const T = p.tam || 70, K = T * 1.0;
  const c1 = new THREE.Color(p.cor).getHex(), c2 = new THREE.Color(p.cor2).getHex();
  const g = new THREE.Group(), corpo = new THREE.Group(); g.add(corpo);
  const J = {}, luzes = [], rodas = [], esteiras = [];
  const grupos = {};
  for (const [nome, gd] of Object.entries(spec.grupos || {})) {
    const gr = new THREE.Group(); gr.position.set(gd.pv[0] * K, gd.pv[1] * K, gd.pv[2] * K); corpo.add(gr); grupos[nome] = gr;
    gr.userData.lado = gd.lado || 1;
    if (gd.anim === 'roda') rodas.push(gr);
    else if (gd.anim === 'perna' || gd.anim === 'braco' || gd.anim === 'garra') { J[`${gd.anim}_${nome}_${(gd.lado || 1) < 0 ? '-1' : '1'}`] = gr; }
  }
  // Garras descendem do braço: o pivô permanece ligado durante toda a animação.
  for(const [nome,gd] of Object.entries(spec.grupos||{})){if(gd.parent&&grupos[gd.parent]){const gr=grupos[nome],pa=grupos[gd.parent],pv=spec.grupos[gd.parent].pv;gr.position.set(...gd.pv.map((v,i)=>(v-pv[i])*K));pa.add(gr);}}
  let rosto = null, tela = null, topo = 0; const olhos=[];
  for (const pc of spec.pecas) {
    const pai = pc.j && grupos[pc.j] ? grupos[pc.j] : corpo;
    const off = pai === corpo ? null : new THREE.Vector3(...spec.grupos[pc.j].pv).multiplyScalar(K);
    topo = Math.max(topo, (pc.p?.[1] || 0) + (pc.s?.[1] || 0));
    if (pc.k === 'tela') {
      const w = pc.s[0] * 2 * K, h = pc.s[1] * 2 * K;
      rosto = new Rosto(p.rosto || 'xodo', 512, Math.round(512 * h / w));
      try { rosto.definir('feliz'); } catch (e) { /* rosto padrão */ }
      const tex = new THREE.CanvasTexture(rosto.canvas); tex.colorSpace = THREE.SRGBColorSpace;
      const mold = caixa(w + 3, h + 3, 2, new THREE.MeshPhysicalMaterial({color:0x0a0a12,roughness:.09,metalness:.1,clearcoat:1,clearcoatRoughness:.045,ior:1.46}), Math.min(w, h) * 0.18, 6);
      tela = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false })); tela.userData.textura = tex;
      const pos = new THREE.Vector3(pc.p[0] * K, pc.p[1] * K, pc.p[2] * K); if (off) pos.sub(off);
      mold.position.copy(pos); tela.position.copy(pos).add(new THREE.Vector3(0, 0, 1.05)); pai.add(mold); pai.add(tela);
      continue;
    }
    const mesh = malha(pc, K, c1, c2); if (!mesh) continue;
    if (off) mesh.position.sub(off);
    pai.add(mesh); if(pc.n==='olho'&&spec.id==='c_ovo_0')olhos.push(mesh);
    if ((pc.g || 0) > 0 && mesh.material) luzes.push(mesh);
  }
  if(spec.id==='c_ovo_0'){J.cabeca=corpo;let target=1;rosto={definir(nome){target=/sono|dormindo/.test(nome)?.20:1;return true},passo(dt){for(const eye of olhos)eye.scale.y+=(target-eye.scale.y)*Math.min(1,dt*10)}};}
  g.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  g.userData = { chave, J, luzes, rodas, esteiras, rosto, tela, altura: topo * K * 1.15 };
  return g;
}
