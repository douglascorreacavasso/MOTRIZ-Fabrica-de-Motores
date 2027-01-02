function elevator({pitch}){
 return {v:24*(pitch-.5)};
}
function bankLoss({tilt}){
 return {drop:2*tilt*tilt};
}
function climb(d){
 return {vy:elevator(d).v-bankLoss(d).drop};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.pitch)||d.pitch<0||d.pitch>1)throw Error();
  if(!Number.isFinite(d.tilt)||d.tilt<0||d.tilt>1)throw Error();
  return climb(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
