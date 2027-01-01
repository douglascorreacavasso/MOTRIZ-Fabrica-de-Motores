'use strict';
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
if(typeof module==='object')module.exports={closingRing,exposure,storm};
