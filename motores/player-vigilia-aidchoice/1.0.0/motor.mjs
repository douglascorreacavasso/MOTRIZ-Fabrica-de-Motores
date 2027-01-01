function aidChoice({ally,energy}){
 return {heal:ally<=.45&&energy>=.5};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.energy)||d.energy<0||d.energy>1)throw Error();
  if(!Number.isFinite(d.ally)||d.ally<0||d.ally>1)throw Error();
  return aidChoice(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
