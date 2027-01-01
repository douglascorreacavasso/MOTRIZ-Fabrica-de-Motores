function lidArc({blink,pain,alarm}){
 const aperture=(1-blink)*(1-.66*pain);
 return {top:aperture*(6+2*alarm),bottom:aperture*(3-.9*pain)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.blink)||d.blink<0||d.blink>1)throw Error();
  if(!Number.isFinite(d.pain)||d.pain<0||d.pain>1)throw Error();
  if(!Number.isFinite(d.alarm)||d.alarm<0||d.alarm>1)throw Error();
  return lidArc(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
