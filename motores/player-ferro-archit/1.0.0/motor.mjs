function arcHit({dx,dz,yaw,range,arc}){
 const distance=Math.hypot(dx,dz);
 return {contact:distance<=range&&dx*Math.sin(yaw)+dz*Math.cos(yaw)>=distance*Math.cos(arc)};
}
export function executar({dados:d}={}){
 try{
  if(!["dx", "dz", "yaw", "range", "arc"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.range<0||d.range>100)throw Error();
  if(d.arc<0||d.arc>3.141593)throw Error();
  return arcHit(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
