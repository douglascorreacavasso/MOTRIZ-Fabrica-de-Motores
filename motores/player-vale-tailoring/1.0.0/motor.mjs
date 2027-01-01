function textile({warp,weft}){
 return {height:.65*warp+.35*weft,rough:.74+.16*weft};
}
function seam({edge,tension}){
 return {ridge:edge*(1-.3*tension),fold:tension*.7};
}
function tailoring(d){
 const a=textile(d),b=seam(d);
 return {...a,...b,relief:a.height*.6+b.ridge*.4};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.warp)||d.warp<0||d.warp>1)throw Error();
  if(!Number.isFinite(d.weft)||d.weft<0||d.weft>1)throw Error();
  if(!Number.isFinite(d.edge)||d.edge<0||d.edge>1)throw Error();
  if(!Number.isFinite(d.tension)||d.tension<0||d.tension>1)throw Error();
  return tailoring(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
