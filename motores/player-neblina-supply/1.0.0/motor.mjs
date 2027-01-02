function supply({stock}){
 return {n:Math.round(stock*16)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.stock)||d.stock<0||d.stock>1)throw Error();
  return supply(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
