function parabola({phase}){
 return {height:4*phase*(1-phase)};
}
function blast({radius}){
 return {power:1-radius*radius};
}
function mortar(d){
 return {...parabola(d),...blast(d)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  if(!Number.isFinite(d.radius)||d.radius<0||d.radius>1)throw Error();
  return mortar(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
