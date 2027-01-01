function parabola({phase}){
 return {height:4*phase*(1-phase)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return parabola(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
