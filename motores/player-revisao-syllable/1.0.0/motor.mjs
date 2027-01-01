function syllable({opening,phase}){
 return {gap:11*opening*Math.sin(Math.PI*phase)**2};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.opening)||d.opening<0||d.opening>1)throw Error();
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return syllable(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
