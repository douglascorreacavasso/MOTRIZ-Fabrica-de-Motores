function available({state,need,bit}){
 const missing=need&~state;
 return {missing,ready:!missing&&!(state&bit)};
}
function grant({state,bit}){
 return {next:state|bit};
}
function discovery(d){
 const {missing,ready}=available(d);
 return {missing,ready,next:ready?grant(d).next:d.state};
}
export function executar({dados:d}={}){
 try{
  const valid=x=>Number.isInteger(x)&&x>=0&&x<4096;
  if(!["state", "bit", "need"].every(k=>valid(d[k])))throw Error();
  if(!d.bit||(d.bit&(d.bit-1)))throw Error();
  return discovery(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
