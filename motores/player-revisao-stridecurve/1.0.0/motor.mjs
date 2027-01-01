function strideCurve({phase}){
 return {distance:phase*phase*(3-2*phase)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return strideCurve(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
