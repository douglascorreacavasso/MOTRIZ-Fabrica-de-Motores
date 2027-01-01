function motionBudget({reduced,load}){
 return {count:reduced?0:Math.max(3,12-Math.floor(load*9))};
}
function sparkPath({seed,phase,radius}){
 const theta=seed*2.399963,r=radius*(1-(1-phase)**3)*(.56+(seed%5)*.11);
 return {x:Math.cos(theta)*r,y:Math.sin(theta)*r+radius*phase*phase*.24,alpha:1-phase};
}
function feedbackBurst(d){
 const {count}=motionBudget(d);
 return {count,points:Array.from({length:count},(_,seed)=>sparkPath({...d,seed}))};
}
export function executar({dados:d}={}){
 try{
  if(!["reduced", "load", "phase", "radius"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(d.reduced<0||d.reduced>1)throw Error();
  if(d.load<0||d.load>1)throw Error();
  if(d.phase<0||d.phase>1)throw Error();
  if(d.radius<0||d.radius>4096)throw Error();
  if(['large','rgb','reduced'].some(k=>k in d&&!Number.isInteger(d[k])))throw Error();
  return feedbackBurst(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
