'use strict';
function trackCore(){
 const TAU=2*Math.PI,finite=Number.isFinite;
 function assert(ok,msg){if(!ok)throw Error(msg)}
 function params(p,segments=24){
  assert(p?.k==='rbox'&&p.n==='esteira'&&p.p?.length===3&&p.s?.length===3&&[...p.p,...p.s].every(finite),'Esteira inválida');
  const [w,r,l]=p.s;assert(w>0&&r>0&&l>r&&Number.isInteger(segments)&&segments>=12&&segments<=128,'Dimensão/resolução inválida');
  const t=r*.14,inner=r-t,straight=l-r,clearance=r*.018;
  return {center:p.p.slice(),halfWidth:w,outerRadius:r,innerRadius:inner,straight,thickness:t,clearance,segments,length:4*straight+TAU*(r-t/2)};
 }
 // Closed racetrack cross section, oriented in Y/Z, extruded along X.
 function ring(q){
  const v=[],f=[],n=2*(q.segments+1),[x,y,z]=q.center;
  for(let side of [-1,1])for(let radius of [q.outerRadius,q.innerRadius])for(let end of [1,-1])for(let i=0;i<=q.segments;i++){
   const a=(end===1?0:Math.PI)+i*Math.PI/q.segments;
   v.push([x+side*q.halfWidth,y+radius*Math.cos(a),z+end*q.straight+radius*Math.sin(a)]);
  }
  const quad=(a,b,c,d)=>f.push([a,b,c],[a,c,d]);
  for(let i=0;i<n;i++){let j=(i+1)%n;quad(i,j,2*n+j,2*n+i);quad(n+i,3*n+i,3*n+j,n+j);quad(i,n+i,n+j,j);quad(2*n+i,2*n+j,3*n+j,3*n+i)}
  let volume=0;for(const [a,b,c] of f){const A=v[a],B=v[b],C=v[c];volume+=(A[0]*(B[1]*C[2]-B[2]*C[1])+A[1]*(B[2]*C[0]-B[0]*C[2])+A[2]*(B[0]*C[1]-B[1]*C[0]))/6}
  if(volume<0){for(const a of f)[a[1],a[2]]=[a[2],a[1]];volume=-volume}
  return {v,f,volume};
 }
 function sectionDistance(q,y,z){return Math.hypot(y-q.center[1],Math.max(0,Math.abs(z-q.center[2])-q.straight))}
 function rollers(q){
  const a=[];for(let i=0;i<5;i++){let z=-q.straight+q.straight*i/2;
   const end=i===0||i===4,driveRadius=q.innerRadius-q.clearance,spacing=q.straight/2;
   // End wheels approach the curved belt; smaller idlers support the lower run.
   const radius=end?driveRadius:Math.min(driveRadius,spacing/2-q.clearance,spacing-driveRadius-2*q.clearance);
   assert(radius>0,'Sem espaço para roletes');
   const y=end?q.center[1]:q.center[1]-q.innerRadius+radius+q.clearance;
   a.push({k:'cyl',p:[q.center[0],y,q.center[2]+z],s:[radius,q.halfWidth*.82],rot:[0,0,90],r:radius*.04,c:'#aab1c0',n:end?'roda de extremidade '+(i+1):'rolete de apoio '+(i+1)});
  }return a;
 }
 // Distance on belt neutral axis; phase wraps seamlessly, derivative is tangent to travel.
 function belt(q,d){
  assert(finite(d),'Fase inválida');const r=(q.outerRadius+q.innerRadius)/2,L=q.straight*2,arc=Math.PI*r,P=2*(L+arc);
  let t=((d%P)+P)%P,y,z,dy,dz;
  if(t<L){y=r;z=-q.straight+t;dy=0;dz=1}
  else if((t-=L)<arc){const a=t/r;y=r*Math.cos(a);z=q.straight+r*Math.sin(a);dy=-Math.sin(a);dz=Math.cos(a)}
  else if((t-=arc)<L){y=-r;z=q.straight-t;dy=0;dz=-1}
  else{t-=L;const a=Math.PI+t/r;y=r*Math.cos(a);z=-q.straight+r*Math.sin(a);dy=-Math.sin(a);dz=Math.cos(a)}
  return {point:[q.center[0],q.center[1]+y,q.center[2]+z],tangent:[0,dy,dz]};
 }
 function drive(q,v,yaw,gauge){assert([v,yaw,gauge].every(finite)&&gauge>0,'Comando inválido');return {left:v-yaw*gauge/2,right:v+yaw*gauge/2}}
 return {params,ring,rollers,sectionDistance,belt,drive};
}
if(typeof module==='object'&&module.exports)module.exports=trackCore();else globalThis.XodoTrackCore=trackCore();
