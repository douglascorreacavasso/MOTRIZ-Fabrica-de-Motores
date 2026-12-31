function formation({allies}){
 const roles=new Set(allies.map(a=>a.role));
 const guards=allies.filter(a=>a.role===0).length;
 return {armor:guards>=2?3:0,power:roles.size>=3?4:0,types:roles.size};
}
function priority({self,foes}){
 let target=-1,score=Infinity;
 foes.forEach((e,i)=>{
  const dist=Math.abs(self.x-e.x)+Math.abs(self.y-e.y);
  const cost=dist*10+(e.role===0?-4:0)+e.hp/e.max*3-(self.role===3&&e.role===2?14:0);
  if(cost<score){target=i;score=cost}
 });
 return {target};
}
function banner(d){
 const {armor,power,types}=formation(d),{target}=priority(d);
 const foe=d.foes[target];
 const range=Math.abs(foe.x-d.self.x)+Math.abs(foe.y-d.self.y);
 const damage=Math.max(1,d.self.atk+power-d.defense-(foe.role===0?4:0));
 return {armor,power,types,target,range,damage};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&x>=0&&x<=10000;
  const unit=a=>[a.x,a.y,a.hp,a.max,a.atk].every(num)&&[0,1,2,3].includes(a.role)&&a.max>0&&a.hp>0&&a.hp<=a.max;const team=t=>Array.isArray(t)&&t.length&&t.length<=64&&t.every(unit);
  if(!team(d.allies))throw Error();
  if(!unit(d.self)||!team(d.foes))throw Error();
  if(!num(d.defense))throw Error();
  return banner(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
