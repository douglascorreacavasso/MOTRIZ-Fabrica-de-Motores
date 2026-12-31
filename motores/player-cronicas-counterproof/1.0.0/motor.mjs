function counterproof({times,claim,order}){
 const [a,b]=claim;
 const supported=order.includes(a)&&order.includes(b);
 return {supported,contradiction:supported&&times[a]>=times[b]};
}
export function executar({dados:d}={}){
 try{
  if(!Array.isArray(d.times)||d.times.length<2||d.times.length>256||!d.times.every(Number.isFinite)||new Set(d.times).size!==d.times.length)throw Error();
  const valid=a=>Array.isArray(a)&&a.every(n=>Number.isInteger(n)&&n>=0&&n<d.times.length)&&new Set(a).size===a.length;
  if(!valid(d.order))throw Error();
  if(!valid(d.claim)||d.claim.length!==2)throw Error();
  return counterproof(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
