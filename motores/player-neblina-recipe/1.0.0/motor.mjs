function recipe({need}){
 return {n:Math.round(need*16)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.need)||d.need<0||d.need>1)throw Error();
  return recipe(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
