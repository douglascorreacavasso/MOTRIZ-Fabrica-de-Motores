function taps({supply}){
 return {water:Math.round(60*supply)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.supply)||d.supply<0||d.supply>1)throw Error();
  return taps(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
