function waiting({queue}){
 return {n:Math.round(queue*100)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.queue)||d.queue<0||d.queue>1)throw Error();
  return waiting(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
