function rainfall({rain}){
 return {added:Math.round(rain*2)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.rain)||d.rain<0||d.rain>1)throw Error();
  return rainfall(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
