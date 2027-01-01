function seam({edge,tension}){
 return {ridge:edge*(1-.3*tension),fold:tension*.7};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.edge)||d.edge<0||d.edge>1)throw Error();
  if(!Number.isFinite(d.tension)||d.tension<0||d.tension>1)throw Error();
  return seam(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
