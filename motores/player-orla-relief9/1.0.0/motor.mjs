function dermis({grain,flush}){
 return {tone:.91+.09*grain,red:.12*flush,rough:.53+.18*grain};
}
function weave9({grain,fiber}){
 return {relief:.3*grain+.7*fiber,sheen:.22*fiber};
}
function relief9(d){
 const a=dermis(d),b=weave9(d);
 return {...a,...b,height:b.relief*(1-d.flush)+d.flush*d.grain};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.grain)||d.grain<0||d.grain>1)throw Error();
  if(!Number.isFinite(d.flush)||d.flush<0||d.flush>1)throw Error();
  if(!Number.isFinite(d.fiber)||d.fiber<0||d.fiber>1)throw Error();
  return relief9(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
