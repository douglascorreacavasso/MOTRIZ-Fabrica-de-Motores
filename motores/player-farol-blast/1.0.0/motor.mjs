function blast({radius}){
 return {power:1-radius*radius};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.radius)||d.radius<0||d.radius>1)throw Error();
  return blast(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
