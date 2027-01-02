function release({busy}){
 return {ready:busy===0};
}
function vacancy({occupied}){
 return {free:occupied===0};
}
function transfer(d){
 const {ready}=release(d),{free}=vacancy(d);
 return {move:ready&&free,blocked:ready&&!free};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.busy)||d.busy<0||d.busy>1)throw Error();
  if(!Number.isFinite(d.occupied)||d.occupied<0||d.occupied>1)throw Error();
  return transfer(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
