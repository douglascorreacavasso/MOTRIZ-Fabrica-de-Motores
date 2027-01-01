function harvest({workers}){
 return {income:workers*8};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.workers)||d.workers<0||d.workers>1)throw Error();
  return harvest(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
