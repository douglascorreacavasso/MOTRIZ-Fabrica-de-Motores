function blinkCycle({time,actor}){
 const period=3.41+actor*.37,offset=(time+actor*.85)%period;
 return {lid:Math.max(0,1-Math.abs(offset-1.57)/.105),look:Math.sin(time*1.19+actor)*1.7};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.time)||d.time<0||d.time>100000000.0)throw Error();
  if(!Number.isInteger(d.actor)||d.actor<0||d.actor>2)throw Error();
  return blinkCycle(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
