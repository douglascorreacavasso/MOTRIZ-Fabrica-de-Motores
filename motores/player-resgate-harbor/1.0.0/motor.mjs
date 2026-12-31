function payload({bag,capacity}){
 const mass=bag.reduce((n,b)=>n+b[0],0),value=bag.reduce((n,b)=>n+b[1],0);
 return {mass,value,spare:capacity-mass,over:mass>capacity,speed:5.6/(1+mass/capacity*.55)};
}
function windowTime({hold,dt,inside,ready,damage}){
 const next=inside&&ready&&!damage?Math.min(2,hold+dt):0;
 return {hold:next,complete:next>=2-1e-9};
}
function harbor(d){
 const load=payload(d);
 const viable=!load.over&&d.health>0&&d.remaining>=0;
 const timer=windowTime({...d,ready:d.ready&&viable});
 return {...load,...timer,bank:timer.complete?load.value:0};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=100000; const list=(a,n)=>Array.isArray(a)&&a.length<=512&&a.every(v=>Array.isArray(v)&&v.length===n&&v.every(num));
  if(!list(d.bag,2)||d.bag.some(b=>b[0]<0||b[1]<0)||!num(d.capacity)||d.capacity<1)throw Error();
  if(![d.inside,d.ready,d.damage].every(x=>typeof x==='boolean')||![d.dt,d.hold].every(num)||d.dt<0||d.dt>1||d.hold<0||d.hold>2)throw Error();
  if(![d.health,d.remaining].every(num))throw Error();
  return harbor(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
