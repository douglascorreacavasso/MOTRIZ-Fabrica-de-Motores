function lunge({phase}){
 const wind=Math.sin(Math.PI*Math.min(1,phase/.34));
 const hit=Math.sin(Math.PI*Math.max(0,(phase-.34)/.66));
 return {reach:hit*hit,wind:wind*wind};
}
function recoil({pain,guard}){
 return {back:pain*(1-.8*guard),brace:guard*.45};
}
function duelPose(d){
 const a=lunge(d),b=recoil(d);
 return {...a,...b,twist:.48*a.wind-.84*a.reach+b.brace,offset:.46*a.reach-.11*a.wind-.24*b.back};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.pain)||d.pain<0||d.pain>1)throw Error();
  if(!Number.isFinite(d.guard)||d.guard<0||d.guard>1)throw Error();
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return duelPose(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
