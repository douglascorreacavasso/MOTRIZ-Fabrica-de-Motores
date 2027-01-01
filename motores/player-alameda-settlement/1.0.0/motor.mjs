function taps({supply}){
 return {water:Math.round(60*supply)};
}
function homes({housing}){
 return {beds:Math.round(60*housing)};
}
function settlement(d){
 return {capacity:Math.min(taps(d).water,homes(d).beds)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.supply)||d.supply<0||d.supply>1)throw Error();
  if(!Number.isFinite(d.housing)||d.housing<0||d.housing>1)throw Error();
  return settlement(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
