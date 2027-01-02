function drizzle({rain}){
 return {loss:1+2*rain};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.rain)||d.rain<0||d.rain>1)throw Error();
  return drizzle(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
