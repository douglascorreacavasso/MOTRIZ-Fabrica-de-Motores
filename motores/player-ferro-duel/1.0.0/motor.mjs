function arcHit({dx,dz,yaw,range,arc}){
 const distance=Math.hypot(dx,dz);
 return {contact:distance<=range&&dx*Math.sin(yaw)+dz*Math.cos(yaw)>=distance*Math.cos(arc)};
}
function timing({guard,dash,energy}){
 if(dash>0)return {response:'evade',cost:0};
 if(guard>=0&&guard<10&&energy>=5)return {response:'parry',cost:5};
 return guard>=0&&energy>=16?{response:'block',cost:16}:{response:'hit',cost:0};
}
function duel(d){
 return arcHit(d).contact?timing(d):{response:'miss',cost:0};
}
export function executar({dados:d}={}){
 try{
  if(!["guard", "dash", "energy", "dx", "dz", "yaw", "range", "arc"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.range<0||d.range>100)throw Error();
  if(d.arc<0||d.arc>3.141593)throw Error();
  if(d.dash<0||d.dash>10000)throw Error();
  if(d.energy<0||d.energy>10000)throw Error();
  return duel(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
