function bankLoss({tilt}){
 return {drop:2*tilt*tilt};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.tilt)||d.tilt<0||d.tilt>1)throw Error();
  return bankLoss(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
