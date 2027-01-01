function chinShade({depth}){
 return {occlusion:.38*depth};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.depth)||d.depth<0||d.depth>1)throw Error();
  return chinShade(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
