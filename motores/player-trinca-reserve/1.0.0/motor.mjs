function harvest({workers}){
 return {income:workers*8};
}
function supply({stock}){
 return {available:stock*200};
}
function reserve(d){
 return {total:Math.min(200,Math.round(supply(d).available+harvest(d).income))};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.workers)||d.workers<0||d.workers>1)throw Error();
  if(!Number.isFinite(d.stock)||d.stock<0||d.stock>1)throw Error();
  return reserve(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
