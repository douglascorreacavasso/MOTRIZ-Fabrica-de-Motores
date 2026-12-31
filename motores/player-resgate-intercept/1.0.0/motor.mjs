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
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=100000; const list=(a,n)=>Array.isArray(a)&&a.length<=512&&a.every(v=>Array.isArray(v)&&v.length===n&&v.every(num));
  if(![d.x,d.z,d.yaw,d.range].every(num)||d.range<0)throw Error();
  if(!list(d.targets,3)||d.targets.some(t=>t[2]<=0))throw Error();
  return intercept(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
