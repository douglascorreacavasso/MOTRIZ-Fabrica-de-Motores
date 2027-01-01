function danger({progress,armor}){
 return {priority:progress+.01*armor};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.progress)||d.progress<0||d.progress>1)throw Error();
  if(!Number.isFinite(d.armor)||d.armor<0||d.armor>1)throw Error();
  return danger(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
