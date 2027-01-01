function closingRing({tick,delay,duration,initial}){
 const u=Math.max(0,Math.min(1,(tick-delay)/duration));
 return {radius:initial*(1-u),phase:Math.min(3,1+Math.floor(u*3))};
}
function exposure({x,z,radius}){
 const distance=Math.hypot(x,z);
 return {outside:distance>radius,margin:radius-distance};
}
function storm(d){
 const ring=closingRing(d),risk=exposure({...d,...ring});
 return {...ring,...risk,damage:risk.outside&&d.tick%30===0?2*ring.phase:0};
}
export function executar({dados:d}={}){
 try{
  if(!["tick", "delay", "duration", "initial", "x", "z"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(['tick','delay','duration'].some(k=>k in d&&(!Number.isInteger(d[k])||d[k]<0))||d.duration===0||d.radius<0||d.initial<0)throw Error();
  return storm(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
