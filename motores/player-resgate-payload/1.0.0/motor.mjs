function payload({bag,capacity}){
 const mass=bag.reduce((n,b)=>n+b[0],0),value=bag.reduce((n,b)=>n+b[1],0);
 return {mass,value,spare:capacity-mass,over:mass>capacity,speed:5.6/(1+mass/capacity*.55)};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=100000; const list=(a,n)=>Array.isArray(a)&&a.length<=512&&a.every(v=>Array.isArray(v)&&v.length===n&&v.every(num));
  if(!list(d.bag,2)||d.bag.some(b=>b[0]<0||b[1]<0)||!num(d.capacity)||d.capacity<1)throw Error();
  return payload(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
