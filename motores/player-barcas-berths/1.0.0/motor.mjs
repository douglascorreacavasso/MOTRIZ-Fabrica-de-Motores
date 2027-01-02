function berths({seats}){
 return {n:Math.round(seats*12)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.seats)||d.seats<0||d.seats>1)throw Error();
  return berths(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
