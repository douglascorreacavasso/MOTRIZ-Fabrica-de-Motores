function elevator({pitch}){
 return {v:24*(pitch-.5)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.pitch)||d.pitch<0||d.pitch>1)throw Error();
  return elevator(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
