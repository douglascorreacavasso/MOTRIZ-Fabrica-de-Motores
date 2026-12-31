function sequence({times,order}){
 const errors=[];
 for(let i=1;i<order.length;i++)if(times[order[i-1]]>=times[order[i]])errors.push(i);
 return {errors,ordered:errors.length===0,complete:order.length===times.length};
}
export function executar({dados:d}={}){
 try{
  if(!Array.isArray(d.times)||d.times.length<2||d.times.length>256||!d.times.every(Number.isFinite)||new Set(d.times).size!==d.times.length)throw Error();
  const valid=a=>Array.isArray(a)&&a.every(n=>Number.isInteger(n)&&n>=0&&n<d.times.length)&&new Set(a).size===a.length;
  if(!valid(d.order))throw Error();
  return sequence(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
