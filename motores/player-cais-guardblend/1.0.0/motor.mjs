function guardBlend({prev,target,seconds,rate}){
 return {guard:target+(prev-target)*Math.exp(-seconds*rate)};
}
export function executar({dados:d}={}){
 try{
  if(!["prev", "target", "seconds", "rate"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.prev<0||d.prev>1)throw Error();
  if(d.target<0||d.target>1)throw Error();
  if(d.seconds<0||d.seconds>10)throw Error();
  if(d.rate<0||d.rate>100)throw Error();
  return guardBlend(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
