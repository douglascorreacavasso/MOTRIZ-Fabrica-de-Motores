function neckFit({build}){
 return {rx:76+6*build,rz:84+6*build};
}
function throatDrop({front}){
 return {drop:40*front*front+12*front**12};
}
function collarFit(d){
 const a=neckFit(d),b=throatDrop(d);
 return {...a,...b,y:-136-b.drop};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.build)||d.build<0||d.build>1)throw Error();
  if(!Number.isFinite(d.front)||d.front<0||d.front>1)throw Error();
  return collarFit(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
