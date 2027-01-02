function drizzle({rain}){
 return {loss:1+2*rain};
}
function lining({cover}){
 return {saved:2*cover};
}
function exposure(d){
 return {cold:Math.max(0,drizzle(d).loss-lining(d).saved)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.rain)||d.rain<0||d.rain>1)throw Error();
  if(!Number.isFinite(d.cover)||d.cover<0||d.cover>1)throw Error();
  return exposure(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
