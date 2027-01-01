function swordCurve({strike}){
 return {swing:Math.sin(Math.PI*strike)**2};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.strike)||d.strike<0||d.strike>1)throw Error();
  return swordCurve(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
