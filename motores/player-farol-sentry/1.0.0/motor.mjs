function watchRange({distance,reach}){
 return {inside:distance<=reach};
}
function danger({progress,armor}){
 return {priority:progress+.01*armor};
}
function sentry(d){
 return {score:watchRange(d).inside?danger(d).priority:-1};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.distance)||d.distance<0||d.distance>1)throw Error();
  if(!Number.isFinite(d.reach)||d.reach<0||d.reach>1)throw Error();
  if(!Number.isFinite(d.progress)||d.progress<0||d.progress>1)throw Error();
  if(!Number.isFinite(d.armor)||d.armor<0||d.armor>1)throw Error();
  return sentry(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
