function waiting({queue}){
 return {n:Math.round(queue*100)};
}
function berths({seats}){
 return {n:Math.round(seats*12)};
}
function boarding(d){
 const q=waiting(d).n,boarded=Math.min(q,berths(d).n);
 return {boarded,left:q-boarded};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.queue)||d.queue<0||d.queue>1)throw Error();
  if(!Number.isFinite(d.seats)||d.seats<0||d.seats>1)throw Error();
  return boarding(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
