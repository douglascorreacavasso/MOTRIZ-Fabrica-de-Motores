function dryHeat({heat}){
 return {loss:1+Math.round(heat)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.heat)||d.heat<0||d.heat>1)throw Error();
  return dryHeat(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
