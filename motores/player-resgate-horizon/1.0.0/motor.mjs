function cover({x,z,yaw,range,walls}){
 const dx=Math.sin(yaw),dz=-Math.cos(yaw);
 let stop=range;
 for(const [cx,cz,w,h] of walls){
  let lo=0,hi=stop;
  for(const [v,d,r] of [[cx-x,dx,w],[cz-z,dz,h]]){
   if(Math.abs(d)<1e-9){if(Math.abs(v)>r){hi=-1;break}}
   else{const a=(v-r)/d,b=(v+r)/d;lo=Math.max(lo,Math.min(a,b));hi=Math.min(hi,Math.max(a,b))}
  }
  if(lo<=hi)stop=lo;
 }
 return {stop};
}
function intercept({x,z,yaw,range,targets}){
 let hit=-1,distance=range;
 const a=Math.sin(yaw),b=-Math.cos(yaw);
 targets.forEach(([u,v,r],i)=>{
  const t=(u-x)*a+(v-z)*b,side=(u-x)*b-(v-z)*a;
  if(Math.abs(side)>r)return;
  const h=Math.sqrt(Math.max(0,r*r-side*side)),near=Math.max(0,t-h);
  if(t+h>=0&&near<distance){hit=i;distance=near}
 });
 return {hit,distance};
}
function horizon(d){
 const {stop}=cover(d);
 const {hit,distance}=intercept({...d,range:stop});
 return {stop,hit,distance,blocked:hit===-1&&stop<d.range};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=100000; const list=(a,n)=>Array.isArray(a)&&a.length<=512&&a.every(v=>Array.isArray(v)&&v.length===n&&v.every(num));
  if(![d.x,d.z,d.yaw,d.range].every(num)||d.range<0)throw Error();
  if(!list(d.walls,4)||d.walls.some(w=>w[2]<=0||w[3]<=0))throw Error();
  if(!list(d.targets,3)||d.targets.some(t=>t[2]<=0))throw Error();
  return horizon(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
