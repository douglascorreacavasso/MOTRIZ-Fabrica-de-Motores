function stroke({tick,wind,recover}){
 const u=tick<wind?Math.max(0,(tick/wind-.45)/.55):Math.max(0,1-(tick-wind)/recover);
 return {extension:u*u*(3-2*u),impact:tick===wind};
}
export function executar({dados:d}={}){
 try{
  if(!["tick", "wind", "recover"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.tick<0||d.tick>10000)throw Error();
  if(d.wind<0||d.wind>10000)throw Error();
  if(d.recover<0||d.recover>10000)throw Error();
  if(d.wind<=0||d.recover<=0)throw Error();
  return stroke(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
