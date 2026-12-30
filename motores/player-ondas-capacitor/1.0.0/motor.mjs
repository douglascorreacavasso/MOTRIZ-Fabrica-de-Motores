function capacitor({charge,near,hits}){
 const gained=hits.length?0:Math.min(18,6*near.length);
 const next=Math.min(100,charge+gained);
 return {charge:next,ready:next===100,gained:next-charge};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=1e6;
  const body=b=>[b.x,b.y,b.dx,b.dy,b.r].every(num)&&b.r>=0;
  if(!d||typeof d!=='object')throw Error();
  if(!Array.isArray(d.hits)||!Array.isArray(d.near))throw Error();
  if(!num(d.charge)||d.charge<0||d.charge>100)throw Error();
  return capacitor(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
