function sweep({x,y,dx,dy,r,shots}){
 const hits=[],near=[];
 for(let i=0;i<shots.length;i++){
  const b=shots[i],u=b.x-x,v=b.y-y,a=b.dx-dx,c=b.dy-dy;
  const t=Math.min(1,Math.max(0,-(a*u+c*v)/(a*a+c*c||1)));
  const gap=Math.hypot(u+a*t,v+c*t)-r-b.r;
  if(gap<=0)hits.push(i);
  else if(gap<16&&!b.used)near.push(i);
 }
 return {hits,near};
}
function capacitor({charge,near,hits}){
 const gained=hits.length?0:Math.min(18,6*near.length);
 const next=Math.min(100,charge+gained);
 return {charge:next,ready:next===100,gained:next-charge};
}
function aegis(d){
 const contacts=sweep(d);
 const energy=capacitor({...contacts,charge:d.charge});
 return {...contacts,...energy,damage:contacts.hits.length&&!d.immune?1:0};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=1e6;
  const body=b=>[b.x,b.y,b.dx,b.dy,b.r].every(num)&&b.r>=0;
  if(!d||typeof d!=='object')throw Error();
  if(!body(d)||!Array.isArray(d.shots)||d.shots.length>2048||!d.shots.every(body))throw Error();
  if(!num(d.charge)||d.charge<0||d.charge>100)throw Error();
  return aegis(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
