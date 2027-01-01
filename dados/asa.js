'use strict';
function closestStep({x,y,vx,vy}){
 const len=vx*vx+vy*vy;
 return {t:len?Math.min(1,Math.max(0,-(x*vx+y*vy)/len)):0};
}
function radiusCheck({x,y,r}){
 const squared=x*x+y*y;
 return {squared,hit:squared<=r*r};
}
function sweep(d){
 const {t}=closestStep(d);
 return {t,...radiusCheck({x:d.x+d.vx*t,y:d.y+d.vy*t,r:d.r})};
}
if(typeof module==='object')module.exports={closestStep,radiusCheck,sweep};
