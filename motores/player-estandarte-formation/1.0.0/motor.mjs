function formation({allies}){
 const roles=new Set(allies.map(a=>a.role));
 const guards=allies.filter(a=>a.role===0).length;
 return {armor:guards>=2?3:0,power:roles.size>=3?4:0,types:roles.size};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&x>=0&&x<=10000;
  const unit=a=>[a.x,a.y,a.hp,a.max,a.atk].every(num)&&[0,1,2,3].includes(a.role)&&a.max>0&&a.hp>0&&a.hp<=a.max;const team=t=>Array.isArray(t)&&t.length&&t.length<=64&&t.every(unit);
  if(!team(d.allies))throw Error();
  return formation(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
