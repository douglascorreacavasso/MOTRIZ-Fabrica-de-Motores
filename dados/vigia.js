'use strict';
// Closed grid corners block diagonal light. Coordinates are flat cell indices.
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
function suspicion({alert,visible,heard,hidden,close}){
 const value=close?100:alert+(visible&&!hidden?54:heard?16:-24);
 return {alert:Math.min(100,Math.max(0,value)),caught:value>=100};
}
function sentry(d){
 const {visible}=sight(d),{heard}=echo(d);
 return {visible,heard,...suspicion({...d,visible,heard,close:d.from===d.to})};
}
function tracker(d){
 const {visible,heard,alert,caught}=sentry(d);
 const notice=visible&&!d.hidden||heard;
 const memory=notice?3:Math.max(0,d.memory-1);
 const target=notice?d.to:memory?d.last:d.post;
 const {step}=path({...d,to:target});
 return {alert,caught,step: caught?d.from:step,memory,target,visible,heard};
}
if(typeof module==='object')module.exports={sight,path,echo,suspicion,sentry,tracker};
