function stroke({tick,wind,recover}){
 const u=tick<wind?Math.max(0,(tick/wind-.45)/.55):Math.max(0,1-(tick-wind)/recover);
 return {extension:u*u*(3-2*u),impact:tick===wind};
}
function guardBlend({prev,target,seconds,rate}){
 return {guard:target+(prev-target)*Math.exp(-seconds*rate)};
}
function boxing(d){
 const {guard}=guardBlend(d),{extension,impact}=stroke(d);
 return {guard,extension,impact,elbow:(1.94+guard*.51)*(1-extension)+.09*extension,shoulder:.42+.69*guard+extension*(1.07-.69*guard)};
}
export function executar({dados:d}={}){
 try{
  if(!["tick", "wind", "recover", "prev", "target", "seconds", "rate"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.prev<0||d.prev>1)throw Error();
  if(d.target<0||d.target>1)throw Error();
  if(d.seconds<0||d.seconds>10)throw Error();
  if(d.rate<0||d.rate>100)throw Error();
  if(d.tick<0||d.tick>10000)throw Error();
  if(d.wind<0||d.wind>10000)throw Error();
  if(d.recover<0||d.recover>10000)throw Error();
  if(d.wind<=0||d.recover<=0)throw Error();
  return boxing(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
