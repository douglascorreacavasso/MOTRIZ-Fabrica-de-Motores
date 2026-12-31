'use strict';
// Slab intersection in the horizontal gameplay plane. Directions use radians.
function cover({x,z,yaw,range,walls}){
 const dx=Math.sin(yaw),dz=-Math.cos(yaw);
 let stop=range;
 for(const [cx,cz,w,h] of walls){
  let lo=0,hi=stop;
  for(const [v,d,r] of [[cx-x,dx,w],[cz-z,dz,h]]){
   if(Math.abs(d)<1e-9){if(Math.abs(v)>r){hi=-1;break}}
   else{const a=(v-r)/d,b=(v+r)/d;lo=Math.max(lo,Math.min(a,b));hi=Math.min(hi,Math.max(a,b))}
  }
  if(lo<=hi)stop=lo;
 }
 return {stop};
}
function intercept({x,z,yaw,range,targets}){
 let hit=-1,distance=range;
 const a=Math.sin(yaw),b=-Math.cos(yaw);
 targets.forEach(([u,v,r],i)=>{
  const t=(u-x)*a+(v-z)*b,side=(u-x)*b-(v-z)*a;
  if(Math.abs(side)>r)return;
  const h=Math.sqrt(Math.max(0,r*r-side*side)),near=Math.max(0,t-h);
  if(t+h>=0&&near<distance){hit=i;distance=near}
 });
 return {hit,distance};
}
function horizon(d){
 const {stop}=cover(d);
 const {hit,distance}=intercept({...d,range:stop});
 return {stop,hit,distance,blocked:hit===-1&&stop<d.range};
}
function payload({bag,capacity}){
 const mass=bag.reduce((n,b)=>n+b[0],0),value=bag.reduce((n,b)=>n+b[1],0);
 return {mass,value,spare:capacity-mass,over:mass>capacity,speed:5.6/(1+mass/capacity*.55)};
}
function windowTime({hold,dt,inside,ready,damage}){
 const next=inside&&ready&&!damage?Math.min(2,hold+dt):0;
 return {hold:next,complete:next>=2-1e-9};
}
function harbor(d){
 const load=payload(d);
 const viable=!load.over&&d.health>0&&d.remaining>=0;
 const timer=windowTime({...d,ready:d.ready&&viable});
 return {...load,...timer,bank:timer.complete?load.value:0};
}
if(typeof module==='object')module.exports={cover,intercept,horizon,payload,windowTime,harbor};
