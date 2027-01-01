function sparkPath({seed,phase,radius}){
 const theta=seed*2.399963,r=radius*(1-(1-phase)**3)*(.56+(seed%5)*.11);
 return {x:Math.cos(theta)*r,y:Math.sin(theta)*r+radius*phase*phase*.24,alpha:1-phase};
}
export function executar({dados:d}={}){
 try{
  if(!["seed", "phase", "radius"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(d.phase<0||d.phase>1)throw Error();
  if(d.radius<0||d.radius>4096)throw Error();
  if(d.seed<0||d.seed>4096)throw Error();
  if(['large','rgb','reduced'].some(k=>k in d&&!Number.isInteger(d[k])))throw Error();
  return sparkPath(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
