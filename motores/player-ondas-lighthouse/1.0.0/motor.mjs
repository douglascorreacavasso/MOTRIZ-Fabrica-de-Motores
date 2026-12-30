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
function exits(d){
 const safe=[];
 for(let i=0;i<=16;i++){
  const dx=i===16?0:Math.cos(i*Math.PI/8)*d.range;
  const dy=i===16?0:Math.sin(i*Math.PI/8)*d.range;
  if(d.x+dx<12||d.y+dy<148||d.x+dx>628||d.y+dy>708)continue;
  const c=sweep({...d,dx,dy});
  if(!c.hits.length)safe.push({dx,dy,graze:c.near.length});
 }
 return {safe};
}
function tempo({count,life,phase}){
 const load=(17-count)/17;
 const delay=Math.max(.32,.7+.48*load+(life===1?.22:0)-phase*.11);
 return {delay,thin:count<4,speed:Math.round((135+phase*28)*(1-.25*load))};
}
function lighthouse(d){
 const {safe}=exits(d);
 const beat=tempo({count:safe.length,life:d.life,phase:d.phase});
 safe.sort((a,b)=>a.graze-b.graze||Math.abs(d.x+a.dx-320)-Math.abs(d.x+b.dx-320));
 return {...beat,count:safe.length,guide:safe[0]||null};
}
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=1e6;
  const body=b=>[b.x,b.y,b.dx,b.dy,b.r].every(num)&&b.r>=0;
  if(!d||typeof d!=='object')throw Error();
  if(!body(d)||!Array.isArray(d.shots)||d.shots.length>2048||!d.shots.every(body))throw Error();
  if(!num(d.range)||d.range<0)throw Error();
  if(![0,1,2].includes(d.phase)||!num(d.life)||d.life<1)throw Error();
  return lighthouse(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
