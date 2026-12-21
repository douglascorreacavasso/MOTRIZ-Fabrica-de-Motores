// Sampled rigid surface-intersection screening, not continuous collision detection.
import {connectorMotion} from './connector-motion.mjs';
import {assemblyReport,validAssembly,resolveAssemblyStepMotion} from './assembly-core.mjs';
const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const box=ps=>{const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];for(const p of ps)for(let i=0;i<3;i++){lo[i]=Math.min(lo[i],p[i]);hi[i]=Math.max(hi[i],p[i]);}return {lo,hi};};
const overlap=(a,b,e)=>a.lo.every((v,i)=>v<=b.hi[i]+e&&b.lo[i]<=a.hi[i]+e);
function mesh(buf){
 if(!buf||!buf.length||buf.length%9||buf.length>180000||!buf.every(Number.isFinite))throw Error('Triagem: malha inválida ou acima de 20 mil triângulos.');
 const out=[];for(let i=0;i<buf.length;i+=9)out.push([0,3,6].map(j=>Array.from(buf.slice(i+j,i+j+3))));return out;
}
function tri(p){const edges=p.map((v,i)=>sub(p[(i+1)%3],v)),normal=cross(edges[0],edges[1]);return {p,edges,normal,b:box(p)};}
function tree(items){
 const b=box(items.flatMap(t=>[t.b.lo,t.b.hi]));
 if(items.length<=4)return {b,items};
 const k=[0,1,2].sort((i,j)=>(b.hi[j]-b.lo[j])-(b.hi[i]-b.lo[i]))[0];
 items.sort((a,b)=>a.b.lo[k]+a.b.hi[k]-b.b.lo[k]-b.b.hi[k]);const m=items.length>>1;
 return {b,left:tree(items.slice(0,m)),right:tree(items.slice(m))};
}
// Triangle separating-axis test, with extra in-plane axes for coplanar triangles.
// Return 0 separated, 1 possible contact, 2 transverse crossing candidate.
function relation(a,b,e){
 const na=Math.hypot(...a.normal),nb=Math.hypot(...b.normal);
 if(na<1e-12||nb<1e-12)return 1;
 const axes=[a.normal,b.normal,...a.edges.flatMap(u=>b.edges.map(v=>cross(u,v))),...a.edges.map(u=>cross(a.normal,u)),...b.edges.map(u=>cross(b.normal,u))];
 const base=a.p[0],A=a.p.map(p=>sub(p,base)),B=b.p.map(p=>sub(p,base));
 for(const ax of axes){const len=Math.hypot(...ax);if(len<1e-12)continue;const n=ax.map(v=>v/len),x=A.map(p=>dot(p,n)),y=B.map(p=>dot(p,n));
  if(Math.max(...x)<Math.min(...y)-e||Math.max(...y)<Math.min(...x)-e)return 0;
 }
 const distances=(p,t,l)=>p.map(v=>dot(sub(v,t.p[0]),t.normal)/l);
 const straddle=d=>Math.min(...d)<-e&&Math.max(...d)>e;
 return straddle(distances(a.p,b,nb))&&straddle(distances(b.p,a,na))?2:1;
}
// Edge-closed consistently oriented soups only; representatives of each connected shell.
function shellPoints(ts){
 const key=p=>p.join(','),edges=new Map(),vertices=new Map(),parent=ts.map((_,i)=>i);
 function root(i){while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;}
 function join(a,b){a=root(a);b=root(b);if(a!==b)parent[b]=a;}
 for(const [i,t] of ts.entries()){
  const ks=t.map(key);if(new Set(ks).size!==3||Math.hypot(...cross(sub(t[1],t[0]),sub(t[2],t[0])))<1e-12)return null;
  for(const k of ks){if(vertices.has(k))join(i,vertices.get(k));else vertices.set(k,i);}
  for(let j=0;j<3;j++){const a=ks[j],b=ks[(j+1)%3],k=a<b?a+'|'+b:b+'|'+a,entry=edges.get(k)||[0,0];entry[0]++;entry[1]+=a<b?1:-1;edges.set(k,entry);}
 }
 if([...edges.values()].some(([count,dir])=>count!==2||dir!==0))return null;
 const reps=new Map();for(let i=0;i<ts.length;i++)reps.set(root(i),ts[i][0]);return [...reps.values()];
}
const rayDirs=[[1,.371,.619],[-.217,1,.483],[.537,-.291,1]].map(d=>{const n=Math.hypot(...d);return d.map(v=>v/n);});
function inside(p,root,e,tick){
 if(!p.every((v,i)=>v>root.b.lo[i]+e&&v<root.b.hi[i]-e))return false;
 const votes=[];
 for(const dir of rayDirs){
  let hits=0,ambiguous=false;
  function rayBox(b){let lo=0,hi=Infinity;for(let i=0;i<3;i++){let x=(b.lo[i]-e-p[i])/dir[i],y=(b.hi[i]+e-p[i])/dir[i];if(x>y)[x,y]=[y,x];lo=Math.max(lo,x);hi=Math.min(hi,y);if(hi<lo)return false;}return true;}
  function visit(node){
   tick();if(!rayBox(node.b))return;
   if(!node.items){visit(node.left);visit(node.right);return;}
   for(const t of node.items){tick();if(!rayBox(t.b))continue;
    const u=sub(t.p[1],t.p[0]),v=sub(t.p[2],t.p[0]),h=cross(dir,v),det=dot(u,h);
    if(Math.abs(det)<1e-12)continue;
    const q=sub(p,t.p[0]),a=dot(q,h)/det,k=cross(q,u),b=dot(dir,k)/det,d=dot(v,k)/det;
    if(a< -1e-9||b< -1e-9||a+b>1+1e-9||d< -e)continue;
    if(d<=e||Math.min(a,b,1-a-b)<1e-9){ambiguous=true;continue;}hits++;
   }
  }
  visit(root);if(!ambiguous)votes.push(hits%2===1);
 }
 return votes.length>=2&&votes.every(v=>v===votes[0])?votes[0]:null;
}
function transformBox(b,co,si,d){
 const c=b.lo.map((v,i)=>(v+b.hi[i])/2),h=b.lo.map((v,i)=>(b.hi[i]-v)/2);
 const p=[co*c[0]-si*c[1]+d[0],si*c[0]+co*c[1]+d[1],c[2]+d[2]],q=[Math.abs(co)*h[0]+Math.abs(si)*h[1],Math.abs(si)*h[0]+Math.abs(co)*h[1],h[2]];
 return {lo:p.map((v,i)=>v-q[i]),hi:p.map((v,i)=>v+q[i])};
}
// Per-task LRU bounded by triangle count, not measured JS heap size.
function preparedMeshes(limit=60000){
 const cache=new Map();let triangles=0,hits=0,builds=0;
 return {get(buf){if(cache.has(buf)){const v=cache.get(buf);cache.delete(buf);cache.set(buf,v);hits++;return v;}
  const a=mesh(buf),v={tree:tree(a.map(tri)),points:shellPoints(a),count:a.length};builds++;
  while(cache.size&&triangles+v.count>limit){const k=cache.keys().next().value;triangles-=cache.get(k).count;cache.delete(k);}
  if(v.count<=limit){cache.set(buf,v);triangles+=v.count;}return v;},
  stats(){return {bvhHits:hits,bvhBuilds:builds,bvhCachedTriangles:triangles};}};
}
export function screenAssemblyPath(result,options={}){
 return screenPath(result,options,preparedMeshes());
}
function screenPath(result,{samples=41,tolerance=1e-4,budget=600000,onProgress}={},prepared,previous=null){
 if(!Number.isInteger(samples)||samples<2||samples>201||!Number.isFinite(tolerance)||tolerance<1e-7||tolerance>.01||!Number.isInteger(budget)||budget<1||budget>2000000)throw Error('Configuração de triagem inválida.');
 const a=prepared.get(result.baixo),b=prepared.get(result.cima),moving=a.tree,fixed=b.tree,ap=a.points,bp=b.points,frames=previous?previous.frames.slice():[];
 const progress=[...new Set([...Array.from({length:samples},(_,i)=>i/(samples-1)),...(result.type==='bayonet'?[.7]:[])])].sort((a,b)=>a-b);
 let checks=0;const stop={};function tick(){if(checks>=budget)throw stop;checks++;}
 onProgress?.({done:frames.length,total:progress.length,unit:'positions'});
 for(const t of progress.slice(frames.length)){
  const pose=connectorMotion(result,t),co=Math.cos(pose.angle),si=Math.sin(pose.angle),d=pose.translation;
  const forward=([x,y,z])=>[co*x-si*y+d[0],si*x+co*y+d[1],z+d[2]];
  const inverse=([x,y,z])=>[co*(x-d[0])+si*(y-d[1]),-si*(x-d[0])+co*(y-d[1]),z-d[2]];
  const bounds=new Map(),transformed=new Map();
  function moved(node){if(!bounds.has(node))bounds.set(node,transformBox(node.b,co,si,d));return bounds.get(node);}
  function movedTri(item){if(!transformed.has(item))transformed.set(item,tri(item.p.map(forward)));return transformed.get(item);}
  let hit=0;
  function visit(x,y){
   tick();if(!overlap(moved(x),y.b,tolerance))return;
   if(x.items&&y.items){
    for(const i of x.items){const p=movedTri(i);if(!overlap(p.b,y.b,tolerance))continue;for(const j of y.items){tick();if(!overlap(p.b,j.b,tolerance))continue;hit=Math.max(hit,relation(p,j,tolerance));if(hit===2)return;}}return;
   }
   const volume=o=>o.hi.reduce((v,n,i)=>v*Math.max(n-o.lo[i],tolerance),1);
   if(!x.items&&(y.items||volume(moved(x))>=volume(y.b))){visit(x.left,y);if(hit!==2)visit(x.right,y);}
   else{visit(x,y.left);if(hit!==2)visit(x,y.right);}
  }
  try{
   visit(moving,fixed);
   let containment=false,unknown=false;
   if(!hit&&overlap(moved(moving),fixed.b,tolerance)){
    if(!ap||!bp)unknown=true;
    else{
     for(const p of ap){const v=inside(forward(p),fixed,tolerance,tick);if(v===true){containment=true;break;}if(v===null)unknown=true;}
     if(!containment)for(const p of bp){const v=inside(inverse(p),moving,tolerance,tick);if(v===true){containment=true;break;}if(v===null)unknown=true;}
    }
   }
   frames.push({progress:t,status:hit===2?'crossing':hit===1?'contact':containment?'containment':unknown?'indeterminate':'no-surface-hit'});
  }catch(e){if(e===stop)break;throw e;}
  onProgress?.({done:frames.length,total:progress.length,unit:'positions'});
 }
 return {frames,requested:progress.length,checks,complete:frames.length===progress.length,firstCrossing:frames.find(f=>f.status==='crossing')?.progress??null,firstContainment:frames.find(f=>f.status==='containment')?.progress??null,contained:frames.filter(f=>f.status==='containment').length,indeterminate:frames.filter(f=>f.status==='indeterminate').length,contacts:frames.filter(f=>f.status==='contact').length,clear:frames.filter(f=>f.status==='no-surface-hit').length};
}

// All meshes must already be aligned in the connector's final local plane frame.
// Move the entire left group with the exact same rigid pose; never compare members of one group.
export function screenAssemblyGroups(result,moving,fixed,{samples=41,tolerance=1e-4,budget=2000000,onProgress}={}){
 if(!Array.isArray(moving)||!Array.isArray(fixed)||!moving.length||!fixed.length||moving.length+fixed.length>32||moving.length*fixed.length>64)throw Error('Triagem de grupos: máximo de 32 peças e 64 pares cruzados.');
 if(!Number.isInteger(samples)||samples<2||samples>201||!Number.isFinite(tolerance)||tolerance<1e-7||tolerance>.01||!Number.isInteger(budget)||budget<1||budget>2000000)throw Error('Configuração de triagem inválida.');
 connectorMotion(result,0);
 const members=[...moving,...fixed],ids=new Set();let total=0;
 for(const p of members){
  if(!p||typeof p.id!=='string'||!p.id.trim()||ids.has(p.id))throw Error('Identificador de peça inválido ou duplicado.');
  ids.add(p.id);
  const b=p.mesh;if(!b||!b.length||b.length%9||b.length>180000||!b.every(Number.isFinite))throw Error('Malha de '+p.id+' inválida ou acima de 20 mil triângulos.');
  total+=b.length/9;
 }
 if(total>200000)throw Error('Triagem de grupos: máximo de 200 mil triângulos no total.');
 const count=moving.length*fixed.length,pairs=[],pending=[],prepared=preparedMeshes();
 let checks=0,index=0,resumedPairs=0,resumedPositions=0;
 onProgress?.({done:0,total:count,unit:'pairs'});
 for(const a of moving)for(const b of fixed){
  const quota=Math.ceil((budget-checks)/(count-index++));
  if(!quota){pairs.push({moving:a.id,fixed:b.id,skipped:true,complete:false,firstCrossing:null,firstContainment:null});onProgress?.({done:pairs.length,total:count,unit:'pairs'});continue;}
  const input={...result,baixo:a.mesh,cima:b.mesh},q=screenPath(input,{samples,tolerance,budget:quota},prepared);
  checks+=q.checks;pairs.push({moving:a.id,fixed:b.id,...q});if(!q.complete)pending.push({index:pairs.length-1,input});onProgress?.({done:pairs.length,total:count,unit:'pairs'});
 }
 // Use only unused budget. Interrupted position restarts; prior checks remain charged.
 for(let i=0;i<pending.length&&checks<budget;i++){
  const p=pending[i],old=pairs[p.index],quota=Math.ceil((budget-checks)/(pending.length-i));
  if(!quota)break;
  const q=screenPath(p.input,{samples,tolerance,budget:quota},prepared,old);
  checks+=q.checks;resumedPairs++;resumedPositions+=q.frames.length-old.frames.length;
  pairs[p.index]={moving:old.moving,fixed:old.fixed,...q,checks:old.checks+q.checks};
 }
 const findings=pairs.flatMap(p=>[['crossing',p.firstCrossing],['containment',p.firstContainment]].filter(([,t])=>t!==null).map(([type,progress])=>({moving:p.moving,fixed:p.fixed,type,progress}))).sort((a,b)=>a.progress-b.progress);
 return {pairs,findings,checks,complete:pairs.every(p=>p.complete),completed:pairs.filter(p=>p.complete).length,requested:count,indeterminate:pairs.some(p=>p.skipped||p.indeterminate>0),resumedPairs,resumedPositions,...prepared.stats()};
}

// Geometry screening for existing structural alternatives, using saved local trajectory records.
// For female-moving insertion, apply the male motion to the obstacle instead (relative equivalence).
export function screenAssemblySequences(rows,alternatives,{samples=21,budget=2000000,tolerance=1e-4,onProgress}={}){
 if(!Array.isArray(rows)||!rows.length||rows.length>32||!Array.isArray(alternatives)||!alternatives.length||alternatives.length>10||!Number.isInteger(samples)||samples<2||samples>201||!Number.isInteger(budget)||budget<1||budget>2000000||!Number.isFinite(tolerance)||tolerance<1e-7||tolerance>.01)throw Error('Configuração de análise da sequência inválida.');
 const groups=assemblyReport(rows),byId=new Map();let total=0;
 if(groups.length!==1||groups[0].parts.length!==rows.length)throw Error('Selecione um único grupo de montagem.');
 for(const p of rows){
  const a=validAssembly(p.assembly),buf=p.mesh;
  if(byId.has(a.part)||!buf||!buf.length||buf.length%9||buf.length>180000||!buf.every(Number.isFinite))throw Error('Peça duplicada ou malha inválida: '+a.part);
  total+=buf.length/9;
  byId.set(a.part,{a,buf,eligible:p.eligible!==false&&(p.copies??1)===1});
 }
 if(total>200000)throw Error('Máximo de 200 mil triângulos na sequência.');
 const group=groups[0],count=rows.length;
 for(const a of alternatives)if(!Array.isArray(a.order)||a.order.length!==count||new Set(a.order).size!==count||a.order.some(p=>!byId.has(p)))throw Error('Ordem de montagem inválida.');
 const comparisons=alternatives.length*count*(count-1)/2,quota=comparisons?Math.floor(budget/comparisons):budget;
 const cache=new Map(),prepared=preparedMeshes(),retry=new Map();let cacheHits=0,computedPairs=0,remaining=comparisons,frameHits=0,frameBytes=0,resumedPairs=0,resumedPositions=0;
 // Per-task bounded LRU. Exact frame keys; no rounding or cross-session reuse.
 const framesCache=new Map(),frameLimit=24*1024*1024;
 const frameKey=t=>JSON.stringify([t.pivot,t.axes]);
 const motionKey=t=>JSON.stringify([t.type,t.depth,t.gap,t.slide??null,t.thread??null,t.bayonet??null]);
 function inFrame(p,t){
  const key=JSON.stringify([p.a.part,frameKey(t)]);
  if(framesCache.has(key)){const entry=framesCache.get(key);framesCache.delete(key);framesCache.set(key,entry);frameHits++;return entry;}
  const m=p.a.matrix,buf=p.buf,out=new Float64Array(buf.length);
  for(let i=0;i<buf.length;i+=3){const x=buf[i],y=buf[i+1],z=buf[i+2],v=[0,1,2].map(j=>m[j]*x+m[4+j]*y+m[8+j]*z+m[12+j]-t.pivot[j]);out.set(t.axes.map(a=>dot(a,v)),i);}
  while(framesCache.size&&frameBytes+out.byteLength>frameLimit){const k=framesCache.keys().next().value;frameBytes-=framesCache.get(k).byteLength;framesCache.delete(k);}
  if(out.byteLength<=frameLimit){framesCache.set(key,out);frameBytes+=out.byteLength;}
  return out;
 }
 let checks=0,done=0;const units=alternatives.length*count;
 onProgress?.({done,total:units,unit:'steps'});
 const reports=alternatives.map((a,index)=>{
  const placed=[],steps=[];
  for(const part of a.order){
   const current=byId.get(part),links=group.links.filter(l=>l.ends.some(e=>e.part===part)&&l.ends.some(e=>placed.includes(e.part))),step={part,status:'base',reason:null,pairs:[],checks:0};
   if(placed.length){
    step.status='inconclusive';
    if(!current.eligible||placed.some(p=>!byId.get(p).eligible))step.reason='copies-or-scale';
    else if(!links.length||links.some(l=>!l.complete||l.trajectoryStatus!=='recorded'))step.reason='missing-trajectory';
    else {
     const resolved=resolveAssemblyStepMotion(group,current.a,placed);
     if(resolved.reason)step.reason=resolved.reason;
     else{
      const t=resolved.trajectory,side=resolved.side;
      {
       const motion={...t,center:[0,0,0]};
       for(const other of placed){
        // Canonical male-relative direction, including the inverse female case.
        const male=side==='male'?part:other,female=side==='male'?other:part;
        const key=JSON.stringify([male,female,frameKey(t),motionKey(t)]);
        const available=Math.ceil((budget-checks)/Math.max(1,remaining--));
        let q=cache.get(key),reused=!!q;
        if(reused)cacheHits++;
        else if(available>0){
         const prior=retry.get(key),input={...motion,baixo:inFrame(byId.get(male),t),cima:inFrame(byId.get(female),t)};
         q=screenPath(input,{samples,tolerance,budget:available},prepared,prior);
         if(prior){resumedPairs++;resumedPositions+=q.frames.length-prior.frames.length;}
         if(q.complete)retry.delete(key);else retry.set(key,{frames:q.frames});
         checks+=q.checks;step.checks+=q.checks;computedPairs++;
         // Never reuse incomplete analyses; a later occurrence may receive a larger quota.
         if(q.complete)cache.set(key,{complete:true,positions:q.frames.length,requested:q.requested,firstCrossing:q.firstCrossing,firstContainment:q.firstContainment,indeterminate:q.indeterminate,early:q.frames.some(f=>f.status==='contact'&&f.progress<1),final:q.frames.some(f=>f.status==='contact'&&f.progress===1)});
        }
        const intended=links.some(l=>l.ends.some(e=>e.part===other));
        if(!q){step.pairs.push({other,intended,complete:false,positions:0,requested:samples+(t.type==='bayonet'&&!Array.from({length:samples},(_,i)=>i/(samples-1)).includes(.7)?1:0),firstCrossing:null,firstContainment:null,earlyContact:false,indeterminate:0,skipped:true,reused:false});continue;}
        const earlyContact=reused?(q.early||!intended&&q.final):q.frames.some(f=>f.status==='contact'&&(f.progress<1||!intended));
        step.pairs.push({other,intended,complete:q.complete,positions:reused?q.positions:q.frames.length,requested:q.requested,firstCrossing:q.firstCrossing,firstContainment:q.firstContainment,earlyContact,indeterminate:q.indeterminate,reused});
       }
       const pairs=step.pairs;
       if(pairs.some(p=>p.firstCrossing!==null||p.firstContainment!==null)){step.status='interference';step.reason='sampled-interference';}
       else if(pairs.some(p=>!p.complete||p.indeterminate)){step.reason=pairs.every(p=>p.skipped)?'budget':'incomplete-screening';}
       else if(t.type.startsWith('snap_')||pairs.some(p=>p.earlyContact)){step.status='review';step.reason='contact-or-elasticity';}
       else{step.status='sampled-clear';step.reason=null;}
       step.joint=t.joint;step.side=side;
      }
     }
    }
   }
   if(placed.length&&!step.pairs.length)remaining-=placed.length;
   steps.push(step);placed.push(part);onProgress?.({done:++done,total:units,unit:'steps'});
  }
  const counts={interference:0,inconclusive:0,review:0,'sampled-clear':0};
  for(const s of steps)if(s.status!=='base')counts[s.status]++;
  return {index,order:a.order.slice(),steps,counts,geometricValidated:false};
 });
 const ranking=reports.slice().sort((a,b)=>a.counts.interference-b.counts.interference||a.counts.inconclusive-b.counts.inconclusive||a.counts.review-b.counts.review||a.index-b.index).map(p=>p.index);
 return {reports,ranking,checks,samples,quota,cacheHits,computedPairs,frameHits,frameCacheBytes:frameBytes,resumedPairs,resumedPositions,...prepared.stats(),geometricValidated:false};
}
