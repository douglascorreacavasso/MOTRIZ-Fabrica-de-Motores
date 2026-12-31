function legIK({reach,height}){
 const d=Math.hypot(reach,height),bend=Math.acos(Math.min(1,d/.89));
 const hip=Math.atan2(reach,height)+bend;
 return {hip,knee:-2*bend,ankle:2*bend-hip,limited:d>.89};
}
export function executar({dados:d}={}){
 try{
  if(!["reach", "height"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.height<0||d.height>2)throw Error();
  return legIK(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
