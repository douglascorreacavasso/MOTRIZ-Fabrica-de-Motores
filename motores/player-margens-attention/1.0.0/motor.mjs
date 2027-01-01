function attention({time,actor,stress}){
 const glance=Math.sin(time*1.27+actor*3);
 return {gaze:2+glance-5*stress*Math.max(0,-glance)**4,drop:stress*Math.max(0,-glance)*4,breath:2.4*Math.sin(time*(2+stress*.6)+actor*3)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.time)||d.time<0||d.time>100000000.0)throw Error();
  if(!Number.isInteger(d.actor)||d.actor<0||d.actor>1)throw Error();
  if(!Number.isFinite(d.stress)||d.stress<0||d.stress>1)throw Error();
  return attention(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
