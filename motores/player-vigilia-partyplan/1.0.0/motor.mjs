function pulseZone({progress,danger}){
 return {warn:progress*danger,urgent:progress>=.68&&danger===1};
}
function aidChoice({ally,energy}){
 return {heal:ally<=.45&&energy>=.5};
}
function partyPlan(d){
 const a=pulseZone(d),b=aidChoice(d);
 return {...a,...b,evade:a.warn>.38,cast:!b.heal&&!a.urgent};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.progress)||d.progress<0||d.progress>1)throw Error();
  if(!Number.isFinite(d.danger)||d.danger<0||d.danger>1)throw Error();
  if(!Number.isFinite(d.energy)||d.energy<0||d.energy>1)throw Error();
  if(!Number.isFinite(d.ally)||d.ally<0||d.ally>1)throw Error();
  return partyPlan(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
