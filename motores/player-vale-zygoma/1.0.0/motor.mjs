function zygoma({smile,strain}){
 return {lift:smile*4-strain*2,cheek:smile*2+strain};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.smile)||d.smile<0||d.smile>1)throw Error();
  if(!Number.isFinite(d.strain)||d.strain<0||d.strain>1)throw Error();
  return zygoma(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
