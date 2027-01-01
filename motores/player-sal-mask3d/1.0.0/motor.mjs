function orbital({blink,pain,focus}){
 return {open:(1-blink)*(1-.63*pain-.21*focus),slant:.4*focus-.27*pain};
}
function labial({pain,focus,joy}){
 return {gap:Math.min(1,.85*pain+.18*focus+.17*joy),corner:joy-.65*pain,flare:.2*focus+.5*pain};
}
function mask3d(d){
 const a=orbital(d),b=labial(d);
 return {...a,...b,chin:b.gap*.009,cheek:d.joy*.004+d.pain*.002};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.blink)||d.blink<0||d.blink>1)throw Error();
  if(!Number.isFinite(d.pain)||d.pain<0||d.pain>1)throw Error();
  if(!Number.isFinite(d.focus)||d.focus<0||d.focus>1)throw Error();
  if(!Number.isFinite(d.joy)||d.joy<0||d.joy>1)throw Error();
  return mask3d(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
