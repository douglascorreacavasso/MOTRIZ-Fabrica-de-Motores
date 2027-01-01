function lipArc({joy,pain,alarm}){
 return {lift:5*joy-3*pain,tension:alarm*(1-joy),part:1+pain*5+alarm*2};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.pain)||d.pain<0||d.pain>1)throw Error();
  if(!Number.isFinite(d.alarm)||d.alarm<0||d.alarm>1)throw Error();
  if(!Number.isFinite(d.joy)||d.joy<0||d.joy>1)throw Error();
  return lipArc(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
