function articulation({elapsed,units}){
 const i=Math.floor(elapsed*11);
 const speaking=i<units;
 const gap=i%23>=20;
 const jaw=speaking&&!gap?Math.sin(Math.PI*(elapsed*11-i))*(.58+.38*Math.sin(i*2.7)):0;
 return {speaking,jaw};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.elapsed)||d.elapsed<0||d.elapsed>100000000.0)throw Error();
  if(!Number.isInteger(d.units)||d.units<0||d.units>2000)throw Error();
  return articulation(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
