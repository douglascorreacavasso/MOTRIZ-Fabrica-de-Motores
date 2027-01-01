function eyelid({blink,strain}){
 return {close:blink+(1-blink)*strain*.29,crease:strain*1.8};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.blink)||d.blink<0||d.blink>1)throw Error();
  if(!Number.isFinite(d.strain)||d.strain<0||d.strain>1)throw Error();
  return eyelid(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
