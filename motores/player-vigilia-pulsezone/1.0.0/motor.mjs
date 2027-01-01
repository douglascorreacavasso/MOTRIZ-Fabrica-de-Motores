function pulseZone({progress,danger}){
 return {warn:progress*danger,urgent:progress>=.68&&danger===1};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.progress)||d.progress<0||d.progress>1)throw Error();
  if(!Number.isFinite(d.danger)||d.danger<0||d.danger>1)throw Error();
  return pulseZone(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
