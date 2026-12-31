function priority({self,foes}){
 let target=-1,score=Infinity;
 foes.forEach((e,i)=>{
  const dist=Math.abs(self.x-e.x)+Math.abs(self.y-e.y);
  const cost=dist*10+(e.role===0?-4:0)+e.hp/e.max*3-(self.role===3&&e.role===2?14:0);
  if(cost<score){target=i;score=cost}
 });
 return {target};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&x>=0&&x<=10000;
  const unit=a=>[a.x,a.y,a.hp,a.max,a.atk].every(num)&&[0,1,2,3].includes(a.role)&&a.max>0&&a.hp>0&&a.hp<=a.max;const team=t=>Array.isArray(t)&&t.length&&t.length<=64&&t.every(unit);
  if(!unit(d.self)||!team(d.foes))throw Error();
  return priority(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
