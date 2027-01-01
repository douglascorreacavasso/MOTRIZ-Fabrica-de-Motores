function lunge({phase}){
 const wind=Math.sin(Math.PI*Math.min(1,phase/.34));
 const hit=Math.sin(Math.PI*Math.max(0,(phase-.34)/.66));
 return {reach:hit*hit,wind:wind*wind};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return lunge(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
