function lining({cover}){
 return {saved:2*cover};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.cover)||d.cover<0||d.cover>1)throw Error();
  return lining(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
