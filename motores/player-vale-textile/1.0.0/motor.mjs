function textile({warp,weft}){
 return {height:.65*warp+.35*weft,rough:.74+.16*weft};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.warp)||d.warp<0||d.warp>1)throw Error();
  if(!Number.isFinite(d.weft)||d.weft<0||d.weft>1)throw Error();
  return textile(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
