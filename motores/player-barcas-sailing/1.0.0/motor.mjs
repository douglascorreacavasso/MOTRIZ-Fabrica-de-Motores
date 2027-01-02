function sailing({cost}){
 return {value:Math.round(cost*40)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.cost)||d.cost<0||d.cost>1)throw Error();
  return sailing(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
