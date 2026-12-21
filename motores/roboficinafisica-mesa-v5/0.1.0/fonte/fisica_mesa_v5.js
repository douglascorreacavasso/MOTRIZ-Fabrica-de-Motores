// Física básica de mesa (mm): discos de segurança, contato contínuo e limites.
// Não é motor de juntas, malhas ou simulação eletromecânica da bancada AVR.
const fin=(...a)=>a.every(Number.isFinite);
export function raioRobo(r){
 const d=r?.envelope||r?.medidas||{},l=Number(d.l),p=Number(d.p);
 if(!fin(l,p)||l<=0||p<=0)return 40;
 return Math.min(1000,Math.hypot(l,p)/2+3);
}
export function limitesMesa(mesa,r){
 if(!mesa||!fin(mesa.l,mesa.p,r)||r<0||mesa.l<=2*r||mesa.p<=2*r)return null;
 return {x:mesa.l/2-r,z:mesa.p/2-r};
}
export function posicaoLivre(p,r,mesa,obstaculos=[]){
 const lim=limitesMesa(mesa,r);if(!lim||!fin(p.x,p.z)||Math.abs(p.x)>lim.x||Math.abs(p.z)>lim.z)return false;
 return !obstaculos.some(o=>fin(o.x,o.z,o.r)&&o.r>=0&&Math.hypot(p.x-o.x,p.z-o.z)<r+o.r-1e-7);
}
// Primeiro contato ao longo do segmento, não somente na posição final.
export function limitarMovimento(inicio,fim,r,mesa,obstaculos=[]){
 if(!inicio||!fim||!fin(inicio.x,inicio.z,fim.x,fim.z,r)||r<0)return {ok:false,motivo:'entrada',x:inicio?.x,z:inicio?.z,t:0};
 const lim=limitesMesa(mesa,r);if(!lim)return {ok:false,motivo:'borda',x:inicio.x,z:inicio.z,t:0};
 const dx=fim.x-inicio.x,dz=fim.z-inicio.z;
 const len2=dx*dx+dz*dz;let t=1,motivo=null;
 if(!Number.isFinite(len2))return {ok:false,motivo:'entrada',x:inicio.x,z:inicio.z,t:0};
 // Se colocado fora da mesa por estado legado/arrasto, apenas permite corrigir.
 if(Math.abs(inicio.x)>lim.x||Math.abs(inicio.z)>lim.z){
  const dist=p=>Math.hypot(Math.max(0,Math.abs(p.x)-lim.x),Math.max(0,Math.abs(p.z)-lim.z));
  if(dist(fim)>=dist(inicio))return {ok:false,motivo:'borda',x:inicio.x,z:inicio.z,t:0};
  // Não retorna antes de checar obstáculos.
 }else{
  for(const [a,d,limite] of [[inicio.x,dx,lim.x],[inicio.z,dz,lim.z]])if(d!==0){const b=d>0?limite:-limite,q=(b-a)/d;if(q>=0&&q<t){t=q;motivo='borda';}}
 }
 if(len2>0)for(const o of obstaculos){
  if(!o||!fin(o.x,o.z,o.r)||o.r<0)continue;
  const ox=inicio.x-o.x,oz=inicio.z-o.z,rr=r+o.r,c=ox*ox+oz*oz-rr*rr,b=ox*dx+oz*dz;
  if(c<0){if(b<0&&t>0){t=0;motivo=o.id||'obstáculo';}continue;} // pode sair de sobreposição, nunca aprofundar
  if(b>=0)continue;
  const disc=b*b-len2*c;if(disc<0)continue;
  const q=(-b-Math.sqrt(disc))/len2;
  if(q>=0&&q<t){t=q;motivo=o.id||'obstáculo';}
 }
 if(motivo!==null&&t<1)t=Math.max(0,t-1e-5/Math.max(1,Math.sqrt(len2)));
 return {ok:motivo===null,motivo,x:inicio.x+dx*t,z:inicio.z+dz*t,t};
}
export function encontrarLugar(preferido,r,mesa,obs){
 const lim=limitesMesa(mesa,r);if(!lim)return null;
 const clamp=(x,l)=>Math.max(-l,Math.min(l,x));
 const p={x:clamp(preferido.x,lim.x),z:clamp(preferido.z,lim.z)};
 if(posicaoLivre(p,r,mesa,obs))return p;
 const passo=Math.max(10,r/2);
 for(let k=1;k<=Math.ceil(Math.hypot(mesa.l,mesa.p)/passo);k++)for(let i=0;i<16;i++){
  const a=i*Math.PI/8,q={x:clamp(p.x+Math.cos(a)*k*passo,lim.x),z:clamp(p.z+Math.sin(a)*k*passo,lim.z)};
  if(posicaoLivre(q,r,mesa,obs))return q;
 }
 return null;
}
// Modelo de atrito simples com amortecimento exponencial e restituição na borda.
export function passoBola(b,dt,mesa,{raio=20,atrito=.35,restituicao=.6}={}){
 if(!fin(b.x,b.z,b.vx,b.vz,dt,raio,atrito,restituicao)||dt<0||raio<0||atrito<0||atrito>1||restituicao<0||restituicao>1)throw Error('Bola inválida');
 const lim=limitesMesa(mesa,raio);if(!lim)throw Error('Mesa inválida');
 dt=Math.min(.1,dt);const d=Math.pow(atrito,dt);
 let x=b.x+b.vx*dt,z=b.z+b.vz*dt,vx=b.vx*d,vz=b.vz*d;
 if(Math.abs(x)>lim.x){x=Math.sign(x)*lim.x;if(vx*Math.sign(x)>0)vx*=-restituicao;}
 if(Math.abs(z)>lim.z){z=Math.sign(z)*lim.z;if(vz*Math.sign(z)>0)vz*=-restituicao;}
 return {x,z,vx,vz};
}
