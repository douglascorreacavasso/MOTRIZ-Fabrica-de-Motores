function batch({quota}){
 return {count:Math.max(1,Math.round(quota*10))};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.quota)||d.quota<0||d.quota>1)throw Error();
  return batch(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
