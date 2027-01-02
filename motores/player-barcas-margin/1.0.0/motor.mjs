function tickets({sales}){
 return {value:Math.round(sales*48)};
}
function sailing({cost}){
 return {value:Math.round(cost*40)};
}
function margin(d){
 return {net:tickets(d).value-sailing(d).value};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.sales)||d.sales<0||d.sales>1)throw Error();
  if(!Number.isFinite(d.cost)||d.cost<0||d.cost>1)throw Error();
  return margin(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
