function gaze9({blink,worry,effort}){
 return {upper:(1-blink)*(1+.16*worry-.35*effort),inner:.24*worry-.31*effort};
}
function follow9({phase,worry}){
 const lead=Math.sin(Math.PI*phase);
 return {lean:lead*lead,trail:Math.sin(2*Math.PI*phase)*lead,tilt:worry*.1};
}
function acting9(d){
 const a=gaze9(d),b=follow9(d);
 return {...a,...b,brow:a.inner+.07*b.trail,sway:.16*b.trail+.05*b.lean};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.blink)||d.blink<0||d.blink>1)throw Error();
  if(!Number.isFinite(d.worry)||d.worry<0||d.worry>1)throw Error();
  if(!Number.isFinite(d.effort)||d.effort<0||d.effort>1)throw Error();
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return acting9(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
