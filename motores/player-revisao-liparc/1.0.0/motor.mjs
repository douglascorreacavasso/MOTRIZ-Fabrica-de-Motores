function lipArc({side}){
 const taper=(1-side*side)**.82;
 return {upper:taper*(7.6+1.9*Math.exp(-(((side-.29)/.17)**2))),lower:10.3*taper};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.side)||d.side<0||d.side>1)throw Error();
  return lipArc(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
