function lidArc({blink,pain,alarm}){
 const aperture=(1-blink)*(1-.66*pain);
 return {top:aperture*(6+2*alarm),bottom:aperture*(3-.9*pain)};
}
function lipArc({joy,pain,alarm}){
 return {lift:5*joy-3*pain,tension:alarm*(1-joy),part:1+pain*5+alarm*2};
}
function mimic(d){
 const a=lidArc(d),b=lipArc(d);
 return {...a,...b,fold:(a.top+a.bottom)*.18+d.joy*2,arch:d.alarm*4-d.pain*3};
}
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
if(typeof module==='object')module.exports={lidArc,lipArc,mimic,pulseZone,aidChoice,partyPlan};
