function ward({cover}){
 return {factor:1-.5*cover};
}
function forceScale({power}){
 return {raw:power*20};
}
function clash(d){
 return {damage:Math.round(ward(d).factor*forceScale(d).raw)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.cover)||d.cover<0||d.cover>1)throw Error();
  if(!Number.isFinite(d.power)||d.power<0||d.power>1)throw Error();
  return clash(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
