'use strict';
function available({state,need,bit}){
 const missing=need&~state;
 return {missing,ready:!missing&&!(state&bit)};
}
function grant({state,bit}){
 return {next:state|bit};
}
function discovery(d){
 const {missing,ready}=available(d);
 return {missing,ready,next:ready?grant(d).next:d.state};
}
function routes({state,needs,goal}){
 const queue=[{mask:state,path:[]}],seen=new Set([state]);
 let path=null;
 for(let i=0;i<queue.length;i++){
  const node=queue[i];
  if((node.mask&goal)===goal){if(path===null)path=node.path;continue}
  for(let j=0;j<needs.length;j++){
   const bit=1<<j,next=node.mask|bit;
   if(seen.has(next)||(needs[j]&node.mask)!==needs[j])continue;
   seen.add(next);queue.push({mask:next,path:node.path.concat(j)});
  }
 }
 return {solvable:path!==null,path:path||[],states:seen.size};
}
function hintLevel({requests}){
 return {level:Math.min(2,requests)};
}
function guide(d){
 const r=routes(d);
 return {solvable:r.solvable,steps:r.path.length,action:r.path[0]??-1,...hintLevel(d)};
}
if(typeof module==='object')module.exports={available,grant,discovery,routes,hintLevel,guide};
