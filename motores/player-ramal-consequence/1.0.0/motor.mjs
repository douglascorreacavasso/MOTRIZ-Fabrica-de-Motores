function affinity({trust,delta}){
 return {trust:Math.max(-3,Math.min(3,trust+delta))};
}
function testimony({mask,add}){
 return {mask:mask|add,newFacts:add&~mask};
}
function consequence(d){
 const a=affinity(d),b=testimony(d);
 return {...a,...b,unlocked:a.trust>=d.threshold&&(b.mask&d.need)===d.need};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isInteger(d.trust)||d.trust<-3||d.trust>3)throw Error();
  if(!Number.isInteger(d.delta)||d.delta<-6||d.delta>6)throw Error();
  if(!Number.isInteger(d.mask)||d.mask<0||d.mask>65535)throw Error();
  if(!Number.isInteger(d.add)||d.add<0||d.add>65535)throw Error();
  if(!Number.isInteger(d.threshold)||d.threshold<-3||d.threshold>3)throw Error();
  if(!Number.isInteger(d.need)||d.need<0||d.need>65535)throw Error();
  return consequence(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
