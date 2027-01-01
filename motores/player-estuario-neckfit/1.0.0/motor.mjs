function neckFit({build}){
 return {rx:76+6*build,rz:84+6*build};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.build)||d.build<0||d.build>1)throw Error();
  return neckFit(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
