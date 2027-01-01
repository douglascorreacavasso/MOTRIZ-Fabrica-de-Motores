function labial({pain,focus,joy}){
 return {gap:Math.min(1,.85*pain+.18*focus+.17*joy),corner:joy-.65*pain,flare:.2*focus+.5*pain};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.pain)||d.pain<0||d.pain>1)throw Error();
  if(!Number.isFinite(d.focus)||d.focus<0||d.focus>1)throw Error();
  if(!Number.isFinite(d.joy)||d.joy<0||d.joy>1)throw Error();
  return labial(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
