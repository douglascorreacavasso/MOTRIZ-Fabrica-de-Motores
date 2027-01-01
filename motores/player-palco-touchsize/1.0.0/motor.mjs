function touchSize({width,height,large}){
 const compact=width<620||height<510;
 return {compact,size:(compact?44:48)+large*4};
}
export function executar({dados:d}={}){
 try{
  if(!["width", "height", "large"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(d.width<0||d.width>50000)throw Error();
  if(d.height<0||d.height>50000)throw Error();
  if(d.large<0||d.large>1)throw Error();
  if(['large','rgb','reduced'].some(k=>k in d&&!Number.isInteger(d[k])))throw Error();
  return touchSize(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
