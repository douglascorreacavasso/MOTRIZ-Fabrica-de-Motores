function ripening({stage}){
 return {steps:Math.round(stage*4)};
}
function dryHeat({heat}){
 return {loss:1+Math.round(heat)};
}
function season(d){
 return {...ripening(d),...dryHeat(d)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.stage)||d.stage<0||d.stage>1)throw Error();
  if(!Number.isFinite(d.heat)||d.heat<0||d.heat>1)throw Error();
  return season(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
