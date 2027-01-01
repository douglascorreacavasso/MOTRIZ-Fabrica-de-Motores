function forceScale({power}){
 return {raw:power*20};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.power)||d.power<0||d.power>1)throw Error();
  return forceScale(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
