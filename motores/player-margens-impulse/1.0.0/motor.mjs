function impulse({elapsed,active,mood}){
 const t=Math.max(0,elapsed-(active?0:.38));
 const nod=Math.sin(Math.PI*Math.min(1,t/.93))**2;
 return {nod,lean:nod*(active?7:4*mood)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.elapsed)||d.elapsed<0||d.elapsed>100000000.0)throw Error();
  if(!Number.isInteger(d.active)||d.active<0||d.active>1)throw Error();
  if(!Number.isFinite(d.mood)||d.mood<-1||d.mood>1)throw Error();
  return impulse(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
