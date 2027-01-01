function viseme({sound,phase}){
 const pulse=Math.sin(Math.PI*phase);
 return {jaw:[0,0,9,4,6,2][sound]*pulse,round:[0,1,0,-4,7,2][sound]*pulse};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isInteger(d.sound)||d.sound<0||d.sound>5)throw Error();
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return viseme(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
