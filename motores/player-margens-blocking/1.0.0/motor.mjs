function attention({time,actor,stress}){
 const glance=Math.sin(time*1.27+actor*3);
 return {gaze:2+glance-5*stress*Math.max(0,-glance)**4,drop:stress*Math.max(0,-glance)*4,breath:2.4*Math.sin(time*(2+stress*.6)+actor*3)};
}
function impulse({elapsed,active,mood}){
 const t=Math.max(0,elapsed-(active?0:.38));
 const nod=Math.sin(Math.PI*Math.min(1,t/.93))**2;
 return {nod,lean:nod*(active?7:4*mood)};
}
function blocking(d){
 const a=attention(d),b=impulse(d);
 return {...a,...b,tilt:2*d.mood+b.nod*(d.active?3:-4)+a.breath*.3,y:a.breath+b.nod*3};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.time)||d.time<0||d.time>100000000.0)throw Error();
  if(!Number.isInteger(d.actor)||d.actor<0||d.actor>1)throw Error();
  if(!Number.isFinite(d.stress)||d.stress<0||d.stress>1)throw Error();
  if(!Number.isFinite(d.elapsed)||d.elapsed<0||d.elapsed>100000000.0)throw Error();
  if(!Number.isInteger(d.active)||d.active<0||d.active>1)throw Error();
  if(!Number.isFinite(d.mood)||d.mood<-1||d.mood>1)throw Error();
  return blocking(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
