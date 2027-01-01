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
export function executar({dados:d}={}){
 try{
  if(!["x", "y", "vx", "vy", "r"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(d.r<0)throw Error();
  return sweep(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
