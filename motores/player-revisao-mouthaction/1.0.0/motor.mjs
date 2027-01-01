function lipArc({side}){
 const taper=(1-side*side)**.82;
 return {upper:taper*(7.6+1.9*Math.exp(-(((side-.29)/.17)**2))),lower:10.3*taper};
}
function syllable({opening,phase}){
 return {gap:11*opening*Math.sin(Math.PI*phase)**2};
}
function mouthAction({side,opening,phase}){
 const {upper,lower}=lipArc({side});
 const {gap}=syllable({opening,phase});
 return {upper,lower,space:gap*(1-side*side)**1.4};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.side)||d.side<0||d.side>1)throw Error();
  if(!Number.isFinite(d.opening)||d.opening<0||d.opening>1)throw Error();
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return mouthAction(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
