function supply({stock}){
 return {n:Math.round(stock*16)};
}
function recipe({need}){
 return {n:Math.round(need*16)};
}
function craft(d){
 const a=supply(d).n,b=recipe(d).n;
 return {left:a<b?a:a-b,missing:Math.max(0,b-a)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.stock)||d.stock<0||d.stock>1)throw Error();
  if(!Number.isFinite(d.need)||d.need<0||d.need>1)throw Error();
  return craft(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
