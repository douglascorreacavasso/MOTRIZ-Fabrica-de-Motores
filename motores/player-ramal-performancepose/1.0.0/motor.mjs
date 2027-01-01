function blinkCycle({time,actor}){
 const period=3.41+actor*.37,offset=(time+actor*.85)%period;
 return {lid:Math.max(0,1-Math.abs(offset-1.57)/.105),look:Math.sin(time*1.19+actor)*1.7};
}
function articulation({elapsed,units}){
 const i=Math.floor(elapsed*11);
 const speaking=i<units;
 const gap=i%23>=20;
 const jaw=speaking&&!gap?Math.sin(Math.PI*(elapsed*11-i))*(.58+.38*Math.sin(i*2.7)):0;
 return {speaking,jaw};
}
function performancePose(d){
 const eye=blinkCycle(d),voice=articulation(d);
 const gesture=voice.speaking?Math.sin(Math.PI*Math.min(1,d.elapsed/1.35))**2:0;
 return {...eye,...voice,tilt:d.mood*3+gesture*4,breath:1.6*Math.sin(d.time*2.43+d.actor),gesture};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.time)||d.time<0||d.time>100000000.0)throw Error();
  if(!Number.isInteger(d.actor)||d.actor<0||d.actor>2)throw Error();
  if(!Number.isFinite(d.elapsed)||d.elapsed<0||d.elapsed>100000000.0)throw Error();
  if(!Number.isInteger(d.units)||d.units<0||d.units>2000)throw Error();
  if(!Number.isFinite(d.mood)||d.mood<-1||d.mood>1)throw Error();
  return performancePose(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
