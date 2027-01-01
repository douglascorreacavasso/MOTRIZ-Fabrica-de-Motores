function testimony({mask,add}){
 return {mask:mask|add,newFacts:add&~mask};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isInteger(d.mask)||d.mask<0||d.mask>65535)throw Error();
  if(!Number.isInteger(d.add)||d.add<0||d.add>65535)throw Error();
  return testimony(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
