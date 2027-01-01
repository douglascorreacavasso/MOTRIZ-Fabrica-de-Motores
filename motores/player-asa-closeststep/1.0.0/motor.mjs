function closestStep({x,y,vx,vy}){
 const len=vx*vx+vy*vy;
 return {t:len?Math.min(1,Math.max(0,-(x*vx+y*vy)/len)):0};
}
export function executar({dados:d}={}){
 try{
  if(!["x", "y", "vx", "vy"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  return closestStep(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
