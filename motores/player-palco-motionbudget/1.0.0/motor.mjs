function motionBudget({reduced,load}){
 return {count:reduced?0:Math.max(3,12-Math.floor(load*9))};
}
export function executar({dados:d}={}){
 try{
  if(!["reduced", "load"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(d.reduced<0||d.reduced>1)throw Error();
  if(d.load<0||d.load>1)throw Error();
  if(['large','rgb','reduced'].some(k=>k in d&&!Number.isInteger(d[k])))throw Error();
  return motionBudget(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
