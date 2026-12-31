function sight({map,from,to,face,range}){
 const w=map[0].length;
 let x=from%w,y=Math.floor(from/w);
 const dx=to%w-x,dy=Math.floor(to/w)-y;
 const dot=dx*face[0]+dy*face[1],r2=dx*dx+dy*dy;
 if(from===to)return {visible:true};
 if(dot<=0||2*dot*dot<r2||r2>range*range)return {visible:false};
 const sx=Math.sign(dx),sy=Math.sign(dy),wall=(x,y)=>map[y][x]==='#';
 let a=1,b=1;
 while(y*w+x!==to){
  const t=a*Math.abs(dy)-b*Math.abs(dx);
  if(!t&&(wall(x+sx,y)||wall(x,y+sy)))return {visible:false};
  if(t<=0){x+=sx;a+=2}
  if(t>=0){y+=sy;b+=2}
  if(wall(x,y))return {visible:false};
 }
 return {visible:true};
}
export function executar({dados:d}={}){
 try{
  const w=d.map[0].length;
  if(!Array.isArray(d.map)||d.map.length>48||w<2||w>48||!d.map.every(s=>typeof s==='string'&&s.length===w))throw Error();
  const cell=i=>Number.isInteger(i)&&i>=0&&i<w*d.map.length&&d.map[Math.floor(i/w)][i%w]!=='#';
  const num=x=>Number.isFinite(x)&&x>=0&&x<=100;
  if(!cell(d.from)||!cell(d.to))throw Error();
  if(!num(d.range)||!Array.isArray(d.face)||!['1,0','0,1','-1,0','0,-1'].includes(d.face.join(',')))throw Error();
  return sight(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
