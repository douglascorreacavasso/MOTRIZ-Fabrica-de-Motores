function gardens({green}){
 return {absorbed:Math.round(60*green)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.green)||d.green<0||d.green>1)throw Error();
  return gardens(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
