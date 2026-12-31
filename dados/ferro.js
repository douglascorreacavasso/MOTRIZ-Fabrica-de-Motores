'use strict';
function support({cycle,pace}){
 const u=cycle-Math.floor(cycle), swing=Math.max(0,(u-.55)/.45);
 return {reach:pace*(swing?-.23*Math.cos(Math.PI*swing):.23*(1-2*u/.55)),lift:pace*.115*Math.sin(Math.PI*swing)**2};
}
function legIK({reach,height}){
 const d=Math.hypot(reach,height),bend=Math.acos(Math.min(1,d/.89));
 const hip=Math.atan2(reach,height)+bend;
 return {hip,knee:-2*bend,ankle:2*bend-hip,limited:d>.89};
}
function stride(d){
 const {reach,lift}=support(d);
 return {...legIK({reach:reach+d.offset,height:d.height-lift}),lift};
}
function timing({guard,dash,energy}){
 if(dash>0)return {response:'evade',cost:0};
 if(guard>=0&&guard<10&&energy>=5)return {response:'parry',cost:5};
 return guard>=0&&energy>=16?{response:'block',cost:16}:{response:'hit',cost:0};
}
function arcHit({dx,dz,yaw,range,arc}){
 const distance=Math.hypot(dx,dz);
 return {contact:distance<=range&&dx*Math.sin(yaw)+dz*Math.cos(yaw)>=distance*Math.cos(arc)};
}
function duel(d){
 return arcHit(d).contact?timing(d):{response:'miss',cost:0};
}
if(typeof module==='object')module.exports={support,legIK,stride,timing,arcHit,duel};
