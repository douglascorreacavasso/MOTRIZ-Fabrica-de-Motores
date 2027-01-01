function runoff({rain}){
 return {load:Math.round(60*rain)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.rain)||d.rain<0||d.rain>1)throw Error();
  return runoff(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
