function rendimento({tool}){
 return {yield:[1,3,6][Math.round(tool*2)]};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.tool)||d.tool<0||d.tool>1)throw Error();
  return rendimento(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
