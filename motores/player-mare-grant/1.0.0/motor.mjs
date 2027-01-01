function grant({state,bit}){
 return {next:state|bit};
}
export function executar({dados:d}={}){
 try{
  const valid=x=>Number.isInteger(x)&&x>=0&&x<4096;
  if(!["state", "bit"].every(k=>valid(d[k])))throw Error();
  if(!d.bit||(d.bit&(d.bit-1)))throw Error();
  return grant(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
