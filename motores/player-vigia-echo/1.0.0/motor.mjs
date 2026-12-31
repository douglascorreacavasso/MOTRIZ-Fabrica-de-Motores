function path({map,from,to}){
 const w=map[0].length,queue=[from],prev=new Map([[from,null]]);
 for(let j=0;j<queue.length;j++){
  const u=queue[j];
  if(u===to){
   let step=u,distance=0;
   for(let k=u;k!==from;k=prev.get(k)){step=k;distance++}
   return {distance,step};
  }
  for(const v of [u-w,u+1,u+w,u-1]){
   if(v<0||v>=w*map.length||prev.has(v)||Math.abs(v%w-u%w)>1||map[Math.floor(v/w)][v%w]==='#')continue;
   prev.set(v,u);queue.push(v);
  }
 }
 return {distance:-1,step:from};
}
function echo(d){
 const {distance}=path(d);
 return {heard:d.noise>0&&distance>=0&&distance<=d.noise,distance};
}
export function executar({dados:d}={}){
 try{
  const w=d.map[0].length;
  if(!Array.isArray(d.map)||d.map.length>48||w<2||w>48||!d.map.every(s=>typeof s==='string'&&s.length===w))throw Error();
  const cell=i=>Number.isInteger(i)&&i>=0&&i<w*d.map.length&&d.map[Math.floor(i/w)][i%w]!=='#';
  const num=x=>Number.isFinite(x)&&x>=0&&x<=100;
  if(!cell(d.from)||!cell(d.to))throw Error();
  if(!num(d.noise))throw Error();
  return echo(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
