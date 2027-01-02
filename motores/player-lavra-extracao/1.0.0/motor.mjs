function rendimento({tool}){
 return {yield:[1,3,6][Math.round(tool*2)]};
}
function espaco({stock}){
 return {free:16-Math.round(stock*16)};
}
function extracao(d){
 return {amount:Math.min(rendimento(d).yield,espaco(d).free)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.tool)||d.tool<0||d.tool>1)throw Error();
  if(!Number.isFinite(d.stock)||d.stock<0||d.stock>1)throw Error();
  return extracao(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
