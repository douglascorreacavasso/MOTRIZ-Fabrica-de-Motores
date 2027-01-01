function runoff({rain}){
 return {load:Math.round(60*rain)};
}
function gardens({green}){
 return {absorbed:Math.round(60*green)};
}
function drainage(d){
 return {excess:Math.max(0,runoff(d).load-gardens(d).absorbed)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.rain)||d.rain<0||d.rain>1)throw Error();
  if(!Number.isFinite(d.green)||d.green<0||d.green>1)throw Error();
  return drainage(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
