function dermis({grain,flush}){
 return {tone:.91+.09*grain,red:.12*flush,rough:.53+.18*grain};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.grain)||d.grain<0||d.grain>1)throw Error();
  if(!Number.isFinite(d.flush)||d.flush<0||d.flush>1)throw Error();
  return dermis(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
