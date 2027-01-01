function hintLevel({requests}){
 return {level:Math.min(2,requests)};
}
export function executar({dados:d}={}){
 try{
  const valid=x=>Number.isInteger(x)&&x>=0&&x<4096;
  if(!["requests"].every(k=>valid(d[k])))throw Error();
  return hintLevel(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
