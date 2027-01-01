function eyelid({blink,strain}){
 return {close:blink+(1-blink)*strain*.29,crease:strain*1.8};
}
function zygoma({smile,strain}){
 return {lift:smile*4-strain*2,cheek:smile*2+strain};
}
function faceField(d){
 const a=eyelid(d),b=zygoma(d);
 return {...a,...b,arch:2*b.lift/4-a.crease};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.blink)||d.blink<0||d.blink>1)throw Error();
  if(!Number.isFinite(d.strain)||d.strain<0||d.strain>1)throw Error();
  if(!Number.isFinite(d.smile)||d.smile<0||d.smile>1)throw Error();
  return faceField(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
