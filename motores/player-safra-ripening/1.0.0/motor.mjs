function ripening({stage}){
 return {steps:Math.round(stage*4)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.stage)||d.stage<0||d.stage>1)throw Error();
  return ripening(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
