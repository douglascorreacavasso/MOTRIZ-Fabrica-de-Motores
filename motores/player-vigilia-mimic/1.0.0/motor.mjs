function lidArc({blink,pain,alarm}){
 const aperture=(1-blink)*(1-.66*pain);
 return {top:aperture*(6+2*alarm),bottom:aperture*(3-.9*pain)};
}
function lipArc({joy,pain,alarm}){
 return {lift:5*joy-3*pain,tension:alarm*(1-joy),part:1+pain*5+alarm*2};
}
function mimic(d){
 const a=lidArc(d),b=lipArc(d);
 return {...a,...b,fold:(a.top+a.bottom)*.18+d.joy*2,arch:d.alarm*4-d.pain*3};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.blink)||d.blink<0||d.blink>1)throw Error();
  if(!Number.isFinite(d.pain)||d.pain<0||d.pain>1)throw Error();
  if(!Number.isFinite(d.alarm)||d.alarm<0||d.alarm>1)throw Error();
  if(!Number.isFinite(d.joy)||d.joy<0||d.joy>1)throw Error();
  return mimic(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
