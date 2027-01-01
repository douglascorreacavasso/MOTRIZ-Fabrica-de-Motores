function throatDrop({front}){
 return {drop:40*front*front+12*front**12};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.front)||d.front<0||d.front>1)throw Error();
  return throatDrop(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
