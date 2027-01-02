function windowSize({deadline}){
 return {ticks:Math.max(1,Math.round(deadline*60))};
}
function batch({quota}){
 return {count:Math.max(1,Math.round(quota*10))};
}
function tempo(d){
 return {interval:windowSize(d).ticks/batch(d).count};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.deadline)||d.deadline<0||d.deadline>1)throw Error();
  if(!Number.isFinite(d.quota)||d.quota<0||d.quota>1)throw Error();
  return tempo(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
