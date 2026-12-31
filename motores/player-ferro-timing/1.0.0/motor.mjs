function timing({guard,dash,energy}){
 if(dash>0)return {response:'evade',cost:0};
 if(guard>=0&&guard<10&&energy>=5)return {response:'parry',cost:5};
 return guard>=0&&energy>=16?{response:'block',cost:16}:{response:'hit',cost:0};
}
export function executar({dados:d}={}){
 try{
  if(!["guard", "dash", "energy"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.dash<0||d.dash>10000)throw Error();
  if(d.energy<0||d.energy>10000)throw Error();
  return timing(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
