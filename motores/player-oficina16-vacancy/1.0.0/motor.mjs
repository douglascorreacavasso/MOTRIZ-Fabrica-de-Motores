function vacancy({occupied}){
 return {free:occupied===0};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.occupied)||d.occupied<0||d.occupied>1)throw Error();
  return vacancy(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
