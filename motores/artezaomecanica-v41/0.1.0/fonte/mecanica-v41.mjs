// V41 — mecânica real por mimetismo de tutoriais:
// 1) Filtro dos sonhos: nó inicial no topo, meias-voltas no aro (por fora → por dentro),
//    depois cada nó passa no MEIO do fio da volta anterior; a teia se forma pela tensão (puxar).
// 2) Wire wrapping: arame apertado na pedra (encosta na superfície), cesto de meridianos + voltas.
import * as T from 'three';
const TAU=Math.PI*2,V=(x,y,z)=>new T.Vector3(x,y,z);

// ---------- Filtro dos sonhos ----------
// nos: [{tipo:'aro',ang}|{tipo:'fio',host:k,t}] em ordem de criação. Segmento k = do nó k ao nó k+1.
// Formas de aro: 'circulo', 3 (triângulo), 4 (quadrado), 5 (pentágono), 6 (hexágono), 'retangulo'.
export function verticesAro(forma,R){if(forma==='circulo'||!forma)return null;if(forma==='retangulo')return [[R,R*.68],[-R,R*.68],[-R,-R*.68],[R,-R*.68]];const k=+forma,off=k===4?Math.PI/4:Math.PI/2;return Array.from({length:k},(_,i)=>{const a=off+i*TAU/k;return [R*Math.cos(a),R*Math.sin(a)]})}
// Ponto do aro na direção "ang" (raio saindo do centro) + normal para fora.
export function pontoAro(f,ang){const c=Math.cos(ang),s=Math.sin(ang);if(!f.vert)return {p:[f.R*c,f.R*s],n:[c,s]};let best=null;const V=f.vert;for(let i=0;i<V.length;i++){const a=V[i],b=V[(i+1)%V.length],ex=b[0]-a[0],ey=b[1]-a[1],den=c*ey-s*ex;if(Math.abs(den)<1e-12)continue;const t=(a[0]*ey-a[1]*ex)/den,u=(a[0]*s-a[1]*c)/den;if(t>0&&u>=-1e-9&&u<=1+1e-9&&(!best||t<best.t)){const L=Math.hypot(ex,ey);best={t,p:[c*t,s*t],n:[ey/L,-ex/L]}}}if(best&&best.n[0]*c+best.n[1]*s<0)best.n=[-best.n[0],-best.n[1]];return best}
// Ponto mais próximo do aro (para o clique): devolve o ângulo, a distância e o ponto.
export function pertoAro(f,x,y){if(!f.vert){const r=Math.hypot(x,y);return {ang:Math.atan2(y,x),d:Math.abs(r-f.R)}}let best={d:1e9};const V=f.vert;for(let i=0;i<V.length;i++){const a=V[i],b=V[(i+1)%V.length],ex=b[0]-a[0],ey=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*ex+(y-a[1])*ey)/(ex*ex+ey*ey))),px=a[0]+ex*t,py=a[1]+ey*t,d=Math.hypot(x-px,y-py);if(d<best.d)best={d,ang:Math.atan2(py,px)}}return best}
export function criarFiltro(R=1,forma='circulo'){return {R,forma,vert:verticesAro(forma,R),nos:[],pos:[],ponta:null}}
const ultimaVolta=f=>{const N=Math.max(4,f.nos.filter(o=>o.tipo==='aro').length),n=f.nos.length;return new Set(Array.from({length:Math.min(N,n)},(_,k)=>n-1-k))};
export function addNoAro(f,ang){f.nos.push({tipo:'aro',ang});resolver(f,80,ultimaVolta(f))}
export function addNoFio(f,host,t=.5){if(host<0||host>=f.nos.length-1+(f.ponta?1:0))return false;f.nos.push({tipo:'fio',host,t});resolver(f,80,ultimaVolta(f));return true}
// Sequência global do fio: para cada segmento k, nó k → nós hospedados em k (por t) → nó k+1 (ou a ponta solta).
export function sequencia(f){const n=f.nos.length,hosp=new Map();f.nos.forEach((o,j)=>{if(o.tipo==='fio'){if(!hosp.has(o.host))hosp.set(o.host,[]);hosp.get(o.host).push(j)}});for(const l of hosp.values())l.sort((a,b)=>f.nos[a].t-f.nos[b].t);const seq=[];for(let k=0;k<n;k++){seq.push(k);for(const j of hosp.get(k)||[])seq.push(j)}if(f.ponta)seq.push('ponta');return seq}
export function resolver(f,iter=300,livres=null){
 const n=f.nos.length;f.pos=f.nos.map((o,j)=>f.pos[j]||null);
 for(let j=0;j<n;j++){const o=f.nos[j];if(o.tipo==='aro')f.pos[j]=pontoAro(f,o.ang).p;else if(!f.pos[j]){const a=f.pos[o.host],b=f.pos[o.host+1]||f.pos[j-1]||a;f.pos[j]=[a[0]+(b[0]-a[0])*o.t,a[1]+(b[1]-a[1])*o.t]}}
 const seq=sequencia(f),P=i=>i==='ponta'?f.ponta:f.pos[i],viz=new Map();
 for(let s=0;s<seq.length;s++){const i=seq[s];if(i==='ponta'||f.nos[i].tipo==='aro'||(livres&&!livres.has(i)))continue;if(!viz.has(i))viz.set(i,[]);if(s>0)viz.get(i).push(seq[s-1]);if(s<seq.length-1)viz.get(i).push(seq[s+1])}
 // Fio tenso = comprimento total mínimo: cada nó livre vai para a mediana geométrica dos vizinhos (Weiszfeld).
 for(let it=0;it<iter;it++)for(const [i,vs] of viz){let sx=0,sy=0,sw=0,p=f.pos[i];for(const v of vs){const q=P(v);if(!q)continue;const d=Math.max(1e-4,Math.hypot(q[0]-p[0],q[1]-p[1]));sx+=q[0]/d;sy+=q[1]/d;sw+=1/d}if(f.vert){const d=Math.max(1e-4,Math.hypot(p[0],p[1])),w=(f.puxar??.45)/d;sw+=w}/* mão puxando para o centro: no aro reto o fio não sai do aro sozinho */if(sw>0)f.pos[i]=[sx/sw,sy/sw]}
 return f;
}
// Padrão clássico: N nós no aro, depois cada nó j hospeda o segmento j-N (meio do fio anterior).
export function angulosAro(f,N){if(!f.vert)return Array.from({length:N},(_,i)=>Math.PI/2-i*TAU/N);const c=caminhoAro(f,2000),tot=c[c.length-1].s;let k0=0,best=1e9;c.forEach((q,k)=>{const d=Math.hypot(q.p[0],q.p[1]-f.R*2);if(d<best){best=d;k0=k}});const out=[];for(let i=0;i<N;i++){const alvo=(c[k0].s-i*tot/N+tot*4)%tot;let q=c[0];for(const x of c){if(x.s>=alvo){q=x;break}}out.push(Math.atan2(q.p[1],q.p[0]))}return out}
// Padrão clássico: N meias-voltas espaçadas por igual no aro (qualquer forma), depois uma no meio de cada fio anterior.
export function padraoClassico(N=8,voltas=5,R=1,forma='circulo'){const f=criarFiltro(R,forma);for(const a of angulosAro(f,N))addNoAro(f,a);for(let j=N;j<N*(1+voltas);j++){const a=f.pos[j-N],b=f.pos[j-N+1];if(j>=2*N&&Math.hypot(a[0]-b[0],a[1]-b[1])<R*.06)break;addNoFio(f,j-N,.5)}return f}
// Comprimento total e número de cruzamentos de fio "passando por dentro" (cada nó de fio = 1 laçada).
export function medirFiltro(f){const seq=sequencia(f);let L=0;for(let s=1;s<seq.length;s++){const a=seq[s-1]==='ponta'?f.ponta:f.pos[seq[s-1]],b=seq[s]==='ponta'?f.ponta:f.pos[seq[s]];L+=Math.hypot(a[0]-b[0],a[1]-b[1])}return {nos:f.nos.length,laçadasNoAro:f.nos.filter(o=>o.tipo==='aro').length,laçadasNoFio:f.nos.filter(o=>o.tipo==='fio').length,comprimento:L}}

const mat=(c,o={})=>new T.MeshStandardMaterial({color:c,roughness:o.r??.8,metalness:o.m??0,side:T.DoubleSide});
function tubo(pts,r,c,o={}){const cv=new T.CatmullRomCurve3(pts,false,'centripetal');return new T.Mesh(new T.TubeGeometry(cv,Math.max(16,pts.length*8),r,8,false),mat(c,o))}
// Meia-volta (half hitch) no aro: o fio passa POR FORA do aro, volta POR DENTRO e sai pela laçada.
function meiaVoltaAro(P,nrm,rt,rf){const pts=[],c=nrm[0],s=nrm[1],tx=-s,ty=c;for(let i=0;i<=40;i++){const a=i/40*TAU*1.15-Math.PI/2,rr=(rt+rf)*Math.cos(a),z=(rt+rf)*Math.sin(a),off=(i/40-.5)*rf*5;pts.push(V(P[0]+rr*c+tx*off,P[1]+rr*s+ty*off,z))}return pts}
// Caminho do aro amostrado por comprimento (círculo ou polígono), com normal para fora.
function caminhoAro(f,n=600){const out=[];if(!f.vert){for(let i=0;i<=n;i++){const a=i/n*TAU;out.push({p:[f.R*Math.cos(a),f.R*Math.sin(a)],n:[Math.cos(a),Math.sin(a)],s:a*f.R})}return out}
 const V=f.vert,L=V.map((a,i)=>{const b=V[(i+1)%V.length];return Math.hypot(b[0]-a[0],b[1]-a[1])}),tot=L.reduce((x,y)=>x+y,0);let acc=0;
 for(let k=0;k<V.length;k++){const a=V[k],b=V[(k+1)%V.length],m=Math.max(2,Math.round(n*L[k]/tot)),nx=(b[1]-a[1])/L[k],ny=-(b[0]-a[0])/L[k],sg=(nx*(a[0]+b[0])+ny*(a[1]+b[1]))>0?1:-1;for(let i=0;i<m;i++){const t=i/m;out.push({p:[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t],n:[nx*sg,ny*sg],s:acc+L[k]*t})}acc+=L[k]}
 out.push({...out[0],s:tot});return out}
// Laçada em volta do fio hospedeiro, na direção d.
function lacadaFio(p,d,rf){const n=V(-d.y,d.x,0),pts=[];for(let i=0;i<=30;i++){const a=i/30*TAU*1.1;pts.push(p.clone().addScaledVector(n,Math.cos(a)*rf*2.4).add(V(0,0,Math.sin(a)*rf*2.4)).addScaledVector(d,(i/30-.5)*rf*3))}return pts}
export function filtro3D(f,{rt=.035,rf=.011,corAro='#6E472A',corFio='#F5EDE0',mostrarPonta=true}={}){
 const g=new T.Group(),R=f.R,cam=caminhoAro(f);g.add(tubo(cam.map(q=>V(q.p[0],q.p[1],0)),rt,corAro,{r:.9}));
 // aro encapado com fio em espiral
 const enc=[];for(let i=0;i<cam.length;i++)for(let k=0;k<3;k++){const q=cam[i],nx=cam[Math.min(cam.length-1,i+1)],t=k/3,px=q.p[0]+(nx.p[0]-q.p[0])*t,py=q.p[1]+(nx.p[1]-q.p[1])*t,u=(q.s+(nx.s-q.s)*t)*110;enc.push(V(px+q.n[0]*rt*.95*Math.cos(u),py+q.n[1]*rt*.95*Math.cos(u),rt*.95*Math.sin(u)))}g.add(tubo(enc,rf*.8,'#5a3a22'));
 const seq=sequencia(f),P=i=>i==='ponta'?f.ponta:f.pos[i],Z=i=>i==='ponta'?0:(f.nos[i].tipo==='aro'?0:((i%2)?rf:-rf)); // passa por cima/por baixo
 const k0=seq.map(i=>V(P(i)[0],P(i)[1],Z(i))),pts=[];for(let s=0;s<k0.length;s++){if(s)for(let u=1;u<6;u++)pts.push(k0[s-1].clone().lerp(k0[s],u/6));pts.push(k0[s])}if(pts.length>1)g.add(tubo(pts,rf,corFio));
 f.nos.forEach((o,j)=>{if(o.tipo==='aro'){const q=pontoAro(f,o.ang);g.add(tubo(meiaVoltaAro(q.p,q.n,rt,rf),rf,corFio))}else{const a=f.pos[o.host],b=f.pos[o.host+1]||f.pos[j],d=V(b[0]-a[0],b[1]-a[1],0).normalize();g.add(tubo(lacadaFio(V(f.pos[j][0],f.pos[j][1],0),d,rf),rf,corFio))}});
 if(f.nos.length&&f.nos[0].tipo==='aro'){const q0=pontoAro(f,f.nos[0].ang),p=V(q0.p[0],q0.p[1],0);g.add(new T.Mesh(new T.SphereGeometry(rf*3.2,12,10),mat(corFio)));g.children.at(-1).position.copy(p);g.add(tubo([p,p.clone().add(V(.05,.12,0)),p.clone().add(V(.02,.25,.01))],rf,corFio))}
 return g;
}

// ---------- Wire wrapping ----------
// Pedra = elipsoide (a,b,c). Arame de raio r projetado na superfície + r ao longo da normal => encosta de verdade.
export function naPedra(d,[a,b,c],r){const k=1/Math.sqrt((d.x/a)**2+(d.y/b)**2+(d.z/c)**2),s=d.clone().multiplyScalar(k),n=V(s.x/a/a,s.y/b/b,s.z/c/c).normalize();return s.addScaledVector(n,r*.92)}
export function folgaMedia(pts,[a,b,c],r){let soma=0;for(const p of pts){const d=p.clone(),k=1/Math.sqrt((d.x/a)**2+(d.y/b)**2+(d.z/c)**2),s=d.clone().multiplyScalar(k);soma+=Math.max(0,p.distanceTo(V(0,0,0))-s.length()-r)}return soma/pts.length}
export function gaiola(etapa,{eixos=[.42,.62,.26],r=.022,cobre='#C06842',pedra='#1A4852'}={}){
 const g=new T.Group(),E=eixos,st=new T.Mesh(new T.SphereGeometry(1,64,48),new T.MeshPhysicalMaterial({color:pedra,roughness:.08,clearcoat:1,clearcoatRoughness:.05}));st.scale.set(...E);g.add(st);
 const fios=[],metal={m:.9,r:.32};
 const nMer=4;
 // 1) meridianos: 4 fios que descem do topo e passam por baixo da pedra, encostados (apertados) na superfície
 if(etapa>=1)for(let m=0;m<nMer;m++){const ph=(m+.5)/nMer*Math.PI,pts=[];for(let i=0;i<=80;i++){const t=-Math.PI/2+i/80*Math.PI*2*(etapa>=1?1:0),d=V(Math.cos(t)*Math.cos(ph),Math.sin(t),Math.cos(t)*Math.sin(ph));pts.push(naPedra(d,E,r))}fios.push(pts)}
 // 2..3) voltas horizontais apertadas que dão UMA laçada em cada meridiano (prende o cesto)
 const lat=etapa>=3?[-.45,0,.45]:etapa>=2?[0]:[];
 for(const la of lat){const pts=[];for(let i=0;i<=nMer*2*40;i++){const t=i/(nMer*2*40)*TAU,d=V(Math.cos(la)*Math.cos(t),Math.sin(la),Math.cos(la)*Math.sin(t));const near=Math.abs(((t/(Math.PI/nMer)-.5)%1+1)%1-.5),w=near<.1?.5+.5*Math.cos(near/.1*Math.PI):0;let p=naPedra(d,E,r*(1+2*w));if(w>0){const a=i*.9;p=p.add(V(0,Math.sin(a)*r*2*w,0))}pts.push(p)}fios.push(pts)}
 // 4) topo: os fios se torcem juntos e formam a argola de pendurar
 if(etapa>=4){const top=naPedra(V(0,1,0),E,r),tw=[];for(let i=0;i<=60;i++){const t=i/60,a=t*TAU*4;tw.push(top.clone().add(V(Math.cos(a)*r*1.4,t*.22,Math.sin(a)*r*1.4)))}fios.push(tw);const ar=[];for(let i=0;i<=40;i++){const a=i/40*TAU;ar.push(top.clone().add(V(Math.sin(a)*.09,.22+.09-Math.cos(a)*.09,0)))}fios.push(ar)}
 if(etapa===0)fios.push([V(.7,.7,0),V(.8,0,0),V(.75,-.7,0)]);
 for(const pts of fios){const cv=new T.CatmullRomCurve3(pts);g.add(new T.Mesh(new T.TubeGeometry(cv,pts.length*3,r,8,false),mat(cobre,metal)))}
 g.userData.folga=etapa>=1?fios.slice(0,nMer).map(f=>folgaMedia(f,E,r*.92)).reduce((a,b)=>a+b,0)/nMer:null;g.userData.folgaVoltas=lat.length?fios.slice(nMer,nMer+lat.length).map(f=>folgaMedia(f,E,r*.92)).reduce((a,b)=>a+b,0)/lat.length:null;
 return g;
}

// ---------- Amigurumi (crochê em espiral, ponto baixo, recheado) ----------
// Receita padrão de bola: anel mágico com 6 pb; aumentos 12-18-24-30-36; 6 voltas sem aumento;
// diminuições 30-24-18-12-6; fechar. Cada ponto baixo aparece por fora como um "V" de fio grosso
// apoiado na volta anterior, com a corrente de cima (a "trancinha") deitada na borda.
export const RECEITA_BOLA=[6,12,18,24,30,36,36,36,36,36,36,36,30,24,18,12,6];
function enchimento(R){let geo=new T.SphereGeometry(R,96,64);const p=geo.attributes.position;for(let i=0;i<p.count;i++){const v=V(p.getX(i),p.getY(i),p.getZ(i)),k=1+.06*Math.sin(v.x*23+v.y*7)*Math.sin(v.z*19-v.y*11)+.04*Math.sin(v.x*41+v.z*37);v.multiplyScalar(k);p.setXYZ(i,v.x,v.y,v.z)}geo.computeVertexNormals();return new T.Mesh(geo,new T.MeshStandardMaterial({color:'#F7F4EE',roughness:1,flatShading:false}))}
export function amigurumi(voltas,{R=.7,cor='#E8A23A',rf=.03,recheio=false,olhos=false,receita=RECEITA_BOLA}={}){
 const g=new T.Group(),N=receita.length,dphi=Math.PI/(N+.6),fios=[];
 const S=(phi,th,k=1)=>{const r=R*k+rf;return V(r*Math.sin(phi)*Math.cos(th),r*Math.cos(phi),r*Math.sin(phi)*Math.sin(th))};
 for(let k=0;k<Math.min(voltas,N);k++){
  const n=receita[k],p0=(k+.3)*dphi,p1=(k+1.3)*dphi,drift=k*.06;          // espiral: cada volta começa um pouco adiante
  const top=[];
  for(let j=0;j<n;j++){
   const th=(j+.5)/n*TAU+drift,w=TAU/n*.5;
   const base=S(p0,th),esq=S(p1,th-w*.92),dir=S(p1,th+w*.92),meio=S((p0+p1)/2,th,1.015);
   // as duas pernas do V (fio grosso, roliço, encostado na bola)
   fios.push([base,S((p0*2+p1)/3,th-w*.35,1.02),esq]);fios.push([base,S((p0*2+p1)/3,th+w*.35,1.02),dir]);
   top.push(S(p1,th-w*.6,1.01),S(p1+dphi*.12,th,1.03),S(p1,th+w*.6,1.01));
   void meio;
  }
  top.push(top[0].clone());fios.push(top); // a corrente da volta (laçadas de cima)
 }
 for(const pts of fios)g.add(tubo(pts,rf,cor,{r:.95}));
 if(k0(voltas)&&recheio)g.add(enchimento(R*.93));
 if(voltas>=N){g.add(esfera(S(0,0,1),rf*1.2,cor));}
 if(olhos){for(const s of [-1,1]){const p=S(Math.PI*.42,Math.PI/2+s*.32,1.02);const o=new T.Mesh(new T.SphereGeometry(.07,24,16),new T.MeshPhysicalMaterial({color:'#111',roughness:.08,clearcoat:1}));o.position.copy(p);g.add(o)}
  const boca=[S(Math.PI*.56,Math.PI/2-.14,1.03),S(Math.PI*.6,Math.PI/2,1.03),S(Math.PI*.56,Math.PI/2+.14,1.03)];g.add(tubo(boca,rf*.6,'#5A2A12'))}
 return g;
}
const k0=v=>v>=4;
function esfera(p,r,c){const m=new T.Mesh(new T.SphereGeometry(r,12,10),mat(c));m.position.copy(p);return m}
