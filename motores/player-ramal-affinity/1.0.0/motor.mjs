function affinity({trust,delta}){
 return {trust:Math.max(-3,Math.min(3,trust+delta))};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isInteger(d.trust)||d.trust<-3||d.trust>3)throw Error();
  if(!Number.isInteger(d.delta)||d.delta<-6||d.delta>6)throw Error();
  return affinity(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
