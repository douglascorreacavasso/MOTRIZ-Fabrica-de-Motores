function recoil({pain,guard}){
 return {back:pain*(1-.8*guard),brace:guard*.45};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.pain)||d.pain<0||d.pain>1)throw Error();
  if(!Number.isFinite(d.guard)||d.guard<0||d.guard>1)throw Error();
  return recoil(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
