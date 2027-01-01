function exposure({x,z,radius}){
 const distance=Math.hypot(x,z);
 return {outside:distance>radius,margin:radius-distance};
}
export function executar({dados:d}={}){
 try{
  if(!["x", "z", "radius"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(['tick','delay','duration'].some(k=>k in d&&(!Number.isInteger(d[k])||d[k]<0))||d.duration===0||d.radius<0||d.initial<0)throw Error();
  return exposure(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
