function weave9({grain,fiber}){
 return {relief:.3*grain+.7*fiber,sheen:.22*fiber};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.grain)||d.grain<0||d.grain>1)throw Error();
  if(!Number.isFinite(d.fiber)||d.fiber<0||d.fiber>1)throw Error();
  return weave9(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
