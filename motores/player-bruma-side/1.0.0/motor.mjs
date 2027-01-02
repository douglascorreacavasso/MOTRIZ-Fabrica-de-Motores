function side({bank}){
 return {v:36*(bank-.5)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.bank)||d.bank<0||d.bank>1)throw Error();
  return side(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
