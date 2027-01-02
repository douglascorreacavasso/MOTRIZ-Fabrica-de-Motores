function tickets({sales}){
 return {value:Math.round(sales*48)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.sales)||d.sales<0||d.sales>1)throw Error();
  return tickets(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
