function follow9({phase,worry}){
 const lead=Math.sin(Math.PI*phase);
 return {lean:lead*lead,trail:Math.sin(2*Math.PI*phase)*lead,tilt:worry*.1};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  if(!Number.isFinite(d.worry)||d.worry<0||d.worry>1)throw Error();
  return follow9(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
