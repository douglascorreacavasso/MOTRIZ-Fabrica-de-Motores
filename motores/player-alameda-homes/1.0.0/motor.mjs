function homes({housing}){
 return {beds:Math.round(60*housing)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.housing)||d.housing<0||d.housing>1)throw Error();
  return homes(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
