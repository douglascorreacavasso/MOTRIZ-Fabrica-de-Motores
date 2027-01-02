function soil({moisture}){
 return {held:Math.round(moisture*2)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.moisture)||d.moisture<0||d.moisture>1)throw Error();
  return soil(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
