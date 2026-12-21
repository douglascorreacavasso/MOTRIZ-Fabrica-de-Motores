// V39 — enrolar em espiral por mimetismo do gesto real de tie-dye:
// prende o centro, gira, o tecido é puxado para dentro e o excesso de circunferência
// vira pregas que sobem e deitam no sentido do giro, formando um "rolo" redondo.
// Modelo geométrico (não é solver físico): conserva o comprimento tangencial de cada anel
// (circunferência 2πr comprimida em 2πρ vira altura de prega) e mantém frente/verso alinhados.
import {malhaRoupa} from './tiedye-v35.mjs';
import {ESPESSURA} from './tecido-seguro-v37.mjs';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export const PREGAS=7;

// Subdivide a face da frente (2 níveis = 16× triângulos) para as pregas terem resolução.
export function malhaDensa(d,size=1,niveis=2){
 let pts=d.points.slice(),tri=d.indices.slice(0,d.frontTriangles*3);
 for(let l=0;l<niveis;l++){
  let mid=new Map(),out=[];
  const m=(a,b)=>{let k=a<b?a+':'+b:b+':'+a;let v=mid.get(k);if(v===undefined){v=pts.length/2;pts.push((pts[2*a]+pts[2*b])/2,(pts[2*a+1]+pts[2*b+1])/2);mid.set(k,v)}return v};
  for(let i=0;i<tri.length;i+=3){let [a,b,c]=[tri[i],tri[i+1],tri[i+2]],ab=m(a,b),bc=m(b,c),ca=m(c,a);out.push(a,ab,ca, ab,b,bc, ca,bc,c, ab,bc,ca)}
  tri=out;
 }
 const n=pts.length/2,cnt=new Map();
 for(let i=0;i<tri.length;i+=3)for(let k=0;k<3;k++){let a=tri[i+k],b=tri[i+(k+1)%3],key=a<b?a+':'+b:b+':'+a;let o=cnt.get(key);cnt.set(key,o?{...o,c:o.c+1}:{a,b,c:1})}
 let idx=tri.slice();
 for(let i=0;i<tri.length;i+=3)idx.push(tri[i]+n,tri[i+2]+n,tri[i+1]+n);
 for(let e of cnt.values())if(e.c===1)idx.push(e.a,e.b,e.b+n, e.a,e.b+n,e.a+n);
 return malhaRoupa({...d,points:pts,indices:idx,frontTriangles:tri.length/3,contornoV38:true},size);
}

function raio(src,cx,cz){let R=0;for(let i=0;i<src.n;i++)R=Math.max(R,Math.hypot(src.p[3*i]-cx,src.p[3*i+2]-cz));return Math.max(R,.2)}

// fold 0..1 = quanto já girou. sinal = sentido do gesto (+1/-1).
// V39c: rosa de tecido (referência do jogo): pouca base, a altura vem dos braços roliços em espiral,
// borda que desce arredondada (sem parede de "queijo"), rugas e contorno irregular.
export const CFG_ESPIRAL={pregas:5,voltas:1.25,braco:1.4,base:.1,sulco:1,perfil:.65,borda:4,rugas:.02,freq:12,contorno:.35,lean:.3,disco:.22,sat:5,nucleo:.3,voltasPrega:.6,labio:.07};
const ruido=(a,b)=>Math.sin(a*1.7+b*2.3)*.5+Math.sin(a*3.1-b*1.3+1.7)*.3+Math.sin(a*5.3+b*4.7+.5)*.2;
function distBorda(src){const n=src.n,p=src.p,cnt=new Map();for(let i=0;i<src.idx.length;i+=3){const t=[src.idx[i],src.idx[i+1],src.idx[i+2]];if(t.some(j=>j>=n))continue;for(let k=0;k<3;k++){let a=t[k],b=t[(k+1)%3],key=a<b?a*1e6+b:b*1e6+a;cnt.set(key,(cnt.get(key)||0)+1)}}const B=new Set();for(const [k,c] of cnt)if(c===1){B.add(Math.floor(k/1e6));B.add(k%1e6)}const bx=[...B].map(j=>[p[3*j],p[3*j+2]]),d=new Float32Array(n);for(let i=0;i<n;i++){let m=Infinity,x=p[3*i],z=p[3*i+2];for(const [u,v] of bx){const q=(x-u)**2+(z-v)**2;if(q<m)m=q}d[i]=Math.sqrt(m)}return d}
export function enrolarEspiral(src,center,fold,sinal=1,cfg=CFG_ESPIRAL){
 const C={...CFG_ESPIRAL,...cfg},f=clamp(fold,0,1),e=f*f*(3-2*f),er=1-Math.pow(1-f,2.2),n=src.n,p=src.p,out=new Array(p.length);
 if(!src._expo)src._expo=new Float32Array(src.n);
 if(!src._dB)src._dB=distBorda(src);
 const cx=center[0],cz=center[1];
 if(!src._R||src._Rc!==cx+','+cz){src._R=raio(src,cx,cz);src._Rc=cx+','+cz}
 const R=src._R,Rd=Math.max(.16,C.disco*R),k=(C.sat??4)/R,norm=1-Math.exp(-k*R),w=2*Math.PI/C.pregas,T=sinal*2*Math.PI*C.voltas;
 for(let i=0;i<n;i++){
  const x=p[3*i]-cx,z=p[3*i+2]-cz,r=Math.hypot(x,z),th=Math.atan2(z,x);
  const rho0=Rd*(1-Math.exp(-k*r))/norm,q=Math.min(1,rho0/Rd);
  const thp=th+sinal*2*Math.PI*(C.voltasPrega??0)*Math.pow(r/R,.75),s=((thp/w)%1+1)%1,sn=Math.sin(Math.PI*s),crista=Math.pow(Math.max(0,sn),C.perfil??.5);
  src._expo[i]=sn;
  const ombro=Math.sqrt(Math.max(0,1-q**C.borda)); // borda arredondada que desce até a mesa
  const cresce=Math.min(1,r/((C.nucleo??.18)*R)); // braços nascem do centro (redemoinho apertado)
  const rug=C.rugas*ruido(x*(C.freq??40),z*(C.freq??40));
  const lab=Math.min(1,src._dB[i]/C.labio),labio=Math.sqrt(lab*(2-lab)); // a borda do tecido desce redonda até a mesa
  const topo=labio*(C.base*Rd+C.braco*Rd*(1-C.sulco*(1-crista))*cresce)*(.25+.75*ombro)+rug;
  const phi=th+T*e*Math.pow(r/R,.75)+sinal*C.lean*(crista-.5)*e;
  const rl=(r+(rho0-r)*er)*(1+er*C.contorno*q*q*((C.lobo??1)*(crista-.5)+.4*ruido(th*3,1)));
  const X=cx+rl*Math.cos(phi),Z=cz+rl*Math.sin(phi);
  const t0=p[3*i+1],b0=p[3*(i+n)+1];
  out[3*i]=out[3*(i+n)]=X;out[3*i+2]=out[3*(i+n)+2]=Z;
  out[3*i+1]=t0+(Math.max(topo,ESPESSURA*.6)+ESPESSURA*.5+.006-t0)*er;
  out[3*(i+n)+1]=b0+(.006-b0)*er;
 }
 return out;
}

// Elásticos apertam o rolo: afundam o topo ao longo da faixa (sulco visível como na referência).
export function apertarFaixas(src,p,ties){if(!ties.length)return p;let q=p.slice(),n=src.n;for(let i=0;i<n;i++){let x=q[3*i],z=q[3*i+2],k=0;for(let t of ties){let dx=t.b[0]-t.a[0],dz=t.b[1]-t.a[1],L=dx*dx+dz*dz;if(L<1e-8)continue;let u=((x-t.a[0])*dx+(z-t.a[1])*dz)/L,d2=(x-t.a[0]-u*dx)**2+(z-t.a[1]-u*dz)**2;k=Math.max(k,Math.exp(-d2/.0012))}let h=q[3*i+1]-q[3*(i+n)+1];q[3*i+1]-=Math.min(.25*k*h,Math.max(0,h-ESPESSURA))}return q}

// Auditoria do enrolado: valores finitos, espessura preservada, nada abaixo da mesa.
// Auditoria local de espessura e mesa; não certifica colisões entre triângulos.
export function auditarEnrolado(src,p){if(!src||!Number.isSafeInteger(src.n)||src.n<1||!src.idx||!p||p.length!==6*src.n)return {ok:false,min:0,inv:1,cross:null,faces:0};let n=src.n,min=Infinity,bad=0;for(let i=0;i<n;i++){let t=Math.hypot(p[3*i]-p[3*(i+n)],p[3*i+1]-p[3*(i+n)+1],p[3*i+2]-p[3*(i+n)+2]);min=Math.min(min,t);if(Math.min(p[3*i+1],p[3*(i+n)+1])<.004-1e-7||!Number.isFinite(t)||!Number.isFinite(p[3*i])||!Number.isFinite(p[3*i+1])||!Number.isFinite(p[3*i+2]))bad++}return {ok:bad===0&&min>=ESPESSURA-1e-7,min,inv:bad,cross:null,faces:src.idx.length/3}}

// Elástico que abraça o rolo inteiro passando pelo centro (como as faixas radiais do jogo).
// V112: conserva todas as cristas amostradas e preenche lacunas pela maior borda.
export function perfilSuperiorFaixa(top,first,last){
 if(!top||!Number.isSafeInteger(first)||!Number.isSafeInteger(last)||first<0||last<first||last>=top.length||!Number.isFinite(top[first])||!Number.isFinite(top[last])||top[first]<0||top[last]<0)return [];
 const out=[];let prev=top[first],s=first;
 while(s<=last){if(Number.isFinite(top[s])&&top[s]>=0){prev=top[s];out.push(prev);s++;continue}
  let k=s;while(k<=last&&(!Number.isFinite(top[k])||top[k]<0))k++;
  const y=Math.max(prev,k<=last?top[k]:prev);while(s<k){out.push(y);s++}
 }
 return out;
}

// V114: a folga deve considerar o raio do tubo, não apenas seu eixo.
export const RAIO_FIO_TIE=.011;
export const FOLGA_FIO_TIE=.004;
export function caminhoFaixa(src,p,a,b,level=0){
 if(!src?.idx||!p||p.length%3||src.idx.length%3||!a||!b||a.length!==2||b.length!==2||![...a,...b,level].every(Number.isFinite)||level<0)return null;
 let dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz);if(!Number.isFinite(len)||len<.035)return null;dx/=len;dz/=len;
 const ox=a[0]/2+b[0]/2,oz=a[1]/2+b[1]/2,n=src.n,step=.008,M=400,top=new Float64Array(2*M+1).fill(-1),bottom=new Float64Array(2*M+1).fill(Infinity);
 // Recusa malha corrompida antes de interpolar; a faixa só usa índices válidos.
 for(const j of src.idx)if(!Number.isSafeInteger(j)||j<0||j>=p.length/3)return null;
 for(const v of p)if(!Number.isFinite(v))return null;
 for(let i=0;i<src.idx.length;i+=3){let ids=[src.idx[i],src.idx[i+1],src.idx[i+2]]; // frente e verso: no rolo o topo pode ser o verso
  let t=ids.map(j=>{let x=p[3*j]-ox,z=p[3*j+2]-oz;return {u:x*dx+z*dz,v:-x*dz+z*dx,y:p[3*j+1]}}),hits=[];
  for(let j=0;j<3;j++){let q=t[j],r=t[(j+1)%3];if(q.v===0)hits.push(q);if(q.v*r.v<0){let k=q.v/(q.v-r.v);hits.push({u:q.u+(r.u-q.u)*k,y:q.y+(r.y-q.y)*k})}}
  if(hits.length<2)continue;hits.sort((x,y)=>x.u-y.u);
  // Uma face coplanar pode ter a crista ou o vale no vértice intermediário.
  // Amostrar todas as suas arestas, inclusive a que liga os extremos, conserva ambos.
  const segmentos=hits.length===3?[[hits[0],hits[1]],[hits[1],hits[2]],[hits[0],hits[2]]]:[[hits[0],hits.at(-1)]];
  for(const [l,r] of segmentos){
   if(![l.u,r.u,l.y,r.y].every(Number.isFinite))continue;
   // V115: um extremo entre amostras influencia os dois nós vizinhos.
   // Assim o segmento interpolado entre eles não perde a crista nem o vale.
   for(const q of [l,r])for(const s of [Math.floor(q.u/step),Math.ceil(q.u/step)]){if(s<-M||s>M)continue;const j=s+M;top[j]=Math.max(top[j],q.y);bottom[j]=Math.min(bottom[j],q.y)}
   for(let s=Math.max(-M,Math.ceil(l.u/step));s<=Math.min(M,Math.floor(r.u/step));s++){let k=r.u>l.u?(s*step-l.u)/(r.u-l.u):0,y=l.y+(r.y-l.y)*k;if(y>top[s+M])top[s+M]=y;if(y<bottom[s+M])bottom[s+M]=y;if(r.u===l.u){if(r.y>top[s+M])top[s+M]=r.y;if(r.y<bottom[s+M])bottom[s+M]=r.y}}
  }
 }
 let first=-1,last=-1;for(let s=0;s<=2*M;s++)if(top[s]>=0){if(first<0)first=s;last=s}
 if(first<0||last-first<5)return null;
 const margin=RAIO_FIO_TIE+FOLGA_FIO_TIE+Math.min(level,16)*.002,P=s=>[ox+(s-M)*step*dx,0,oz+(s-M)*step*dz];
 const perfil=perfilSuperiorFaixa(top,first,last),up=[];
 if(!perfil.length)return null;
 // Não elimina amostras ímpares: uma crista estreita pode existir apenas nelas.
 for(let s=first;s<=last;s++){let q=P(s);q[1]=perfil[s-first]+margin;up.push(q)}
 // suaviza picos isolados (o elástico estica por cima das cristas)
 for(let it=0;it<2;it++)for(let j=1;j<up.length-1;j++)up[j][1]=Math.max(up[j][1],(up[j-1][1]+up[j+1][1])/2);
 // A volta inferior acompanha a menor altura observada, sem cruzar a face inferior.
 let menor=Infinity;for(let s=first;s<=last;s++)menor=Math.min(menor,bottom[s]);
 // A lateral do tubo precisa da mesma folga que o topo, mesmo no último nível.
 const afastamento=Math.max(2,Math.ceil(margin/step));
 const L=P(first-afastamento),Rr=P(last+afastamento),base=Math.min(.006,menor-margin);L[1]=Rr[1]=base;
 let path=[[L[0],up[0][1],L[2]],...up,[Rr[0],up.at(-1)[1],Rr[2]],Rr,L,[L[0],up[0][1],L[2]]];
 return {path,a,b,level,topCount:up.length+2,span:(last-first)*step,folgaInferior:menor-base,raio:RAIO_FIO_TIE,folgaAmostral:margin-RAIO_FIO_TIE,folgaLateralAmostral:afastamento*step-RAIO_FIO_TIE};
}

// Linha da amarração passa a cruzar o centro do rolo quando o risco passa perto dele.
export function encaixarNoCentro(a,b,center,tol=.2){let dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);if(L<1e-6)return [a,b];dx/=L;dz/=L;let vx=center[0]-a[0],vz=center[1]-a[1],t=vx*dx+vz*dz,px=a[0]+t*dx-center[0],pz=a[1]+t*dz-center[1];if(Math.hypot(px,pz)>tol)return [a,b];let h=Math.max(L/2,.5);return [[center[0]-dx*h,center[1]-dz*h],[center[0]+dx*h,center[1]+dz*h]]}

// Tinta atravessa as camadas empilhadas sob a gota (como o corante encharca o rolo).
// V106: grade XZ da pose atual; preserva a ordem original dos vértices.
export function criarGradeTinta(p,cel=.085){
 if(!p||p.length%3||!Number.isFinite(cel)||cel<=0)throw Error('Grade de tinta inválida');
 const bins=new Map(),key=(x,z)=>x+':'+z,validos=[];
 let minX=Infinity,maxX=-Infinity,minZ=Infinity,maxZ=-Infinity,insegura=false;
 for(let j=0;j<p.length/3;j++){const px=p[3*j],pz=p[3*j+2];if(!Number.isFinite(px)||!Number.isFinite(pz))continue;validos.push(j);const x=Math.floor(px/cel),z=Math.floor(pz/cel);if(!Number.isSafeInteger(x)||!Number.isSafeInteger(z)){insegura=true;continue}minX=Math.min(minX,x);maxX=Math.max(maxX,x);minZ=Math.min(minZ,z);maxZ=Math.max(maxZ,z);const k=key(x,z);let b=bins.get(k);if(!b)bins.set(k,b=[]);b.push(j)}
 return {p,buscar(x,z,r){if(![x,z,r].every(Number.isFinite)||r<=0||!validos.length)return [];
 if(insegura)return validos.slice();
 const a=[],x0=Math.max(minX,Math.floor((x-r)/cel)),x1=Math.min(maxX,Math.floor((x+r)/cel)),z0=Math.max(minZ,Math.floor((z-r)/cel)),z1=Math.min(maxZ,Math.floor((z+r)/cel));
 if(x0>x1||z0>z1)return [];
 // Para raios extremos ou uma grade esparsa, percorrer os vértices é mais barato.
 if((x1-x0+1)*(z1-z0+1)>Math.max(64,bins.size*2))return validos.slice();
 for(let i=x0;i<=x1;i++)for(let k=z0;k<=z1;k++){const b=bins.get(key(i,k));if(b)for(const j of b)a.push(j)}return a.sort((a,b)=>a-b)}};
}
export function tingirCamadas(src,p,x,z,raioMundo=.085,grade=null){let res=[],r2=raioMundo*raioMundo,N=2*src.n,ymax=0;const candidatos=grade?.p===p?grade.buscar(x,z,raioMundo):null;for(let i=0;i<(candidatos?candidatos.length:N);i++){const j=candidatos?candidatos[i]:i;let d=(p[3*j]-x)**2+(p[3*j+2]-z)**2;if(d<r2){res.push({j,d,y:p[3*j+1]});ymax=Math.max(ymax,p[3*j+1])}}// vales das pregas ficam escondidos: recebem pouca tinta e viram os raios brancos do resultado
 const ex=j=>src._expo?Math.pow(src._expo[j%src.n],.9):1;
 return res.map(o=>({u:src.uv[2*o.j],v:src.uv[2*o.j+1],forca:(1-o.d/r2)*(.55+.45*o.y/Math.max(ymax,1e-6))*(.12+.88*ex(o.j))}))}

// V109: setores e raios dependem da pose e dos fios, não da gota.
export function criarSetoresTinta(pos,uv,center,ties){
 const cx=center[0],cz=center[1],ang=(a,b)=>Math.atan2(b,a);
 let lin=ties.map(t=>((ang(t.b[0]-t.a[0],t.b[1]-t.a[1])%Math.PI)+Math.PI)%Math.PI);if(!lin.length)lin=[0,Math.PI/3,2*Math.PI/3];
 const bordas=[...lin,...lin.map(a=>a+Math.PI)].sort((a,b)=>a-b),fat=a=>{a=((a%(2*Math.PI))+2*Math.PI)%(2*Math.PI);let k=0;while(k<bordas.length&&bordas[k]<=a)k++;return k%bordas.length};
 const setores=Array.from({length:bordas.length},()=>[]);
 for(let j=0;j<pos.length/3;j++){const px=pos[3*j]-cx,pz=pos[3*j+2]-cz;setores[fat(ang(px,pz))].push({j,r:Math.hypot(px,pz)})}
 return {pos,buscar(x,z){const fd=fat(ang(x-cx,z-cz)),rd=Math.hypot(x-cx,z-cz),res=[];for(const o of setores[fd]){const dr=Math.abs(o.r-rd);if(dr>.16)continue;res.push({u:uv[2*o.j],v:uv[2*o.j+1],forca:Math.max(.25,1-dr/.16)})}return res},quantidade(x,z){return setores[fat(ang(x-cx,z-cz))].length}};
}

// Pinta uma camada sem escurecer por repetição (multiplicar várias vezes a mesma cor vira preto).
export function pingoCamada(ctx,u,v,color,r,alpha){let x=u*ctx.canvas.width,y=(1-v)*ctx.canvas.height,rad=r*ctx.canvas.width,g=ctx.createRadialGradient(x,y,0,x,y,rad);g.addColorStop(0,color);g.addColorStop(.5,color);g.addColorStop(1,color+'00');ctx.save();ctx.beginPath();ctx.rect(u<.5?0:ctx.canvas.width/2,0,ctx.canvas.width/2,ctx.canvas.height);ctx.clip();ctx.globalAlpha=alpha;ctx.fillStyle=g;ctx.fillRect(x-rad,y-rad,2*rad,2*rad);ctx.restore()}

// "Enroladinho" (como massa de rocambole): a peça é franzida para o meio no sentido da largura e
// enrolada da barra para a gola em espiral de Arquimedes com camada de malha GROSSA (cada volta soma CAMADA).
export const CAMADA=.05;
// V88: os ângulos de arco dependem da malha original e do sentido, não do quadro.
const cacheRolo=new WeakMap();
export function enrolarRolo(src,fold,sinal=1){
 const f=clamp(fold,0,1),e=f*f*(3-2*f),n=src.n,p=src.p,out=new Array(p.length);
 if(f===0)return p.slice();
 if(!src._ext){let a=Infinity,b=-Infinity,c=Infinity,d=-Infinity;for(let i=0;i<n;i++){a=Math.min(a,p[3*i+2]);b=Math.max(b,p[3*i+2]);c=Math.min(c,p[3*i]);d=Math.max(d,p[3*i])}src._ext=[a,b,c,d]}
 if(!src._expo)src._expo=new Float32Array(n);
 const [z0,z1]=sinal>0?[src._ext[1],src._ext[0]]:[src._ext[0],src._ext[1]],dir=Math.sign(z1-z0)||1,D=e*Math.abs(z1-z0);
 // Raio cresce por volta; folga inclui a espessura e a ondulação residual.
 // Comprimento de arco exato (não aproximação por r*dtheta). A tangente
 // externa é horizontal e encontra o tecido ainda aberto sem salto.
 let cache=cacheRolo.get(src);if(!cache||cache.p!==p||cache.n!==n){let thick=ESPESSURA;for(let i=0;i<n;i++)thick=Math.max(thick,Math.abs(p[3*i+1]-p[3*(i+n)+1]));cache={p,n,thick,angulos:new Map()};cacheRolo.set(src,cache)}
 const thick=cache.thick;
 // Folga radial entre voltas, sem ondulações independentes no interior do rolo.
 const pitch=Math.max(CAMADA,thick+.035),a=pitch/(2*Math.PI),r0=Math.max(.085,thick*2.5);
 const F=r=>(r*Math.hypot(r,a)+a*a*Math.asinh(r/a))/(2*a),F0=F(r0);
 const th=s=>{let t=(Math.sqrt(r0*r0+2*a*Math.max(0,s))-r0)/a;for(let k=0;k<5;k++){let r=r0+a*t;t=Math.max(0,t-(F(r)-F0-s)/Math.hypot(r,a))}return t};
 let angulos=cache.angulos.get(dir);if(!angulos){angulos=new Float64Array(n);for(let i=0;i<n;i++)angulos[i]=th(Math.abs(p[3*i+2]-z0));cache.angulos.set(dir,angulos)}
 const td=th(D),rd=r0+a*td,ad=-Math.atan2(rd,a),zd=rd*Math.cos(ad),yd=rd*Math.sin(ad);
 let floor=Infinity;
 for(let i=0;i<n;i++){
  const x=p[3*i],s=Math.abs(p[3*i+2]-z0),t0=p[3*i+1],b0=p[3*(i+n)+1],mid=(t0+b0)/2,hh=Math.max(Math.abs(t0-b0),ESPESSURA)/2;
  const midPlano=.10+(mid-.10)*(1-e);
  let Y=midPlano,Z=p[3*i+2],ny=1,nz=0;
  if(s<D){const t=angulos[i],r=r0+a*t,al=t-td+ad,cs=Math.cos(al),sn=Math.sin(al),speed=Math.hypot(r,a);
   Y=midPlano+r*sn-yd;Z=z0+dir*(D+r*cs-zd);
   ny=(a*cs-r*sn)/speed;nz=-dir*(a*sn+r*cs)/speed;
  }
  Z-=dir*D/2;
  out[3*i]=out[3*(i+n)]=x;out[3*i+1]=Y+ny*hh;out[3*i+2]=Z+nz*hh;
  out[3*(i+n)+1]=Y-ny*hh;out[3*(i+n)+2]=Z-nz*hh;
  floor=Math.min(floor,out[3*i+1],out[3*(i+n)+1]);src._expo[i]=1;
 }
 // Se necessário, desloca toda a peça, nunca apenas uma face.
 if(floor<.004)for(let i=1;i<out.length;i+=3)out[i]+=.004-floor;
 return out;
}

// Sombra de dobra (oclusão aproximada): vales das pregas escurecem, como na referência. Devolve RGB por vértice.
export function sombraDobras(src,fold,out){const n=src.n,e=Math.min(1,Math.max(0,fold));out=out||new Float32Array(2*n*3);for(let i=0;i<2*n;i++){let ex=src._expo?src._expo[i%n]:1,v=1-e*(.42*(1-Math.pow(Math.max(0,ex),.45)));out[3*i]=out[3*i+1]=out[3*i+2]=v}return out}

// ---------- V43: dobra copiada quadro a quadro do jogo de referência (7 quadros do douglas, 09/12) ----------
// Observado nos quadros: (1) o garfo gira o CENTRO mais que a borda → vincos em catavento que curvam;
// (2) a peça inteira encolhe para o centro mas MANTÉM o contorno da roupa (mangas/barra viram abas),
// por isso o rolo final é irregular/quadrado e não um disco; (3) o tecido que sobra quando o raio
// encolhe vira gomos roliços largos separados por sulcos estreitos; (4) a malha é grossa (laje espessa).
export const CFG_V43={vinco:.12,pregas:7,voltas:1.5,centro:.65,encolhe:.25,satura:1,gomo:.9,altMax:.22,perfil:.6,curva:.2,laje:3.5,rugas:.02,freq:16,labio:.06};
export function enrolarEspiralV43(src,center,fold,sinal=1,cfg={}){
 const C={...CFG_V43,...cfg},f=clamp(fold,0,1),e=f*f*(3-2*f),er=1-Math.pow(1-f,1.8),n=src.n,p=src.p,out=new Array(p.length);
 if(!src._expo)src._expo=new Float32Array(n);if(!src._dB)src._dB=distBorda(src);
 const cx=center[0],cz=center[1];if(!src._R||src._Rc!==cx+','+cz){src._R=raio(src,cx,cz);src._Rc=cx+','+cz}
 const R=src._R,T=sinal*2*Math.PI*C.voltas,P=C.pregas;
 for(let i=0;i<n;i++){
  const x=p[3*i]-cx,z=p[3*i+2]-cz,r=Math.hypot(x,z),th=Math.atan2(z,x),u=r/R;
  const giro=T*er*(1-C.centro*Math.pow(u,.6));                        // centro gira mais
  const rl=r*(1-C.encolhe*er)/(1+C.satura*Math.pow(e,1.5)*u*u); // pontas longe (mangas/barra) entram mais → contorno arredonda no fim                    // encolhe mantendo o contorno
  const sobra=Math.max(0,r-rl);                                      // tecido que sobra → gomos
  const fase=(th+giro+sinal*C.curva*2*Math.PI*u*e)*P/(2*Math.PI),s=((fase%1)+1)%1,sn=Math.sin(Math.PI*s);
  const crista=Math.pow(sn,C.perfil);src._expo[i]=sn;               // gomo largo, sulco estreito
  const lab=Math.min(1,src._dB[i]/C.labio),labio=Math.sqrt(lab*(2-lab));
  const alt=Math.min(C.altMax,C.gomo*Math.PI*sobra/P+C.vinco*Math.sin(Math.PI*Math.min(1,f*1.6))*Math.sqrt(u)*R)*crista*labio; // vincos do giro aparecem cedo
  const rug=C.rugas*e*(1-u)*Math.sin(x*C.freq+z*C.freq*.47)*Math.sin(z*C.freq*.9-x*C.freq*.41);
  const ang=th+giro,X=cx+rl*Math.cos(ang),Z=cz+rl*Math.sin(ang);
  const laje=ESPESSURA*(1.15+(C.laje-1.15)*er*labio);                      // malha grossa; na borda do pano desce arredondada (sem parede de bolo)                            // malha grossa: laje espessa
  const t0=p[3*i+1],b0=p[3*(i+n)+1];
  out[3*i]=out[3*(i+n)]=X;out[3*i+2]=out[3*(i+n)+2]=Z;
  const yb=.006+Math.max(0,alt*.55+rug);                              // verso acompanha o gomo (é dobra, não bloco)
  out[3*i+1]=t0+(yb+laje+alt*.45-t0)*er;
  out[3*(i+n)+1]=b0+(yb-b0)*er;                            // o verso acompanha o gomo (é uma dobra, não um bloco)
 }
 return out;
}

// Sombra V43: só o fundo do sulco escurece (linha fina), como nos quadros do jogo.
export function sombraV43(src,fold,out){const n=src.n,e=Math.min(1,Math.max(0,fold));out=out||new Float32Array(2*n*3);for(let i=0;i<2*n;i++){const ex=src._expo?src._expo[i%n]:1,v=1-.6*Math.min(1,e*2.5)*Math.pow(1-Math.max(0,ex),5);out[3*i]=out[3*i+1]=out[3*i+2]=v}return out}

// V87: cortes transversais amostrados; não certifica CCD nem contatos tangentes.
export function prontoParaAmarrar({pedido,real,seguro,limite=1}){
 return seguro===true&&[pedido,real,limite].every(Number.isFinite)&&limite>0&&pedido>=limite*.9&&real>=pedido-1e-6;
}
export function auditarCortesRolo(src,p,{cortes=7}={}){
 if(!src?.p||!src?.idx||!p||typeof src.idx.some!=='function'||!Number.isInteger(cortes)||cortes<1||cortes>32||p.length%3!==0||p.length!==src.p.length||src.idx.length%3!==0||src.idx.some(i=>!Number.isInteger(i)||i<0||i>=p.length/3))return {ok:false,cruzamentos:0,cortes:0,segmentos:0};
 let min=Infinity,max=-Infinity;
 for(let i=0;i<p.length;i+=3){if(!Number.isFinite(p[i])||!Number.isFinite(p[i+1])||!Number.isFinite(p[i+2]))return {ok:false,cruzamentos:0,cortes:0};min=Math.min(min,p[i]);max=Math.max(max,p[i])}
 if(!(max>min))return {ok:false,cruzamentos:0,cortes:0};
 let cruzamentos=0,segmentos=0;
 const orient=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
 for(let k=0;k<cortes;k++){
  const x=min+(max-min)*(k+.517)/cortes,ss=[];
  for(let i=0;i<src.idx.length;i+=3){
   const hit=[];
   for(let j=0;j<3;j++){
    const a=3*src.idx[i+j],b=3*src.idx[i+(j+1)%3];
    if((p[a]<x)===(p[b]<x))continue;
    const u=(x-p[a])/(p[b]-p[a]);hit.push([p[a+1]+u*(p[b+1]-p[a+1]),p[a+2]+u*(p[b+2]-p[a+2])]);
   }
   if(hit.length===2)ss.push({a:hit[0],b:hit[1],lo:Math.min(hit[0][0],hit[1][0]),hi:Math.max(hit[0][0],hit[1][0]),zl:Math.min(hit[0][1],hit[1][1]),zh:Math.max(hit[0][1],hit[1][1])});
  }
  segmentos+=ss.length;ss.sort((a,b)=>a.lo-b.lo);
  for(let i=0;i<ss.length;i++)for(let j=i+1;j<ss.length&&ss[j].lo<=ss[i].hi;j++){
   const u=ss[i],v=ss[j];if(u.zh<v.zl||v.zh<u.zl)continue;
   const a=orient(u.a,u.b,v.a),b=orient(u.a,u.b,v.b),c=orient(v.a,v.b,u.a),d=orient(v.a,v.b,u.b);
   if(a*b<0&&c*d<0&&Math.min(Math.abs(a),Math.abs(b),Math.abs(c),Math.abs(d))>1e-10)cruzamentos++;
  }
 }
 return {ok:cruzamentos===0&&segmentos>0,cruzamentos,cortes,segmentos};
}

// V90: auditoria de interseção geométrica da malha renderizada, não apenas dos vértices.
// Verifica cruzamento oblíquo e sobreposição coplanar com área positiva. Contato
// de borda e triângulos unidos por aresta não são tratados como autocolisão.
// Não é CCD nem teste de distância mínima; orçamento esgotado não significa aprovação.
export function auditarTriangulos(src,p,{maxPares=1000000,eps=1e-7}={}){
 const idx=src.idx,fail=(status,pares=0,par=null)=>({ok:status==='livre',status,pares,par});
 if(!idx||!p||p.length%3||idx.length%3||!Number.isSafeInteger(maxPares)||maxPares<1||!(eps>0&&Number.isFinite(eps)))return fail('invalida');
 if(p.some(v=>!Number.isFinite(v))||idx.some(i=>!Number.isInteger(i)||i<0||i>=p.length/3))return fail('invalida');
 const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cr=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const tris=[];for(let i=0;i<idx.length;i+=3){let ids=[idx[i],idx[i+1],idx[i+2]],v=ids.map(j=>[p[3*j],p[3*j+1],p[3*j+2]]),n=cr(sub(v[1],v[0]),sub(v[2],v[0])),L=Math.hypot(...n);
  if(L<=eps*eps)continue; n=n.map(x=>x/L);
  tris.push({id:i/3,ids,v,n,lo:[0,1,2].map(k=>Math.min(v[0][k],v[1][k],v[2][k])),hi:[0,1,2].map(k=>Math.max(v[0][k],v[1][k],v[2][k]))});
 }
 if(!tris.length)return fail('invalida');
 // Hierarquia de caixas em três dimensões. A malha densa não precisa
 // comparar todas as faces que coincidem em apenas um eixo.
 const overlap=(A,B)=>!(A.hi[0]<B.lo[0]-eps||B.hi[0]<A.lo[0]-eps||A.hi[1]<B.lo[1]-eps||B.hi[1]<A.lo[1]-eps||A.hi[2]<B.lo[2]-eps||B.hi[2]<A.lo[2]-eps);
 function build(T){let lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];for(const t of T)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],t.lo[k]);hi[k]=Math.max(hi[k],t.hi[k]);}
  let node={lo,hi,count:T.length};if(T.length<=8){node.T=T;return node;}let k=0;for(let j=1;j<3;j++)if(hi[j]-lo[j]>hi[k]-lo[k])k=j;
  T.sort((a,b)=>a.lo[k]+a.hi[k]-b.lo[k]-b.hi[k]);let mid=T.length>>1;node.a=build(T.slice(0,mid));node.b=build(T.slice(mid));return node;}
 let pares=0,visitas=0;
 // Duas faces que cortam os respectivos planos geram dois segmentos
 // sobre a mesma reta. A intersecção é o comprimento comum, inclusive
 // quando as extremidades dos segmentos caem exatamente em arestas.
 const edgeCross=(A,B,ds)=>{for(let i=0;i<3;i++){let j=(i+1)%3,d=ds[i],q=ds[j];if(!((d>eps&&q<-eps)||(d<-eps&&q>eps)))continue;
  let a=A.v[i],b=A.v[j],u=d/(d-q),x=a.map((v,k)=>v+(b[k]-v)*u),inside=true;
  for(let k=0;k<3;k++){let z=B.v[k],edge=sub(B.v[(k+1)%3],z),len=Math.hypot(...edge);if(dot(cr(edge,sub(x,z)),B.n)<=eps*len){inside=false;break}}
  if(inside)return true;}return false};
 const intervalo=(T,ds,axis)=>{
  let v=[];for(let i=0;i<3;i++){let j=(i+1)%3,d=ds[i],q=ds[j];
   if(Math.abs(d)<=eps)v.push(dot(T.v[i],axis));
   if((d>eps&&q<-eps)||(d<-eps&&q>eps)){let u=d/(d-q),a=T.v[i],b=T.v[j];v.push(dot(a.map((x,k)=>x+(b[k]-x)*u),axis));}
  }return v.length>=2?[Math.min(...v),Math.max(...v)]:null;
 };
 const obliqua=(A,B,da,db)=>{
  const straddle=d=>d.some(x=>x>eps)&&d.some(x=>x<-eps);
  if(!straddle(da)||!straddle(db))return false; // contato pela borda, não penetração bilateral
  let axis=cr(A.n,B.n),L=Math.hypot(...axis);if(L<1e-12)return false;
  axis=axis.map(x=>x/L);
  let a=intervalo(A,da,axis),b=intervalo(B,db,axis);
  return !!a&&!!b&&Math.min(a[1],b[1])-Math.max(a[0],b[0])>eps;
 };
 const coplanar=(A,B)=>{let k=0;for(let j=1;j<3;j++)if(Math.abs(A.n[j])>Math.abs(A.n[k]))k=j;let x=(k+1)%3,y=(k+2)%3;
  for(const T of [A,B])for(let i=0;i<3;i++){let a=T.v[i],b=T.v[(i+1)%3],dx=b[x]-a[x],dy=b[y]-a[y],l=Math.hypot(dx,dy);if(l<=eps)continue;let u=-dy/l,v=dx/l;
   let pa=A.v.map(q=>q[x]*u+q[y]*v),pb=B.v.map(q=>q[x]*u+q[y]*v);
   if(Math.min(Math.max(...pa),Math.max(...pb))-Math.max(Math.min(...pa),Math.min(...pb))<=eps)return false;}
  return true;};
 function pair(A,B){
  if(!overlap(A,B))return null;
  if(++pares>maxPares)return fail('limite',maxPares);
  let shared=A.ids.filter(v=>B.ids.includes(v)).length;if(shared===3)return fail('colisao',pares,[A.id,B.id]);
  let da=A.v.map(v=>dot(sub(v,B.v[0]),B.n)),db=B.v.map(v=>dot(sub(v,A.v[0]),A.n));
  if(da.every(d=>d>eps)||da.every(d=>d<-eps)||db.every(d=>d>eps)||db.every(d=>d<-eps))return null;
  let same=da.every(d=>Math.abs(d)<=eps)&&db.every(d=>Math.abs(d)<=eps);
  // Vizinhos coplanares também podem sobrepor se uma face inverter.
  if(same?coplanar(A,B):shared<2&&(obliqua(A,B,da,db)||edgeCross(A,B,da)||edgeCross(B,A,db)))return fail('colisao',pares,[A.id,B.id]);
  return null;
 }
 function walk(A,B){
  if(++visitas>maxPares*16)return fail('limite',pares);
  if(!overlap(A,B))return null;
  if(A===B){if(A.T){for(let i=0;i<A.T.length;i++)for(let j=i+1;j<A.T.length;j++){let r=pair(A.T[i],A.T[j]);if(r)return r;}return null;}
   return walk(A.a,A.a)||walk(A.a,A.b)||walk(A.b,A.b);}
  if(A.T&&B.T){for(const x of A.T)for(const y of B.T){let r=pair(x,y);if(r)return r;}return null;}
  if(!A.T&&(B.T||A.count>=B.count))return walk(A.a,B)||walk(A.b,B);
  return walk(A,B.a)||walk(A,B.b);
 }
 const root=build(tris),result=walk(root,root);if(result)return result;
 return fail('livre',pares);
}
