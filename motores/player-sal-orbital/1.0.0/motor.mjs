function orbital({blink,pain,focus}){
 return {open:(1-blink)*(1-.63*pain-.21*focus),slant:.4*focus-.27*pain};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.blink)||d.blink<0||d.blink>1)throw Error();
  if(!Number.isFinite(d.pain)||d.pain<0||d.pain>1)throw Error();
  if(!Number.isFinite(d.focus)||d.focus<0||d.focus>1)throw Error();
  return orbital(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
