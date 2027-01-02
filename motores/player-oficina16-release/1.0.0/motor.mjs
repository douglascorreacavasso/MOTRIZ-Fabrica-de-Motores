function release({busy}){
 return {ready:busy===0};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.busy)||d.busy<0||d.busy>1)throw Error();
  return release(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
