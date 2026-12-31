function support({cycle,pace}){
 const u=cycle-Math.floor(cycle), swing=Math.max(0,(u-.55)/.45);
 return {reach:pace*(swing?-.23*Math.cos(Math.PI*swing):.23*(1-2*u/.55)),lift:pace*.115*Math.sin(Math.PI*swing)**2};
}
export function executar({dados:d}={}){
 try{
  if(!["cycle", "pace"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.pace<0||d.pace>1)throw Error();
  return support(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
