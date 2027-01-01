function strideCurve({phase}){
 return {distance:phase*phase*(3-2*phase)};
}
function swordCurve({strike}){
 return {swing:Math.sin(Math.PI*strike)**2};
}
function fieldAction({phase,strike}){
 return {...strideCurve({phase}),...swordCurve({strike})};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  if(!Number.isFinite(d.strike)||d.strike<0||d.strike>1)throw Error();
  return fieldAction(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
