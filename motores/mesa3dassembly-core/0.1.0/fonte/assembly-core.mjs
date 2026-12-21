// Metadata only. Matrices are column-major, millimetres, like Three.js Matrix4.
const finite=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(Number.isFinite);
const id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);

// Versioned nominal trajectory in the part's own geometry coordinates (mm).
const motionTypes=['round','square','hex','taper','snap_release','snap_retained','snap_oneway','dovetail_slide','t_slot_slide','thread','bayonet','mixed'];
const trajDot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const trajCross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function checkAxes(axes){
 if(!Array.isArray(axes)||axes.length!==3||!axes.every(a=>finite(a,3))||axes.some((a,i)=>axes.some((b,j)=>Math.abs(trajDot(a,b)-(i===j?1:0))>1e-5))||trajDot(trajCross(axes[0],axes[1]),axes[2])<.99999)throw Error('Eixos de trajetória inválidos.');
}
export function validLinkTrajectory(t,profile){
 if(!t||t.version!==1||!id(t.joint)||!finite(t.pivot,3)||!motionTypes.includes(t.type)||!motionTypes.includes(profile)||profile==='mixed'||(t.type!==profile&&!(t.type==='mixed'&&['round','square','hex','taper'].includes(profile))))throw Error('Memória de trajetória inválida.');
 checkAxes(t.axes);
 for(const k of ['depth','gap','radius','pinDepth','pinRadius','wall'])if(!Number.isFinite(t[k])||t[k]<=0)throw Error('Dimensões de trajetória inválidas.');
 if(t.pinDepth>t.depth+1e-6||t.pinRadius>t.radius+1e-6)throw Error('Dimensão individual excede o conjunto.');
 const slide=['dovetail_slide','t_slot_slide'].includes(t.type),thread=t.type==='thread',bayonet=t.type==='bayonet';
 if(slide?(!['x','y'].includes(t.slide?.axis)||!Number.isFinite(t.slide?.length)||t.slide.length<=0):t.slide!==undefined)throw Error('Trajetória de trilho inválida.');
 if(thread?(!Number.isFinite(t.thread?.pitch)||t.thread.pitch<=0):t.thread!==undefined)throw Error('Trajetória de rosca inválida.');
 if(bayonet?t.bayonet?.turnDegrees!==90:t.bayonet!==undefined)throw Error('Trajetória de baioneta inválida.');
 return {version:1,joint:t.joint,type:t.type,pivot:t.pivot.slice(),axes:t.axes.map(a=>a.slice()),depth:t.depth,gap:t.gap,radius:t.radius,pinDepth:t.pinDepth,pinRadius:t.pinRadius,wall:t.wall,...(slide?{slide:{axis:t.slide.axis,length:t.slide.length}}:{}),...(thread?{thread:{pitch:t.thread.pitch}}:{}),...(bayonet?{bayonet:{turnDegrees:90}}:{})};
}
export function transformLinkTrajectory(t,profile,m){
 const q=validLinkTrajectory(t,profile);
 if(!finite(m,16)||Math.abs(m[3])+Math.abs(m[7])+Math.abs(m[11])+Math.abs(m[15]-1)>1e-8)throw Error('Transformação de trajetória inválida.');
 checkAxes([0,4,8].map(i=>m.slice(i,i+3)));
 const vector=p=>[0,1,2].map(i=>m[i]*p[0]+m[i+4]*p[1]+m[i+8]*p[2]);
 return validLinkTrajectory({...q,pivot:vector(q.pivot).map((v,i)=>v+m[12+i]),axes:q.axes.map(vector)},profile);
}
export function makeLinkTrajectory(result,item,joint,worldToPart){
 const t={version:1,joint,type:result.type,pivot:result.center,axes:result.motionAxes,depth:result.depth,gap:result.gap,radius:result.radius,pinDepth:item.depth,pinRadius:item.radius,wall:item.wall??result.wall,...(result.slide?{slide:result.slide}:{}),...(result.thread?{thread:result.thread}:{}),...(result.bayonet?{bayonet:result.bayonet}:{})};
 return transformLinkTrajectory(t,item.type??result.type,worldToPart);
}
// Compare matching records in their shared assembly reference, never their print positions.
function pairedTrajectory(ends){
 if(ends.length!==2)return 'incomplete';
 const [a,b]=ends;
 if(!a.trajectory&&!b.trajectory)return 'legacy';
 if(!a.trajectory||!b.trajectory)return 'partial';
 try{
  const x=transformLinkTrajectory(a.trajectory,a.type,a.matrix),y=transformLinkTrajectory(b.trajectory,b.type,b.matrix);
  const same=(p,q,tol)=>p.every((v,i)=>Math.abs(v-q[i])<=tol);
  const dimensions=['depth','gap','radius','pinDepth','pinRadius','wall'];
  if(x.joint!==y.joint||x.type!==y.type||!same(x.pivot,y.pivot,1e-4)||!x.axes.every((v,i)=>same(v,y.axes[i],1e-5))||!dimensions.every(k=>Math.abs(x[k]-y[k])<=1e-6)||JSON.stringify(x.slide)!==JSON.stringify(y.slide)||JSON.stringify(x.thread)!==JSON.stringify(y.thread)||JSON.stringify(x.bayonet)!==JSON.stringify(y.bayonet))return 'mismatch';
  return 'recorded';
 }catch(e){return 'mismatch';}
}

export function validAssembly(a){
 if(a==null)return null;
 if(!a||a.version!==1||!id(a.group)||!id(a.part)||!finite(a.matrix,16)||!Array.isArray(a.links)||a.links.length>128)throw Error('Metadados de montagem inválidos.');
 if(Math.abs(a.matrix[3])+Math.abs(a.matrix[7])+Math.abs(a.matrix[11])+Math.abs(a.matrix[15]-1)>1e-8)throw Error('Matriz de montagem inválida.');
 const m=a.matrix, det=m[0]*(m[5]*m[10]-m[6]*m[9])-m[4]*(m[1]*m[10]-m[2]*m[9])+m[8]*(m[1]*m[6]-m[2]*m[5]);if(!Number.isFinite(det)||Math.abs(det)<1e-10)throw Error('Matriz de montagem singular.');
 const seen=new Set();
 for(const l of a.links){if(!l||!id(l.id)||seen.has(l.id)||!['male','female'].includes(l.side)||!finite(l.anchor,3)||!Number.isFinite(l.radius)||l.radius<=0||!['round','square','hex','taper','snap_release','snap_retained','dovetail_slide','t_slot_slide','thread','bayonet','snap_oneway'].includes(l.type))throw Error('Conexão de montagem inválida.');seen.add(l.id);if(l.trajectory!==undefined)validLinkTrajectory(l.trajectory,l.type);}
 return JSON.parse(JSON.stringify(a));
}
export function classifyLink(anchorZ,radius,cutZ){
 if(![anchorZ,radius,cutZ].every(Number.isFinite)||radius<=0)throw Error('Zona de conexão inválida.');
 if(Math.abs(anchorZ-cutZ)<=radius+0.05)throw Error('O corte invade a zona protegida de um encaixe anterior. Mova o plano.');
 return anchorZ<cutZ?'low':'high';
}
export function assemblyReport(parts){
 const groups=new Map();
 for(const p of parts){const a=validAssembly(p.assembly);if(!a)continue;if(!groups.has(a.group))groups.set(a.group,{id:a.group,parts:[],links:new Map()});
  const g=groups.get(a.group);g.parts.push({id:a.part,name:String(p.name),copies:p.copies||1});
  for(const l of a.links){if(!g.links.has(l.id))g.links.set(l.id,[]);g.links.get(l.id).push({part:a.part,side:l.side,type:l.type,...(l.trajectory?{trajectory:validLinkTrajectory(l.trajectory,l.type),matrix:a.matrix.slice()}: {})});}
 }
 return [...groups.values()].map(g=>({id:g.id,parts:g.parts,links:[...g.links].map(([id,ends])=>({id,ends:ends.map(({matrix,...e})=>e),complete:ends.length===2&&ends[0].part!==ends[1].part&&ends[0].side!==ends[1].side&&ends[0].type===ends[1].type,trajectoryStatus:ends.length===2&&ends[0].part!==ends[1].part&&ends[0].side!==ends[1].side&&ends[0].type===ends[1].type?pairedTrajectory(ends):'incomplete'}))}));
}

// Join two independent groups in the reference frame of A. No scene mutations.
export function planGroupJoin(parts,aId,bId,refA,refB,newGroup,newLinks){
 if(aId===bId||!id(aId)||!id(bId)||!id(newGroup))throw Error('Selecione partes distintas.');
 const multiply=(a,b)=>Array.from({length:16},(_,i)=>{const row=i%4,col=i>>2;return [0,1,2,3].reduce((s,k)=>s+a[k*4+row]*b[col*4+k],0);});
 const rigid=m=>{
  if(!finite(m,16)||Math.abs(m[3])+Math.abs(m[7])+Math.abs(m[11])+Math.abs(m[15]-1)>1e-8)throw Error('Referencial inválido.');
  const cols=[0,4,8].map(i=>m.slice(i,i+3)),dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
  if(cols.some((a,i)=>cols.some((b,j)=>Math.abs(dot(a,b)-(i===j?1:0))>1e-5))||dot(cols[0],[cols[1][1]*cols[2][2]-cols[1][2]*cols[2][1],cols[1][2]*cols[2][0]-cols[1][0]*cols[2][2],cols[1][0]*cols[2][1]-cols[1][1]*cols[2][0]])<.99999)throw Error('A união exige referenciais rígidos, sem escala ou espelhamento.');
  return m;
 };
 const inverse=m=>{rigid(m);const a=[m[0],m[4],m[8],0,m[1],m[5],m[9],0,m[2],m[6],m[10],0,0,0,0,1];for(let i=0;i<3;i++)a[12+i]=-(a[i]*m[12]+a[4+i]*m[13]+a[8+i]*m[14]);return a;};
 rigid(refA);rigid(refB);
 const rows=parts.map(p=>({id:p.id,assembly:validAssembly(p.assembly),eligible:p.eligible!==false}));
 if(rows.some(p=>!id(p.id))||new Set(rows.map(p=>p.id)).size!==rows.length)throw Error('Identificadores de objetos inválidos.');
 const A=rows.find(p=>p.id===aId),B=rows.find(p=>p.id===bId);
 if(!A||!B)throw Error('Peça ausente.');
 if(A.assembly&&B.assembly&&A.assembly.group===B.assembly.group)throw Error('As peças já pertencem ao mesmo grupo; fechamento de ciclos não suportado.');
 const members=p=>p.assembly?rows.filter(q=>q.assembly?.group===p.assembly.group):[p];
 const left=members(A),right=members(B),all=[...left,...right],group=A.assembly?.group??B.assembly?.group??newGroup;
 if(!A.assembly&&!B.assembly&&rows.some(p=>p.assembly?.group===group))throw Error('Identificador de grupo em uso.');
 if(all.some(p=>!p.eligible))throw Error('Todos os membros dos grupos precisam estar sem cópias e com escala 100%.');
 const partId=p=>p.assembly?.part??p.id;
 if(new Set(all.map(partId)).size!==all.length)throw Error('Identificadores de partes em conflito.');
 const ids=ps=>new Set(ps.flatMap(p=>p.assembly?.links.map(l=>l.id)??[])),la=ids(left),lb=ids(right);
 if([...la].some(x=>lb.has(x)))throw Error('Identificadores de conexões em conflito entre grupos.');
 if(!Array.isArray(newLinks)||newLinks.length!==2||!newLinks.every(Array.isArray)||!newLinks[0].length||newLinks[0].length!==newLinks[1].length)throw Error('Novos vínculos inválidos.');
 const added=new Set(newLinks[0].map(l=>l.id));
 if(added.size!==newLinks[0].length||[...added].some(x=>la.has(x)||lb.has(x))||newLinks[0].some(l=>l.side!=='male'||!newLinks[1].some(q=>q.id===l.id&&q.side==='female'&&q.type===l.type)))throw Error('Novos pares incompatíveis ou identificadores em uso.');
 const root=A.assembly?multiply(rigid(A.assembly.matrix),inverse(refA)):B.assembly?multiply(rigid(B.assembly.matrix),inverse(refB)):null;
 const targetA=root?multiply(root,refA):refA,targetB=root?multiply(root,refB):refB;
 const transform=(p,target)=>p.assembly?multiply(target,inverse(p.assembly.matrix)):null;
 const ta=transform(A,targetA),tb=transform(B,targetB);
 const plans=[];
 for(const [side,ps,selected,target,t] of [[0,left,A,targetA,ta],[1,right,B,targetB,tb]])for(const p of ps){
  const links=[...(p.assembly?.links??[]),...(p===selected?newLinks[side]:[])];
  const matrix=p===selected?target:multiply(t,rigid(p.assembly.matrix));
  plans.push({id:p.id,assembly:validAssembly({version:1,group,part:partId(p),matrix,links})});
 }
 return plans;
}
// Reject a new face crossing any prior protected zone, in the current part frame.
export function protectJoinFace(links,toWorld,planePoint,normal){
 for(const l of links){const p=toWorld(l.anchor),d=p.reduce((s,v,i)=>s+(v-planePoint[i])*normal[i],0);classifyLink(d,l.radius,0);}
}

// Structural sequence only: existing link records do not describe a complete rigid insertion path.
export function planAssemblySequence(group,{base=null,before=[],maxAlternatives=3,budget=20000}={}){
 if(!group||!Array.isArray(group.parts)||!group.parts.length||group.parts.length>32||!Array.isArray(group.links)||group.links.length>2048)throw Error('Planejador: montagem inválida ou acima de 32 peças/2048 vínculos.');
 if(!Number.isInteger(maxAlternatives)||maxAlternatives<1||maxAlternatives>10||!Number.isInteger(budget)||budget<1||budget>100000)throw Error('Limites de planejamento inválidos.');
 const nodes=group.parts.map(p=>p.id),known=new Set(nodes);
 if(nodes.some(p=>!id(p))||known.size!==nodes.length||base!==null&&!known.has(base))throw Error('Identificador de peça ou base inválido.');
 const adjacency=new Map(nodes.map(p=>[p,new Map()])),required=new Map(nodes.map(p=>[p,new Set()])),incomplete=[],linkIds=new Set();
 for(const l of group.links){
  if(!l||!id(l.id)||linkIds.has(l.id)||!Array.isArray(l.ends)||l.ends.some(e=>!e||!known.has(e.part)))throw Error('Vínculo inválido no mapa.');
  linkIds.add(l.id);const [a,b]=l.ends;
  if(!l.complete||l.ends.length!==2||a.part===b.part||a.side===b.side||!['male','female'].includes(a.side)||!['male','female'].includes(b.side)||a.type!==b.type){incomplete.push(l.id);continue;}
  for(const [x,y] of [[a,b],[b,a]]){const row=adjacency.get(x.part);if(!row.has(y.part))row.set(y.part,[]);row.get(y.part).push({id:l.id,type:x.type,side:x.side,otherSide:y.side});}
 }
 if(!Array.isArray(before)||before.length>256)throw Error('Máximo de 256 precedências.');
 for(const pair of before){if(!Array.isArray(pair)||pair.length!==2||pair[0]===pair[1]||!pair.every(p=>known.has(p)))throw Error('Precedência inválida: use dois IDs diferentes do grupo.');required.get(pair[1]).add(pair[0]);}
 const components=[],remaining=new Set(nodes);
 while(remaining.size){const start=remaining.values().next().value,stack=[start],component=[];remaining.delete(start);while(stack.length){const p=stack.pop();component.push(p);for(const q of adjacency.get(p).keys())if(remaining.delete(q))stack.push(q);}components.push(component.sort());}
 const copyWarnings=group.parts.filter(p=>p.copies!==1&&p.copies!==undefined).map(p=>p.id);
 const edgeCount=[...adjacency.values()].reduce((s,m)=>s+m.size,0)/2;
 const out={status:'ok',alternatives:[],components,incomplete,copyWarnings,hasCycle:edgeCount>nodes.length-components.length,visited:0,limited:false,geometricValidated:false};
 const sorted=nodes.slice().sort((a,b)=>adjacency.get(b).size-adjacency.get(a).size||a.localeCompare(b));
 // Detect precedence cycles even if no graph-connected sequence is found.
 const available=new Set(),pending=new Set(nodes);
 while(pending.size){const ready=[...pending].filter(p=>[...required.get(p)].every(q=>available.has(q)));if(!ready.length){out.status='precedence-cycle';return out;}for(const p of ready){pending.delete(p);available.add(p);}}
 if(components.length!==1){out.status='disconnected';return out;}
 if(base!==null&&required.get(base).size){out.status='base-conflict';return out;}
 const taken=new Set(),order=[],dead=new Set(),index=new Map(nodes.map((p,i)=>[p,i]));
 const makeSteps=seq=>{
  const placed=new Set();
  return seq.map((p,i)=>{
   const attachedTo=[...adjacency.get(p)].filter(([q])=>placed.has(q)).map(([q,links])=>({part:q,links:links.map(l=>({...l}))}));
   placed.add(p);
   return {number:i+1,part:p,attachedTo,multipleNeighbors:attachedTo.length>1,requiresReview:attachedTo.length>1||attachedTo.some(q=>q.links.some(l=>!['round','square','hex','taper'].includes(l.type)))};
  });
 };
 function search(mask){
  if(out.alternatives.length>=maxAlternatives||out.limited)return;
  if(out.visited>=budget){out.limited=true;return;}out.visited++;
  if(order.length===nodes.length){out.alternatives.push({order:order.slice(),steps:makeSteps(order)});return;}
  if(dead.has(mask))return;
  const ready=sorted.filter(p=>!taken.has(p)&&(!order.length?(base===null||p===base):[...adjacency.get(p).keys()].some(q=>taken.has(q)))&&[...required.get(p)].every(q=>taken.has(q)));
  ready.sort((a,b)=>[...adjacency.get(b).keys()].filter(q=>taken.has(q)).length-[...adjacency.get(a).keys()].filter(q=>taken.has(q)).length||adjacency.get(b).size-adjacency.get(a).size||a.localeCompare(b));
  const n=out.alternatives.length;
  for(const p of ready){taken.add(p);order.push(p);search(mask|(1n<<BigInt(index.get(p))));order.pop();taken.delete(p);if(out.alternatives.length>=maxAlternatives||out.limited)break;}
  if(!out.limited&&out.alternatives.length===n)dead.add(mask);
 }
 search(0n);
 if(!out.alternatives.length)out.status=out.limited?'budget-exhausted':'no-connected-order';
 return out;
}

// Present one structural alternative without claiming geometric or physical certification.
export function assemblyManual(group,alternative,screening=null){
 if(!group||!Array.isArray(group.parts)||!Array.isArray(group.links)||!alternative||!Array.isArray(alternative.order)||!Array.isArray(alternative.steps)||!group.parts.length||group.parts.length>32)throw Error('Manual de montagem inválido.');
 const ids=group.parts.map(p=>p.id),order=alternative.order;
 if(new Set(ids).size!==ids.length||order.length!==ids.length||new Set(order).size!==ids.length||order.some(p=>!ids.includes(p))||alternative.steps.length!==ids.length||alternative.steps.some((s,i)=>s.part!==order[i]))throw Error('Sequência inconsistente com o mapa.');
 const report=screening?.order?.length===order.length&&screening.order.every((p,i)=>p===order[i])&&screening.steps?.length===order.length&&screening.steps.every((s,i)=>s.part===order[i])?screening:null;
 const names=new Map(group.parts.map(p=>[p.id,p.name]));
 const steps=order.map((part,i)=>{
  const placed=order.slice(0,i),installed=new Set(placed),links=[];
  for(const l of group.links){
   if(!l.complete||l.ends?.length!==2)continue;
   const end=l.ends.find(e=>e.part===part),other=l.ends.find(e=>installed.has(e.part));
   if(end&&other)links.push({id:l.id,other:other.part,otherName:names.get(other.part),profile:end.type,side:end.side});
  }
  const evaluated=report?.steps[i],status=i===0?'base':evaluated?.status??'not-screened';
  const obstacles=(evaluated?.pairs??[]).filter(p=>p.firstCrossing!=null||p.firstContainment!=null||p.earlyContact||p.indeterminate||!p.complete).map(p=>({other:p.other,crossing:p.firstCrossing??null,containment:p.firstContainment??null,contact:!!p.earlyContact,indeterminate:!!p.indeterminate,incomplete:!p.complete}));
  return {number:i+1,part,name:names.get(part),placed,pending:order.slice(i+1),links,status,reason:evaluated?.reason??null,obstacles};
 });
 return {group:group.id,order:order.slice(),steps,geometricValidated:false,copyWarnings:group.parts.filter(p=>(p.copies??1)!==1).map(p=>p.id),incomplete:group.links.filter(l=>!l.complete).map(l=>l.id)};
}
export function assemblyStepState(manual,step){
 if(!Number.isInteger(step)||step<0||step>manual.steps.length)throw Error('Etapa inválida.');
 const current=step?manual.steps[step-1]:null;
 return manual.order.map(p=>({part:p,role:!current?'overview':p===current.part?'active':current.placed.includes(p)?'installed':'pending',attachment:!!current?.links.some(l=>l.other===p),obstacle:!!current?.obstacles.some(o=>o.other===p)}));
}

// Resolve the single compatible recorded operation crossing the installed/current boundary.
export function resolveAssemblyStepMotion(group,current,placed){
 const a=validAssembly(current);
 if(!a||!Array.isArray(placed)||!group||!Array.isArray(group.links))throw Error('Etapa de montagem inválida.');
 if(!placed.length)return {reason:'base'};
 const links=group.links.filter(l=>l.ends.some(e=>e.part===a.part)&&l.ends.some(e=>placed.includes(e.part)));
 if(!links.length||links.some(l=>!l.complete||l.trajectoryStatus!=='recorded'))return {reason:'missing-trajectory'};
 const ends=links.map(l=>l.ends.find(e=>e.part===a.part));
 let records;
 try{records=ends.map(e=>transformLinkTrajectory(e.trajectory,e.type,a.matrix));}catch(e){return {reason:'invalid-frame'};}
 const t=records[0],side=ends[0].side,same=(a,b,e)=>a.every((v,i)=>Math.abs(v-b[i])<=e);
 const common=(a,b)=>a.joint===b.joint&&a.type===b.type&&same(a.pivot,b.pivot,1e-4)&&a.axes.every((v,i)=>same(v,b.axes[i],1e-5))&&['depth','gap','radius'].every(k=>Math.abs(a[k]-b[k])<=1e-6)&&JSON.stringify(a.slide)===JSON.stringify(b.slide)&&JSON.stringify(a.thread)===JSON.stringify(b.thread)&&JSON.stringify(a.bayonet)===JSON.stringify(b.bayonet);
 if(ends.some(e=>e.side!==side)||records.some(q=>!common(t,q)))return {reason:'multiple-motions'};
 return {reason:null,trajectory:t,side,links:links.map(l=>l.id)};
}
