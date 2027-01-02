function windowSize({deadline}){
 return {ticks:Math.max(1,Math.round(deadline*60))};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.deadline)||d.deadline<0||d.deadline>1)throw Error();
  return windowSize(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
