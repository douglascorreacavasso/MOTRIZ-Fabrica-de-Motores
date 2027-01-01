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
export function executar({dados:d}={}){
 try{
  const valid=x=>Number.isInteger(x)&&x>=0&&x<4096;
  if(!["state", "goal"].every(k=>valid(d[k])))throw Error();
  if(!Array.isArray(d.needs)||!d.needs.length||d.needs.length>10||!d.needs.every(valid)||!d.goal)throw Error();
  return routes(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
