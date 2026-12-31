function sequence({times,order}){
 const errors=[];
 for(let i=1;i<order.length;i++)if(times[order[i-1]]>=times[order[i]])errors.push(i);
 return {errors,ordered:errors.length===0,complete:order.length===times.length};
}
function counterproof({times,claim,order}){
 const [a,b]=claim;
 const supported=order.includes(a)&&order.includes(b);
 return {supported,contradiction:supported&&times[a]>=times[b]};
}
function verdict(d){
 const {ordered,complete,errors}=sequence(d);
 const {supported,contradiction}=counterproof(d);
 const sufficient=d.required.every(i=>d.order.includes(i));
 const solved=[sufficient&&d.answer===d.correct,ordered&&complete,contradiction&&d.order.length===2][d.mode];
 return {ordered,complete,errors,supported,contradiction,sufficient,solved};
}
export function executar({dados:d}={}){
 try{
  if(!Array.isArray(d.times)||d.times.length<2||d.times.length>256||!d.times.every(Number.isFinite)||new Set(d.times).size!==d.times.length)throw Error();
  const valid=a=>Array.isArray(a)&&a.every(n=>Number.isInteger(n)&&n>=0&&n<d.times.length)&&new Set(a).size===a.length;
  if(!valid(d.order))throw Error();
  if(!valid(d.claim)||d.claim.length!==2)throw Error();
  if(!valid(d.required)||!d.required.length||![d.mode,d.answer,d.correct].every(n=>[0,1,2].includes(n)))throw Error();
  return verdict(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
