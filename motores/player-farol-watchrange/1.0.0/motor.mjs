function watchRange({distance,reach}){
 return {inside:distance<=reach};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.distance)||d.distance<0||d.distance>1)throw Error();
  if(!Number.isFinite(d.reach)||d.reach<0||d.reach>1)throw Error();
  return watchRange(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
