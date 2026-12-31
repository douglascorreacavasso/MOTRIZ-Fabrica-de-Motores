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
export function executar({dados:d}={}){
 try{
  if(!["cycle", "pace", "height", "offset"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.pace<0||d.pace>1)throw Error();
  if(d.height<0||d.height>2)throw Error();
  return stride(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
