function softLight({ratio,contrast}){
 return {fill:ratio*1.4,key:1.4+contrast};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.ratio)||d.ratio<0||d.ratio>1)throw Error();
  if(!Number.isFinite(d.contrast)||d.contrast<0||d.contrast>1)throw Error();
  return softLight(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
