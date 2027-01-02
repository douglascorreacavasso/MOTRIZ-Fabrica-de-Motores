function rainfall({rain}){
 return {added:Math.round(rain*2)};
}
function soil({moisture}){
 return {held:Math.round(moisture*2)};
}
function irrigation(d){
 const water=Math.min(2,soil(d).held+rainfall(d).added);
 return {water,grows:water>0};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.rain)||d.rain<0||d.rain>1)throw Error();
  if(!Number.isFinite(d.moisture)||d.moisture<0||d.moisture>1)throw Error();
  return irrigation(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
