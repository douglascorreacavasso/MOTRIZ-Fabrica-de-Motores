function radiusCheck({x,y,r}){
 const squared=x*x+y*y;
 return {squared,hit:squared<=r*r};
}
export function executar({dados:d}={}){
 try{
  if(!["x", "y", "r"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(d.r<0)throw Error();
  return radiusCheck(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
