function windowTime({hold,dt,inside,ready,damage}){
 const next=inside&&ready&&!damage?Math.min(2,hold+dt):0;
 return {hold:next,complete:next>=2-1e-9};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=100000; const list=(a,n)=>Array.isArray(a)&&a.length<=512&&a.every(v=>Array.isArray(v)&&v.length===n&&v.every(num));
  if(![d.inside,d.ready,d.damage].every(x=>typeof x==='boolean')||![d.dt,d.hold].every(num)||d.dt<0||d.dt>1||d.hold<0||d.hold>2)throw Error();
  return windowTime(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
