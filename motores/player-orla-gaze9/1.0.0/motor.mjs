function gaze9({blink,worry,effort}){
 return {upper:(1-blink)*(1+.16*worry-.35*effort),inner:.24*worry-.31*effort};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.blink)||d.blink<0||d.blink>1)throw Error();
  if(!Number.isFinite(d.worry)||d.worry<0||d.worry>1)throw Error();
  if(!Number.isFinite(d.effort)||d.effort<0||d.effort>1)throw Error();
  return gaze9(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
