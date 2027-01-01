function chinShade({depth}){
 return {occlusion:.38*depth};
}
function softLight({ratio,contrast}){
 return {fill:ratio*1.4,key:1.4+contrast};
}
function portraitLight(d){
 const a=chinShade(d),b=softLight(d);
 return {...a,...b,gain:1-a.occlusion};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.depth)||d.depth<0||d.depth>1)throw Error();
  if(!Number.isFinite(d.ratio)||d.ratio<0||d.ratio>1)throw Error();
  if(!Number.isFinite(d.contrast)||d.contrast<0||d.contrast>1)throw Error();
  return portraitLight(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
