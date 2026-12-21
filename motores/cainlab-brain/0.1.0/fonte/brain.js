/* CAIN 0.4.2 — associative graph, retention and structural novelty. */
(function(root){'use strict';
const C=typeof module!=='undefined'?require('./core.js'):root.Cain;
const modes=['constellation','orbit','architecture','swarm','fracture','garden','rhythm','sculpture'];
const dim=9, maxNodes=3000,maxEdges=14000,maxColdNodes=6000,maxColdEdges=24000;
const clip=(x,a,b)=>Math.max(a,Math.min(b,x));
function brain(s){return s.brain||(s.brain={nodes:{},edges:{},weights:Object.fromEntries(modes.map(m=>[m,Array(dim).fill(0)])),counts:Object.fromEntries(modes.map(m=>[m,0])),updates:0,feedback:0,simulated:0,experience:0,last:null});}
function node(b,id,label,type){let n=b.nodes[id];if(!n&&b.coldNodes?.[id]){n=b.nodes[id]=b.coldNodes[id];delete b.coldNodes[id];}if(!n)n=b.nodes[id]={id,label:String(label).slice(0,100),type,visits:0,t:0};n.visits++;n.t=b.experience;return id;}
function edge(b,a,c,type,value=1){if(a===c)return;let id=a+'|'+type+'|'+c,e=b.edges[id];if(!e&&b.coldEdges?.[id]){e=b.edges[id]=b.coldEdges[id];delete b.coldEdges[id];}if(!e)e=b.edges[id]={a,b:c,type,weight:0,t:0};e.weight=clip(e.weight+value,-100,100);e.t=b.experience;}
// Keep the learned vocabulary and feedback associations before transient creations.
const durable=new Set(['input','strategy','shape','recipe','feedback','concept']);
function trim(b){let archived=false;const coldNode=(id)=>{(b.coldNodes||(b.coldNodes={}))[id]=b.nodes[id];delete b.nodes[id];archived=true;};const coldEdge=(id)=>{(b.coldEdges||(b.coldEdges={}))[id]=b.edges[id];delete b.edges[id];archived=true;};
 const pinned=new Set([b.last?.creation,b.pinnedLive].filter(Boolean));
 const rank=n=>pinned.has(n.id)?3:durable.has(n.type)?2:1;
 let ids=Object.keys(b.nodes);
 if(ids.length>maxNodes){
  ids.sort((a,c)=>rank(b.nodes[a])-rank(b.nodes[c])||b.nodes[a].t-b.nodes[c].t);
  const removed=ids.slice(0,ids.length-maxNodes);for(const id of removed)coldNode(id);
 }
 for(const [id,e] of Object.entries(b.edges))if(!b.nodes[e.a]||!b.nodes[e.b]){coldEdge(id);}
 let es=Object.keys(b.edges);
 if(es.length>maxEdges){
  const priority=e=>pinned.has(e.a)||pinned.has(e.b)?3:durable.has(b.nodes[e.a].type)&&durable.has(b.nodes[e.b].type)?2:1;
  es.sort((a,c)=>priority(b.edges[a])-priority(b.edges[c])||b.edges[a].t-b.edges[c].t);
  const removed=es.slice(0,es.length-maxEdges);for(const id of removed)coldEdge(id);
 }
 if(archived){const nodes=b.coldNodes||{},edges=b.coldEdges||{};const ids=Object.keys(nodes);if(ids.length>maxColdNodes){ids.sort((a,c)=>nodes[a].t-nodes[c].t);for(const id of ids.slice(0,ids.length-maxColdNodes)){delete nodes[id];b.prunedNodes=(b.prunedNodes||0)+1;}}for(const [id,e] of Object.entries(edges))if(!(b.nodes[e.a]||nodes[e.a])||!(b.nodes[e.b]||nodes[e.b])){delete edges[id];b.prunedEdges=(b.prunedEdges||0)+1;}const es=Object.keys(edges);if(es.length>maxColdEdges){es.sort((a,c)=>edges[a].t-edges[c].t);for(const id of es.slice(0,es.length-maxColdEdges)){delete edges[id];b.prunedEdges=(b.prunedEdges||0)+1;}}}
}
// Ignore color when measuring structural novelty; compare recent geometry with
// multiset counts so repeating one point cannot inflate the score.
function geometryKey(signature){return String(signature).split(':').slice(0,4).join(':');}
function structuralNovelty(signatures,archive){
 const current=signatures.map(geometryKey);
 if(!current.length)return 0;
 let best=0;
 for(const a of archive.slice(-12)){
  const counts=new Map();
  for(const sig of a.signatures||[]){const k=geometryKey(sig);counts.set(k,(counts.get(k)||0)+1);}
  let matched=0;
  for(const k of current){const n=counts.get(k)||0;if(n){matched++;counts.set(k,n-1);}}
  best=Math.max(best,matched/Math.max(current.length,(a.signatures||[]).length));
 }
 return 1-best;
}
function features(s,d){let k=d.source?.kind||'';return [1,s.pressure/100,s.impulse,d.source?1:0,k.startsWith('image')?1:0,(k.includes('text')||k==='texto')?1:0,s.objects.length/C.DNA.maxObjects,s.dimension===3?1:0,d.action==='replace'?1:0];}
function predict(b,m,x){return b.weights[m].reduce((a,w,i)=>a+w*x[i],0);}
function learn(b,m,x,reward,rate){let error=clip(reward-predict(b,m,x),-2,2);b.weights[m]=b.weights[m].map((w,i)=>clip(w*(1-rate*.002)+rate*error*x[i],-3,3));b.updates++;}
function sourceId(a){return 'input:'+String(a.fingerprint||C.hash(a.name)).replace(/[^a-zA-Z0-9_-]/g,'').slice(0,80);}
// Associations carry provenance; machine vision guesses never become verified facts.
function observeVisual(s,a,labels,origin='pixels',model=''){
 if(!a||!Array.isArray(labels)||!['pixels','modelo'].includes(origin))return 0;
 const b=brain(s),src=sourceId(a),seen=b.visualObservations||(b.visualObservations={});let n=0;
 for(const raw of labels.slice(0,8)){
  if(typeof raw!=='string')continue;const label=raw.trim().toLowerCase().slice(0,80);if(!label)continue;
  const key=src+'|'+origin+'|'+label;if(seen[key])continue;
  seen[key]={source:src,origin,label,model:String(model).slice(0,150)};n++;
  const p=node(b,src,a.name,'input'),c=node(b,'visual:'+origin+':'+label,label,'concept');edge(b,p,c,origin==='pixels'?'característica medida':'hipótese do modelo');
 }
 const keys=Object.keys(seen);for(const k of keys.slice(0,Math.max(0,keys.length-1000)))delete seen[k];trim(b);return n;
}
function offer(s,a){C.accept(s,a);let b=brain(s);node(b,sourceId(a),a.name,'input');observeVisual(s,a,C.visualFeatures(a));trim(b);}
function behaviorProfile(s){
 const p=brain(s).behavior||{},rows=modes.map(mode=>({mode,creations:p.creations?.[mode]||0,positive:p.positive?.[mode]||0,negative:p.negative?.[mode]||0,preference:Number.isFinite(s.preferences?.[mode])?s.preferences[mode]:0}));
 return {rows,live:rows.reduce((n,r)=>n+r.creations,0),evaluations:rows.reduce((n,r)=>n+r.positive+r.negative,0)};
}
function behaviorEvent(s,kind,mode){if(!modes.includes(mode))return;const b=brain(s),p=b.behavior||(b.behavior={}),bucket=p[kind]||(p[kind]={});bucket[mode]=Math.min(1000000,(bucket[mode]||0)+1);}

// Historical retrieval is a read-only influence, never a replay of feedback.
function recallDecision(s,d,reply){
 const b=brain(s),src=d.source?sourceId(d.source):null;
 if(!src||!reply||reply.source!==src||!Array.isArray(reply.associations))return null;
 const historical={};
 for(const v of reply.associations.slice(0,8))if(v&&modes.includes(v.mode)&&Number.isFinite(v.weight))historical[v.mode]=clip(v.weight,-100,100);
 const local={},recalled={};
 for(const m of modes){
  const id=src+'|inspirou|mode:'+m,e=b.nodes[src]&&b.edges[id]||b.coldEdges?.[id];
  if(e&&Number.isFinite(e.weight))local[m]=e.weight;else if(Object.hasOwn(historical,m))recalled[m]=historical[m];
 }
 const modeBefore=d.mode,applied=d.policy?.modePolicy==='contextual'&&Object.keys(recalled).length>0;
 let before=null,after=null;
 if(applied){
  const x=features(s,d),total=Object.values(b.counts).reduce((a,v)=>a+v,0);
  const score=(m,w)=>predict(b,m,x)+.35*Math.sqrt(Math.log(2+total)/(1+b.counts[m]))+Math.tanh((w||0)/8)*.18-(s.archive.slice(-4).some(a=>a.mode===m)?.22:0);
  before=Object.fromEntries(modes.map(m=>[m,score(m,local[m])]));
  after=Object.fromEntries(modes.map(m=>[m,score(m,local[m]??recalled[m])]));
  d.mode=modes.reduce((best,m)=>after[m]>after[best]?m:best,modes[0]);d.policy.scores=after;
 }
 return {source:src,local,recalled,applied,modeBefore,modeAfter:d.mode,changed:modeBefore!==d.mode,baselineScores:before,scores:after,origin:'SQLite da própria linha de experiência; associação histórica, não feedback novo'};
}
function decide(s,r=Math.random,command='auto'){let d=C.decide(s,r,command),b=brain(s);let x=features(s,d),src=d.source?sourceId(d.source):null;let epsilon=.22+s.impulse*.42+s.pressure*.0015; let explorationRoll=r();d.policy={...d.policy,epsilon,explorationRoll,modePolicy:explorationRoll>epsilon?'contextual':'exploração ponderada'};if(explorationRoll>epsilon){let total=Object.values(b.counts).reduce((a,v)=>a+v,0);let scores=modes.map(m=>{let e=src?b.edges[src+'|inspirou|mode:'+m]:null;return predict(b,m,x)+.35*Math.sqrt(Math.log(2+total)/(1+b.counts[m]))+(e?Math.tanh(e.weight/8)*.18:0)-(s.archive.slice(-4).some(a=>a.mode===m)?.22:0);});d.mode=modes[scores.indexOf(Math.max(...scores))];d.policy.scores=Object.fromEntries(modes.map((m,i)=>[m,scores[i]]));}d.features=x;return d;}
// Contextual placement preferences are learned from real operator feedback only.
function layoutContext(obs){
 return (obs.dimension===2?'2D':'3D')+'|'+(obs.gravityObjects?'gravidade':'livre')+'|'+(obs.movedCount>0?'deslocado':'original')+'|'+(obs.count>=60?'cheio':'vazio');
}
function layoutMemory(s){
 const b=brain(s);
 if(!b.layoutMemory||typeof b.layoutMemory!=='object'||Array.isArray(b.layoutMemory))b.layoutMemory={};
 return b.layoutMemory;
}
function chooseLayout(s,obs,r=Math.random){
 const context=layoutContext(obs),memory=layoutMemory(s),stats=memory[context]||{};
 const choices=C.LAYOUTS.filter(k=>obs.dimension!==2||!['frente','fundo'].includes(k));
 const epsilon=clip(.15+s.impulse*.45,.15,.65),roll=r();
 const scores=Object.fromEntries(choices.map(k=>[k,Number.isFinite(stats[k]?.mean)?clip(stats[k].mean,-1,1):0]));
 const best=Math.max(...Object.values(scores)),ties=choices.filter(k=>scores[k]===best);
 const pool=roll<epsilon?choices:ties;
 const action=pool[Math.min(pool.length-1,Math.floor(r()*pool.length))];
 return {context,action,epsilon,roll,policy:roll<epsilon?'exploração':'preferência aprendida / empate',scores};
}
function learnLayout(s,decision,value){
 if(!decision||!C.LAYOUTS.includes(decision.action)||typeof decision.context!=='string'||!/^(2D|3D)\|(gravidade|livre)\|(deslocado|original)\|(cheio|vazio)$/.test(decision.context))return false;
 const memory=layoutMemory(s),bucket=memory[decision.context]||(memory[decision.context]={});
 const stat=bucket[decision.action]||(bucket[decision.action]={n:0,mean:0});
 if(!Number.isSafeInteger(stat.n)||stat.n<0||!Number.isFinite(stat.mean)){stat.n=0;stat.mean=0;}
 stat.n=Math.min(stat.n+1,1000000);stat.mean=clip(stat.mean+(clip(value,-1,1)-stat.mean)/Math.min(stat.n,100),-1,1);
 const b=brain(s),p=node(b,'layout:'+decision.action,decision.action,'strategy'),e=node(b,'environment:'+decision.context,decision.context,'input');edge(b,e,p,'avaliação espacial',value);trim(b);
 return true;
}
// Separate from human evaluations and spatial placement learning.
function toolContext(obs){
 const sign=x=>Number.isFinite(x)&&x!==0?(x>0?'+':'-'):'0';
 return 'g'+sign(obs.gravityObjects?obs.gravityStrength:0)+'|v'+sign(obs.windX)+'|c'+sign(obs.fieldStrength)+'|'+(obs.collisions?'1':'0')+(obs.materialMode==='variado'?'|m':'');
}
function toolMemory(s){
 const b=brain(s);
 if(!b.toolMemory||typeof b.toolMemory!=='object'||Array.isArray(b.toolMemory))b.toolMemory={};
 return b.toolMemory;
}
function chooseTool(s,obs,r=Math.random){
 const context=toolContext(obs),bucket=toolMemory(s)[context]||{},epsilon=clip(.2+s.impulse*.4,.2,.6),roll=r();
 const scores=Object.fromEntries(C.TOOLS.map(k=>[k,Number.isFinite(bucket[k]?.mean)?clip(bucket[k].mean,-1,1):0]));
 const counts=Object.fromEntries(C.TOOLS.map(k=>[k,Number.isSafeInteger(bucket[k]?.n)&&bucket[k].n>=0?bucket[k].n:0]));
 const untested=C.TOOLS.filter(k=>!counts[k]),best=Math.max(...Object.values(scores));
 const pool=untested.length?untested:roll<epsilon?C.TOOLS:C.TOOLS.filter(k=>scores[k]===best);
 return {context,action:pool[Math.min(pool.length-1,Math.floor(r()*pool.length))],roll,epsilon,policy:untested.length?'ferramenta não testada':roll<epsilon?'exploração':'preferência medida',scores,counts};
}
function learnTool(s,decision,reward){
 if(!decision||!C.TOOLS.includes(decision.action)||!/^g[+0-]\|v[+0-]\|c[+0-]\|[01](?:\|m)?$/.test(decision.context)||!Number.isFinite(reward))return false;
 const memory=toolMemory(s),bucket=memory[decision.context]||(memory[decision.context]={}),stat=bucket[decision.action]||(bucket[decision.action]={n:0,mean:0});
 if(!Number.isSafeInteger(stat.n)||stat.n<0||!Number.isFinite(stat.mean)){stat.n=0;stat.mean=0;}
 stat.n=Math.min(stat.n+1,1000000);stat.mean=clip(stat.mean+(clip(reward,-1,1)-stat.mean)/Math.min(stat.n,100),-1,1);
 const b=brain(s),p=node(b,'tool:'+decision.action,decision.action,'strategy'),e=node(b,'physics:'+decision.context,decision.context,'input');edge(b,e,p,'resultado físico',reward);trim(b);
 return true;
}
// Combinations use a separate bounded memory. Promotion requires repeated
// measured improvement over both individual operations and no intervention.
function combinationMemory(s){
 const b=brain(s);
 if(!b.combinationMemory||typeof b.combinationMemory!=='object'||Array.isArray(b.combinationMemory))b.combinationMemory={};
 return b.combinationMemory;
}
function combinationStats(s,obs){
 const bucket=combinationMemory(s)[toolContext(obs)]||{};
 return C.COMBINATIONS.map(parts=>{
  const id=C.combinationId(parts),v=bucket[id]||{};
  const n=Number.isSafeInteger(v.n)&&v.n>=0?Math.min(v.n,1000000):0;
  const wins=Number.isSafeInteger(v.wins)&&v.wins>=0?Math.min(v.wins,n):0;
  const mean=Number.isFinite(v.mean)?clip(v.mean,-1,1):0;
  return {id,parts:[...parts],n,wins,mean,promoted:n>=2&&wins/n>=.6&&mean>.005};
 });
}
function chooseCombination(s,obs,r=Math.random){
 const stats=combinationStats(s,obs),untested=stats.filter(x=>!x.n),promoted=stats.filter(x=>x.promoted);
 const roll=r(),epsilon=clip(.2+s.impulse*.4,.2,.6);
 let pool,policy;
 if(untested.length){pool=untested;policy='nova combinação';}
 else if(promoted.length&&roll>=epsilon){const best=Math.max(...promoted.map(x=>x.mean));pool=promoted.filter(x=>x.mean===best);policy='reutilização de descoberta';}
 else{pool=stats;policy='exploração / reavaliação';}
 const x=pool[Math.min(pool.length-1,Math.floor(r()*pool.length))];
 return {context:toolContext(obs),id:x.id,parts:x.parts,policy,roll,epsilon,previous:x};
}
function learnCombination(s,decision,trial){
 if(!decision||!C.validCombination(decision.parts)||decision.id!==C.combinationId(decision.parts)||!/^g[+0-]\|v[+0-]\|c[+0-]\|[01](?:\|m)?$/.test(decision.context)||!Number.isFinite(trial?.improvement))return false;
 const memory=combinationMemory(s),bucket=memory[decision.context]||(memory[decision.context]={}),v=bucket[decision.id]||(bucket[decision.id]={n:0,wins:0,mean:0});
 if(!Number.isSafeInteger(v.n)||v.n<0||!Number.isSafeInteger(v.wins)||v.wins<0||v.wins>v.n||!Number.isFinite(v.mean)){v.n=0;v.wins=0;v.mean=0;}
 const improvement=clip(trial.improvement,-1,1);
 if(v.n<1000000){v.n++;if(improvement>.005)v.wins++;v.mean=clip(v.mean+(improvement-v.mean)/v.n,-1,1);}
 const b=brain(s),p=node(b,'composite:'+decision.id,decision.id,'strategy'),e=node(b,'physics:'+decision.context,decision.context,'input');
 for(const k of decision.parts){const t=node(b,'tool:'+k,k,'strategy');edge(b,t,p,'combinou');}
 edge(b,e,p,'comparação física',improvement);trim(b);
 return true;
}
// Evolutionary search over ordered operations and bounded timing/amplitude.
// Keep at most 24 tested plans in each of 162 possible objective/force contexts.
function sequenceContext(obs,objective){return toolContext(obs)+'|'+objective;}
function sequenceMemory(s){
 const b=brain(s);
 if(!b.sequenceMemory||typeof b.sequenceMemory!=='object'||Array.isArray(b.sequenceMemory))b.sequenceMemory={};
 return b.sequenceMemory;
}
function sequenceStats(s,obs,objective){
 const bucket=sequenceMemory(s)[sequenceContext(obs,objective)]||{};
 return Object.values(bucket).filter(v=>v&&C.validSequence(v.plan)&&Number.isSafeInteger(v.n)&&v.n>0&&Number.isFinite(v.mean)&&Number.isSafeInteger(v.wins)&&v.wins>=0&&v.wins<=v.n).map(v=>({...v,plan:{...v.plan},promoted:v.n>=3&&v.wins/v.n>=.6&&v.mean>.005}));
}
function chooseSequence(s,obs,objective,r=Math.random){
 if(!C.SEQUENCE_OBJECTIVES.includes(objective))throw Error('Objetivo inválido');
 const stats=sequenceStats(s,obs,objective),pick=a=>a[Math.min(a.length-1,Math.floor(r()*a.length))],ops=C.TOOLS.slice(1);
 const elite=stats.filter(v=>v.promoted).sort((a,b)=>b.mean-a.mean),roll=r();
 let plan,policy;
 if(elite.length&&roll>.65){plan={...pick(elite.slice(0,3)).plan};policy='reutilização';}
 else if(stats.length&&roll>.3){
  const parent=pick(stats.slice().sort((a,b)=>b.mean-a.mean).slice(0,5));
  plan={...parent.plan};const k=pick(['first','second','delay','gain']);
  const options=k==='delay'?C.SEQUENCE_DELAYS:k==='gain'?C.SEQUENCE_GAINS:ops;
  plan[k]=pick(options.filter(x=>x!==plan[k]));policy='mutação';
 }else{plan={first:pick(ops),second:pick(ops),delay:pick(C.SEQUENCE_DELAYS),gain:pick(C.SEQUENCE_GAINS)};policy='exploração';}
 return {context:sequenceContext(obs,objective),objective,plan,id:C.sequenceId(plan),policy,roll};
}
function learnSequence(s,d,trial){
 if(!d||!C.validSequence(d.plan)||d.id!==C.sequenceId(d.plan)||!C.SEQUENCE_OBJECTIVES.includes(d.objective)||!/^g[+0-]\|v[+0-]\|c[+0-]\|[01](?:\|m)?\|(forma|estabilidade|deslocamento)$/.test(d.context)||!d.context.endsWith('|'+d.objective)||trial?.objective!==d.objective||!Number.isFinite(trial.improvement))return false;
 const mem=sequenceMemory(s),bucket=mem[d.context]||(mem[d.context]={}),b=brain(s);
 let v=bucket[d.id];if(!v||!C.validSequence(v.plan)||!Number.isSafeInteger(v.n)||v.n<0||!Number.isSafeInteger(v.wins)||v.wins<0||v.wins>v.n||!Number.isFinite(v.mean))v=bucket[d.id]={plan:{...d.plan},n:0,wins:0,mean:0};
 const gain=clip(trial.improvement,-1,1);
 if(v.n<1000000){v.n++;if(gain>.005)v.wins++;v.mean=clip(v.mean+(gain-v.mean)/v.n,-1,1);}
 const ids=Object.keys(bucket);
 if(ids.length>24){
  const quality=k=>{const x=bucket[k];return x&&Number.isFinite(x.mean)&&Number.isFinite(x.n)?x.mean+.005*Math.min(x.n,10):-Infinity;};
  ids.sort((a,c)=>quality(a)-quality(c));for(const k of ids.slice(0,ids.length-24))delete bucket[k];
 }
 const p=node(b,'sequence:'+d.id,d.id,'strategy'),e=node(b,'objective:'+d.context,d.context,'input');
 for(const action of [d.plan.first,d.plan.second])edge(b,node(b,'tool:'+action,action,'strategy'),p,'sequenciou');
 edge(b,e,p,'resultado sequencial',gain);trim(b);
 return true;
}
// Separate geometry search memory; no synthetic human preferences.
function genomeContext(s){return (s.dimension===2?'2D':'3D')+':v2';}
function genomeMemory(s){
 const b=brain(s);
 if(!b.genomeMemory||typeof b.genomeMemory!=='object'||Array.isArray(b.genomeMemory))b.genomeMemory={};
 return b.genomeMemory;
}
function genomeStats(s){
 const bucket=genomeMemory(s)[genomeContext(s)]||{};
 return Object.values(bucket).filter(v=>v&&C.validGenome(v.genome,s.dimension)&&Number.isSafeInteger(v.n)&&v.n>0&&Number.isSafeInteger(v.wins)&&v.wins>=0&&v.wins<=v.n&&Number.isFinite(v.mean)).map(v=>({...v,genome:{...v.genome},promoted:v.n>=6&&v.wins/v.n>=.6&&v.mean>.01}));
}
function chooseGenome(s,r=Math.random){
 const stats=genomeStats(s),pick=a=>a[Math.min(a.length-1,Math.floor(r()*a.length))],axes=C.GEOMETRY_AXES.filter(k=>s.dimension!==2||k!=='z');
 const elite=stats.filter(v=>v.promoted).sort((a,b)=>b.mean-a.mean),roll=r();
 let genome,policy;
 const promising=stats.filter(v=>v.n<6&&v.wins>0&&v.mean>0).sort((a,b)=>b.mean-a.mean);
 if(promising.length&&roll>.45){genome={...pick(promising.slice(0,3)).genome};policy='revalidação em novas sementes';}
 else if(elite.length&&roll>.7){genome={...pick(elite.slice(0,3)).genome};policy='reutilização';}
 else if(stats.length&&roll>.3){
  genome={...pick(stats.slice().sort((a,b)=>b.mean-a.mean).slice(0,6)).genome};
  const k=pick(['a','b','scale','spacing','axis','mirror']);
  const opts=k==='a'||k==='b'?C.GEOMETRY_BASES.filter(x=>x!==genome[k==='a'?'b':'a']):k==='scale'?C.GEOMETRY_SCALES:k==='spacing'?C.GEOMETRY_SPACING:k==='axis'?axes:[true,false];
  genome[k]=pick(opts.filter(x=>x!==genome[k]));policy='mutação';
 }else{
  const a=pick(C.GEOMETRY_BASES),b=pick(C.GEOMETRY_BASES.filter(x=>x!==a));
  genome={a,b,scale:pick(C.GEOMETRY_SCALES),spacing:pick(C.GEOMETRY_SPACING),axis:pick(axes),mirror:r()<.5};policy='exploração';
 }
 return {context:genomeContext(s),id:C.genomeId(genome),genome,policy,roll};
}
function compareGenome(s,d,decision,baseline){
 const dimension=s.dimension===2?2:3,history=[];
 for(const a of s.archive.slice(-12)){
  if(C.validDescriptor(a.shapeDescriptor,dimension))history.push(a.shapeDescriptor);
  else if(!a.shapeDescriptor&&Array.isArray(a.preview)&&a.preview.length){try{history.push(C.shapeDescriptor(C.validate({objects:a.preview}).objects,dimension));}catch{}}
 }
 const score=result=>{
  const o=C.validate(result).objects,descriptor=C.shapeDescriptor(o,dimension);
  const novelty=history.length?Math.min(...history.map(h=>C.shapeDistance(descriptor,h))):0;
  return {novelty,clearance:descriptor.clearance,count:o.length,score:.65*novelty+.35*descriptor.clearance};
 };
 const evaluations=[];let result=null;
 for(const [index,seed] of [d.seed>>>0,(d.seed^0x85ebca6b)>>>0,(d.seed^0xc2b2ae35)>>>0].entries()){
  const variant={...d,seed},pair=C.geometryPair(s,variant,decision.genome);
  const reference=score(index===0?baseline:C.procedural(s,variant)),first=score(pair.first),second=score(pair.second),candidate=score(pair.candidate);
  const improvement=candidate.score-Math.max(reference.score,first.score,second.score);
  evaluations.push({seed,reference,first,second,candidate,improvement,better:improvement>.01});
  if(index===0)result=pair.candidate;
 }
 const current=evaluations[0],improvement=evaluations.reduce((n,e)=>n+e.improvement,0)/evaluations.length;
 return {result,trial:{metricVersion:2,objective:'65% diferença de distribuições geométricas + 35% ausência de sobreposição por objeto',historyCount:history.length,...current,improvement,better:current.better&&improvement>.01&&evaluations.filter(x=>x.better).length>=2,evaluations}};
}
function learnGenome(s,d,trial){
 if(!d||d.context!==genomeContext(s)||!C.validGenome(d.genome,s.dimension)||d.id!==C.genomeId(d.genome)||trial?.metricVersion!==2||!Array.isArray(trial.evaluations)||trial.evaluations.length!==3||new Set(trial.evaluations.map(x=>x?.seed)).size!==3||trial.evaluations.some(x=>!Number.isInteger(x?.seed)||x.seed<0||x.seed>4294967295||!Number.isFinite(x.improvement)))return false;
 const mem=genomeMemory(s),bucket=mem[d.context]||(mem[d.context]={}),b=brain(s);
 const replayKey=d.context+'|'+d.id+'|'+trial.evaluations.map(x=>x.seed).sort((a,b)=>a-b).join(',');
 const recent=Array.isArray(b.genomeRecentTrials)?b.genomeRecentTrials:[];
 if(recent.includes(replayKey))return false;
 let v=bucket[d.id];
 if(!v||!Number.isSafeInteger(v.n)||v.n<0||!Number.isSafeInteger(v.wins)||v.wins<0||v.wins>v.n||!Number.isFinite(v.mean))v=bucket[d.id]={genome:{...d.genome},n:0,wins:0,mean:0,seeds:[]};
 if(!Array.isArray(v.seeds))v.seeds=[];
 const fresh=trial.evaluations.filter(x=>!v.seeds.includes(x.seed));if(!fresh.length)return false;
 for(const x of fresh){const gain=clip(x.improvement,-1,1);if(v.n<1000000){v.n++;if(gain>.01)v.wins++;v.mean=clip(v.mean+(gain-v.mean)/v.n,-1,1);}v.seeds.push(x.seed);}
 v.seeds=v.seeds.slice(-64);b.genomeRecentTrials=[...recent,replayKey].slice(-128);
 const gain=fresh.reduce((n,x)=>n+clip(x.improvement,-1,1),0)/fresh.length;
 const ids=Object.keys(bucket);
 if(ids.length>32){const q=k=>Number.isFinite(bucket[k]?.mean)?bucket[k].mean+.003*Math.min(bucket[k].n,10):-Infinity;ids.sort((a,c)=>q(a)-q(c));for(const k of ids.slice(0,ids.length-32))delete bucket[k];}
 const p=node(b,'genome:'+d.id,d.genome.a+' + '+d.genome.b,'recipe');
 for(const k of [d.genome.a,d.genome.b])edge(b,node(b,'recipe:'+k,k,'recipe'),p,'combinou');
 const e=node(b,'geometry:'+d.context,'avaliação geométrica '+d.context,'strategy');edge(b,p,e,'resultado geométrico',gain);trim(b);return true;
}
// Separate structural experience; observations of an existing room do not imply intent.
function structureContext(obs){return toolContext(obs)+'|'+(obs.dimension===2?'2D':'3D');}
function structureStats(s,obs){
 const bucket=brain(s).structureMemory?.[structureContext(obs)]||{};
 return C.STRUCTURES.map(kind=>{
  const v=bucket[kind]||{},n=Number.isSafeInteger(v.n)&&v.n>=0?v.n:0,wins=Number.isSafeInteger(v.wins)&&v.wins>=0&&v.wins<=n?v.wins:0,mean=Number.isFinite(v.mean)?clip(v.mean,-1,1):0;
  return {kind,n,wins,mean,promoted:kind!=='livre'&&n>=3&&wins/n>=.6&&mean>.015};
 });
}
function chooseStructure(s,obs,r=Math.random){
 const stats=structureStats(s,obs),untested=stats.filter(x=>!x.n),roll=r(),epsilon=clip(.2+s.impulse*.4,.2,.6);
 const promising=stats.filter(x=>x.n<3&&x.wins>0),best=Math.max(...stats.map(x=>x.mean));
 const pool=untested.length?untested:promising.length&&roll>.4?promising:roll<epsilon?stats:stats.filter(x=>x.mean===best);
 const choice=pool[Math.min(pool.length-1,Math.floor(r()*pool.length))];
 return {context:structureContext(obs),kind:choice.kind,roll,epsilon,policy:untested.length?'exploração inicial':promising.includes(choice)?'reavaliação':'exploração ou preferência medida',scores:stats};
}
function learnStructure(s,d,trial){
 if(!d||!C.STRUCTURES.includes(d.kind)||!/^g[+0-]\|v[+0-]\|c[+0-]\|[01](?:\|m)?\|(2D|3D)$/.test(d.context)||trial?.kind!==d.kind||!Array.isArray(trial.evaluations)||trial.evaluations.length!==2||new Set(trial.evaluations.map(x=>x?.seed)).size!==2||!Number.isFinite(trial.improvement))return false;
 const b=brain(s),mem=b.structureMemory||(b.structureMemory={}),bucket=mem[d.context]||(mem[d.context]={});
 let v=bucket[d.kind];if(!v||!Number.isSafeInteger(v.n)||v.n<0||!Number.isSafeInteger(v.wins)||v.wins<0||v.wins>v.n||!Number.isFinite(v.mean))v=bucket[d.kind]={n:0,wins:0,mean:0,recent:[]};
 if(!Array.isArray(v.recent))v.recent=[];
 const key=trial.evaluations.map(x=>x.seed).sort((a,b)=>a-b).join(',');
 if(v.recent.includes(key))return false;v.recent=[...v.recent,key].slice(-64);
 const gain=clip(trial.improvement,-1,1);if(v.n<1000000){v.n++;if(trial.better)v.wins++;v.mean=clip(v.mean+(gain-v.mean)/v.n,-1,1);}
 const p=node(b,'structure:'+d.kind,d.kind,'strategy'),e=node(b,'structure-context:'+d.context,d.context,'input');
 edge(b,e,p,'resultado estrutural',gain);trim(b);return true;
}
// Memory of isolated motor experiments; separate from structural and human feedback.
function motorContext(obs){return toolContext(obs)+'|'+(obs.dimension===2?'2D':'3D');}
function motorStats(s,obs){
 const bucket=brain(s).motorMemory?.[motorContext(obs)]||{};
 return Object.values(bucket).filter(v=>v&&C.validMotorGenome(v.genome)&&Number.isSafeInteger(v.n)&&v.n>0&&Number.isSafeInteger(v.wins)&&v.wins>=0&&v.wins<=v.n&&Number.isFinite(v.mean)).map(v=>({...v,genome:{...v.genome},promoted:v.n>=3&&v.wins/v.n>=.6&&v.mean>.01}));
}
function chooseMotorGenome(s,obs,r=Math.random){
 const stats=motorStats(s,obs),pick=a=>a[Math.min(a.length-1,Math.floor(r()*a.length))],roll=r(),rank=stats.slice().sort((a,b)=>b.mean-a.mean),promising=rank.filter(v=>v.n<3&&v.mean>0&&v.wins>0),elite=rank.filter(v=>v.promoted);
 const options={topology:['corrente','arvore','reforcada'],pattern:C.MOTOR_PHASES,frequency:C.MOTOR_FREQS,amplitude:C.MOTOR_AMPS};
 let genome,policy;
 if(promising.length&&roll>.45){genome={...pick(promising.slice(0,3)).genome};policy='revalidação';}
 else if(elite.length&&roll>.7){genome={...pick(elite.slice(0,3)).genome};policy='reutilização';}
 else if(rank.length&&roll>.3){genome={...pick(rank.slice(0,5)).genome};const k=pick(Object.keys(options));genome[k]=pick(options[k].filter(x=>x!==genome[k]));policy='mutação';}
 else{genome=Object.fromEntries(Object.entries(options).map(([k,v])=>[k,pick(v)]));policy='exploração';}
 return {context:motorContext(obs),genome,id:C.motorGenomeId(genome),policy,roll};
}
function learnMotorGenome(s,d,trial,seed){
 if(!d||!C.validMotorGenome(d.genome)||d.id!==C.motorGenomeId(d.genome)||!/^g[+0-]\|v[+0-]\|c[+0-]\|[01](?:\|m)?\|(2D|3D)$/.test(d.context)||!Number.isFinite(trial?.improvement)||!Number.isInteger(seed)||seed<0||seed>4294967295)return false;
 const b=brain(s),mem=b.motorMemory||(b.motorMemory={}),bucket=mem[d.context]||(mem[d.context]={});
 const key=d.context+'|'+d.id+'|'+seed,recent=Array.isArray(b.motorRecent)?b.motorRecent:[];
 if(recent.includes(key))return false;
 let v=bucket[d.id];if(!v||!Number.isSafeInteger(v.n)||v.n<0||!Number.isSafeInteger(v.wins)||v.wins<0||v.wins>v.n||!Number.isFinite(v.mean))v=bucket[d.id]={genome:{...d.genome},n:0,wins:0,mean:0};
 const gain=clip(trial.improvement,-1,1);if(v.n<1000000){v.n++;if(gain>.01)v.wins++;v.mean=clip(v.mean+(gain-v.mean)/v.n,-1,1);}
 b.motorRecent=[...recent,key].slice(-128);
 const keys=Object.keys(bucket);if(keys.length>24){keys.sort((a,c)=>(bucket[a].mean+.005*Math.min(bucket[a].n,10))-(bucket[c].mean+.005*Math.min(bucket[c].n,10)));for(const k of keys.slice(0,keys.length-24))delete bucket[k];}
 const p=node(b,'motor-genome:'+d.id,d.id,'strategy'),e=node(b,'motor-context:'+d.context,d.context,'input');edge(b,e,p,'resultado motorizado',gain);trim(b);return true;
}

function curiosityStats(s){
 const b=brain(s),m=b.curiosity||{},dimension=s.dimension===2?2:3;
 const count=k=>Number.isSafeInteger(m[k])&&m[k]>=0?Math.min(m[k],1000000000):0;
 return {attempts:count('attempts'),evaluated:count('evaluated'),adopted:count('adopted'),rejected:count('rejected'),records:C.curiosityMemory(m.records,dimension)};
}
function recordCuriosity(s,item,creation){
 const t=item.audit?.reuse;if(t?.version!==2||!Array.isArray(t.trials)||t.trials.length>C.CURIOSITY_BUDGET)return;
 const b=brain(s),stats=curiosityStats(s),records=C.curiosityMemory(b.curiosity?.records);
 const inc=(n,v=1)=>Math.min(1000000000,n+v);
 const memory={attempts:inc(stats.attempts),evaluated:inc(stats.evaluated,t.trials.length),adopted:stats.adopted,rejected:stats.rejected,records};
 const accepted=t.adopted===true&&typeof t.selected==='string'&&t.selected.length<=100&&C.validDescriptor(t.descriptor,t.dimension);
 if(accepted){memory.adopted=inc(memory.adopted);memory.records=records.filter(x=>x.key!==t.selected||x.descriptor.dimension!==t.dimension).concat({key:t.selected,descriptor:t.descriptor}).slice(-C.CURIOSITY_MEMORY_LIMIT);}
 else memory.rejected=inc(memory.rejected);
 b.curiosity=memory;
 const strategy=node(b,'strategy:curiosity-v2','Curiosidade parametrizada','strategy');
 edge(b,strategy,creation,accepted?'descobriu':'rejeitou hipótese');
 for(const trial of t.trials){const id=node(b,'operator:curiosity:'+trial.layout,'Operador · '+trial.layout,'recipe');edge(b,strategy,id,trial.eligible?'hipótese elegível':'hipótese rejeitada');if(accepted&&trial.key===t.selected)edge(b,id,creation,'adotado');}
}

function functionStats(s,context){
 const b=brain(s),raw=b.functional?.[context];if(!raw||typeof raw!=='object')return [];
 const rows=[];for(const kind of C.FUNCTION_PLANS)for(const goal of C.FUNCTION_GOALS){
  const v=raw[kind+'|'+goal];if(!v||!Number.isSafeInteger(v.n)||v.n<1||v.n>1000000||!Number.isSafeInteger(v.wins)||v.wins<0||v.wins>v.n||!Number.isFinite(v.mean)||Math.abs(v.mean)>1)continue;
  rows.push({kind,goal,n:v.n,wins:v.wins,mean:v.mean,promoted:v.n>=3&&v.wins/v.n>=2/3&&v.mean>.025});
 }
 return rows;
}
function chooseFunction(s,objects,materialMode,r=Math.random){
 const context=C.functionContext(objects,materialMode),rows=functionStats(s,context),pairs=C.FUNCTION_PLANS.flatMap(kind=>C.FUNCTION_GOALS.map(goal=>({kind,goal})));
 const score=p=>{const v=rows.find(x=>x.kind===p.kind&&x.goal===p.goal);return v?v.mean+.2/Math.sqrt(v.n+1):.35;};
 const explore=r()<.3,pick=explore?pairs[Math.floor(r()*pairs.length)]:pairs.slice().sort((a,b)=>score(b)-score(a))[0];
 return {...pick,context,policy:explore?'exploração':'ganho observado + incerteza'};
}
function learnFunction(s,item,decision,trial){
 if(!item||item!==s.last||!item.audit||item.audit.functionalExperiment||!decision||!C.FUNCTION_PLANS.includes(decision.kind)||!C.FUNCTION_GOALS.includes(decision.goal)||trial?.version!==1||trial.skipped||trial.kind!==decision.kind||trial.context!==decision.context||!/^bench1\|3D\|(uniforme|variado)\|(2-4|5-8|9-12)$/.test(decision.context)||!Array.isArray(trial.evaluations)||trial.evaluations.length!==3||new Set(trial.evaluations.map(x=>x.seed)).size!==3||trial.evaluations.some(x=>!Number.isInteger(x.seed)||x.seed<0||x.seed>4294967295))return false;
 const metric=decision.goal==='transmissao'?'transmission':'stability',values=trial.evaluations.map(e=>e[metric]);if(values.some(x=>!Number.isFinite(x)||Math.abs(x)>1))return false;
 const b=brain(s),key=decision.kind+'|'+decision.goal,all=b.functional||(b.functional={}),bucket=all[decision.context]||(all[decision.context]={});
 const gain=values.reduce((a,b)=>a+b,0)/values.length,won=values.every(x=>x>.025);
 const old=functionStats(s,decision.context).find(x=>x.kind===decision.kind&&x.goal===decision.goal);
 const v=bucket[key]={n:old?.n||0,wins:old?.wins||0,mean:old?.mean||0};
 if(v.n<1000000){v.n++;v.wins+=won?1:0;v.mean+=(gain-v.mean)/v.n;}
 const status=functionStats(s,decision.context).find(x=>x.kind===decision.kind&&x.goal===decision.goal);
 item.audit.functionalExperiment={decision,trial,gain,won,validated:status,applied:false};
 const strategy=node(b,'strategy:function-bench','Bancada funcional causal','strategy'),op=node(b,'function-plan:'+decision.kind,'Mecanismo · '+decision.kind,'recipe'),goal=node(b,'function-goal:'+decision.goal,'Função · '+decision.goal,'concept');
 edge(b,strategy,op,'experimentou');edge(b,op,goal,'ganho causal medido',gain);edge(b,op,goal,won?'efeito consistente':'efeito insuficiente');if(b.last?.creation){edge(b,b.last.creation,op,'ensaiado com');edge(b,b.last.creation,goal,won?'demonstrou no ensaio':'não demonstrou no ensaio');}trim(b);return true;
}

const TRANSFER_WINDOW=12;
const FUNCTION_CONTEXTS=['uniforme','variado'].flatMap(m=>['2-4','5-8','9-12'].map(n=>'bench1|3D|'+m+'|'+n));
function transferRows(s,context){
 if(!FUNCTION_CONTEXTS.includes(context))return [];
 const raw=brain(s).functionTransfer?.[context],rows=[];
 for(const kind of C.FUNCTION_PLANS)for(const goal of C.FUNCTION_GOALS){
  const id=kind+'|'+goal,record=raw?.[id],seen=new Set(),history=[];
  if(Array.isArray(record))for(const v of record.slice(-TRANSFER_WINDOW)){
   if(!v||typeof v.fingerprint!=='string'||!v.fingerprint.length||v.fingerprint.length>4096||seen.has(v.fingerprint)||!Number.isFinite(v.gain)||Math.abs(v.gain)>1||typeof v.won!=='boolean')continue;
   seen.add(v.fingerprint);history.push({fingerprint:v.fingerprint,gain:v.gain,won:v.won});
  }
  if(!history.length)continue;
  const n=history.length,wins=history.filter(v=>v.won).length,mean=history.reduce((a,v)=>a+v.gain,0)/n;
  rows.push({id,kind,goal,context,n,wins,mean,ready:n>=4&&wins/n>=.75&&mean>.025,history});
 }
 return rows;
}
function toolCatalog(s){
 const rows=[];for(const context of FUNCTION_CONTEXTS){
  const transfer=transferRows(s,context);
  for(const v of functionStats(s,context)){
   const id=v.kind+'|'+v.goal,t=transfer.find(x=>x.id===id);
   if(v.promoted||t)rows.push({id,context,kind:v.kind,goal:v.goal,discovery:v,transfer:t||null,ready:!!(v.promoted&&t?.ready)});
  }
 }
 return rows;
}
function chooseTransfer(s,objects,materialMode,r=Math.random){
 const context=C.functionContext(objects,materialMode),fingerprint=C.functionFingerprint(objects);
 if(!fingerprint)return null;
 const candidates=toolCatalog(s).filter(x=>x.context===context&&x.discovery.promoted&&!x.transfer?.history.some(v=>v.fingerprint===fingerprint));
 if(!candidates.length)return null;
 const min=Math.min(...candidates.map(x=>x.transfer?.n||0)),pool=candidates.filter(x=>(x.transfer?.n||0)===min);
 const x=pool[Math.min(pool.length-1,Math.floor(r()*pool.length))];
 return {kind:x.kind,goal:x.goal,context,fingerprint,priorReady:x.ready};
}
function learnTransfer(s,item,decision,trial,materialMode){
 if(!item||item!==s.last||!item.audit||item.audit.toolTransfer||!decision||!FUNCTION_CONTEXTS.includes(decision.context)||trial?.version!==1||trial.skipped||trial.kind!==decision.kind||trial.context!==decision.context||!Array.isArray(trial.evaluations)||trial.evaluations.length!==3)return false;
 if(!Array.isArray(item.preview)||C.functionContext(item.preview,materialMode)!==decision.context||C.functionFingerprint(item.preview)!==decision.fingerprint||trial.fingerprint!==decision.fingerprint)return false;
 const candidate=toolCatalog(s).find(x=>x.context===decision.context&&x.kind===decision.kind&&x.goal===decision.goal&&x.discovery.promoted);
 if(!candidate||candidate.transfer?.history.some(v=>v.fingerprint===decision.fingerprint))return false;
 const metric=decision.goal==='transmissao'?'transmission':'stability',values=trial.evaluations.map(e=>e[metric]);
 if(new Set(trial.evaluations.map(e=>e.seed)).size!==3||trial.evaluations.some(e=>!Number.isInteger(e.seed)||e.seed<0||e.seed>4294967295)||values.some(v=>!Number.isFinite(v)||Math.abs(v)>1))return false;
 const gain=values.reduce((a,b)=>a+b,0)/3,won=values.every(v=>v>.025),b=brain(s);
 const all=b.functionTransfer||(b.functionTransfer={}),bucket=all[decision.context]||(all[decision.context]={});
 bucket[candidate.id]=[...(candidate.transfer?.history||[]),{fingerprint:decision.fingerprint,gain,won}].slice(-TRANSFER_WINDOW);
 const status=transferRows(s,decision.context).find(x=>x.id===candidate.id);
 item.audit.toolTransfer={decision,trial,gain,won,status:{n:status.n,wins:status.wins,mean:status.mean,ready:status.ready},applied:false};
 const tool=node(b,'tool:bench:'+decision.context+':'+candidate.id,'Ferramenta · '+decision.kind+' / '+decision.goal,'recipe'),goal=node(b,'function-goal:'+decision.goal,'Função · '+decision.goal,'concept');
 edge(b,tool,goal,'transferência medida',gain);edge(b,tool,goal,won?'transferência favorável':'transferência insuficiente');
 if(b.last?.creation)edge(b,b.last.creation,tool,'retestou ferramenta');trim(b);return true;
}
function recordObjectLifecycle(b,item,creation){
 const lifecycle=item.audit?.objectLifecycle;if(!lifecycle)return;
 const experiment=item.audit.reuse,ids=[];
 for(const o of item.preview||[]){if(!o.objectId)continue;const id=node(b,'object:'+o.objectId,o.kind+' · '+o.objectId+' · G'+o.generation,'object');ids.push(id);edge(b,creation,id,'materializou');}
 if(experiment?.parents?.length){const hypothesis=node(b,'hypothesis:'+creation,'E se? '+(experiment.selected||'sem adoção'),'hypothesis');edge(b,creation,hypothesis,experiment.adopted?'adotou':'avaliou');for(const parent of experiment.parents){const key='object:'+parent,p=b.nodes[key]||b.coldNodes?.[key],id=node(b,key,p?.label||parent,'object');edge(b,id,hypothesis,'origem');if(experiment.adopted)for(const child of ids)edge(b,id,child,'recombinado em');}}
 for(const removed of lifecycle.removed){const key='object:'+removed.id,p=b.nodes[key]||b.coldNodes?.[key],id=node(b,key,p?.label||removed.kind+' · '+removed.id,'object');edge(b,id,creation,lifecycle.reason==='replacement'?'retirado por substituição':'retirado por capacidade');}
}
function recipeLearn(b,k,reward){if(!C.RECIPES.includes(k))return;const stats=b.recipeStats||(b.recipeStats={});const a=stats[k]||(stats[k]={n:0,mean:0});a.n++;a.mean=clip(a.mean+(reward-a.mean)*.08,-1,1);}
function commit(s,result,d,engine,simulation=false){let history=s.archive.slice(-12),item=C.commit(s,result,d,engine),b=brain(s);item.novelty=structuralNovelty(item.signatures,history);if(!simulation)delete b.pinnedLive;b.experience++;if(simulation)b.simulated++;else behaviorEvent(s,'creations',d.mode);let m=node(b,'mode:'+d.mode,d.mode,'strategy'), c=node(b,simulation?'simulation:'+d.mode+':'+(item.recipe||'outra'):'creation:'+b.experience,simulation?'Treino · '+d.mode+' · '+(item.recipe||'outra'):item.title,simulation?'strategy':'creation');edge(b,m,c,'gerou');if(d.offered||d.source){let a=d.offered||d.source,i=node(b,sourceId(a),a.name,'input');edge(b,i,c,item.source?'utilizado':'ignorado');if(item.source)edge(b,i,m,'inspirou');}for(let k of new Set(result.objects.map(o=>o.kind))){let n=node(b,'shape:'+k,k,'shape');edge(b,m,n,'combinou');edge(b,c,n,'contém');}let x=d.features||features(s,d);b.counts[d.mode]++;let reward=(item.novelty-.5)*.8-.15*(s.archive.slice(-5,-1).filter(a=>a.mode===d.mode).length/4);learn(b,d.mode,x,reward,.035);if(item.recipe){const rec=node(b,'recipe:'+item.recipe,item.recipe,'recipe');edge(b,m,rec,'escolheu');edge(b,rec,c,'compôs');recipeLearn(b,item.recipe,reward);}b.last={recipe:item.recipe,mode:d.mode,x,creation:c,source:item.source&&d.source?sourceId(d.source):null};if(!simulation){recordObjectLifecycle(b,item,c);recordCuriosity(s,item,c);}trim(b);return item;}
function feedback(s,value){let b=brain(s);if(!b.last||!s.last)return false;C.feedback(s,value);if(s.last.audit?.regionPlacement&&!s.last.audit.regionPlacement.feedback){if(learnRegion(s,s.last.audit.regionPlacement,value))s.last.audit.regionPlacement.feedback=clip(value,-1,1);}if(s.last.audit?.placement&&!s.last.audit.placement.feedback){if(learnLayout(s,s.last.audit.placement,value))s.last.audit.placement.feedback=clip(value,-1,1);}let {mode,x,creation,source}=b.last;learn(b,mode,x,clip(value,-1,1),.16);recipeLearn(b,b.last.recipe,clip(value,-1,1));b.feedback++;behaviorEvent(s,value>0?'positive':'negative',mode);let f=node(b,value>0?'feedback:yes':'feedback:no',value>0?'Gostei':'Não gostei','feedback');node(b,'mode:'+mode,mode,'strategy');if(b.nodes[creation])edge(b,creation,f,'avaliado');edge(b,'mode:'+mode,f,'avaliado');const event=node(b,'feedback-event:'+b.feedback,'Avaliação '+b.feedback+' · '+(value>0?'Gostei':'Não gostei'),'feedback');edge(b,event,f,'tipo de avaliação');edge(b,'mode:'+mode,event,'avaliado');if(b.nodes[creation])edge(b,creation,event,'avaliado');if(source&&b.nodes[source])edge(b,source,'mode:'+mode,'inspirou',value);trim(b);return true;}
function chooseRegion(s,room,dimension,r=Math.random){
 const cells=C.regionCells(room,dimension),memory=brain(s).regionPreferences?.[dimension]||{};
 const scores=Object.fromEntries(cells.map(c=>[c.id,(Number.isFinite(memory[c.id]?.mean)?clip(memory[c.id].mean,-1,1):0)+.3/Math.sqrt(1+(memory[c.id]?.n||0))]));
 const roll=r(),epsilon=.3,maximum=Math.max(...Object.values(scores)),pool=roll<epsilon?cells:cells.filter(c=>scores[c.id]===maximum);
 return {id:pool[Math.min(pool.length-1,Math.floor(r()*pool.length))].id,dimension,room:{...room},policy:roll<epsilon?'exploração':'preferência e novidade',scores,roll};
}
function learnRegion(s,d,value){
 if(!d||d.applied!==true||![2,3].includes(d.dimension)||!C.regionCells(C.roomShape(),d.dimension).some(c=>c.id===d.id)||!Number.isFinite(value))return false;
 const b=brain(s),mem=b.regionPreferences||(b.regionPreferences={}),bucket=mem[d.dimension]||(mem[d.dimension]={}),v=bucket[d.id]||(bucket[d.id]={n:0,mean:0});
 if(!Number.isFinite(v.mean)||!Number.isSafeInteger(v.n)||v.n<0){v.n=0;v.mean=0;}v.n=Math.min(1000000,v.n+1);v.mean=clip(v.mean+(clip(value,-1,1)-v.mean)/Math.min(100,v.n),-1,1);
 const n=node(b,'region:'+d.id,'Região '+d.id,'input'),m=node(b,'strategy:regional-build','Construção regional','strategy');edge(b,m,n,'avaliação de região',value);trim(b);return true;
}
// Share only observed regional arrivals, never another entity's personal feedback.
function shareRegions(sender,receiver,senderId){
 if(sender===receiver||!Number.isSafeInteger(senderId)||senderId<1)return 0;
 const source=brain(sender).explorationVisits||{},b=brain(receiver),reports=b.peerRegions||(b.peerRegions={});let count=0;
 for(const id of C.regionCells(C.roomShape(),3).map(x=>x.id)){
  const visits=source[id];if(!Number.isSafeInteger(visits)||visits<=0)continue;
  const key=senderId+':'+id;if((reports[key]||0)>=visits)continue;
  reports[key]=Math.min(visits,1000000);count++;
  const p=node(b,'peer:'+senderId,'CAIN '+senderId,'input'),n=node(b,'region:'+id,'Região '+id,'input');edge(b,p,n,'relatou visita',1);
 }
 trim(b);return count;
}
function recordExploration(s,id){if(!/^[012-]+,[012-]+,[012-]+$/.test(id)||!id.split(',').every(k=>['-1','0','1'].includes(k)))return false;const b=brain(s),v=b.explorationVisits||(b.explorationVisits={});v[id]=Math.min(1000000,(v[id]||0)+1);const n=node(b,'region:'+id,'Região '+id,'input'),m=node(b,'strategy:explore','Exploração espacial','strategy');edge(b,m,n,'visitou');trim(b);return true;}
function fork(s){let copy=JSON.parse(JSON.stringify(s));copy.objects=[];copy.last=null;brain(copy).last=null;delete brain(copy).pinnedLive;brain(copy).behavior={};return copy;}
const api={toolCatalog,chooseTransfer,learnTransfer,transferRows,functionStats,chooseFunction,learnFunction,curiosityStats,sourceId,recallDecision,observeVisual,behaviorProfile,chooseRegion,learnRegion,shareRegions,maxColdNodes,maxColdEdges,recordExploration,brain,offer,decide,commit,feedback,fork,features,predict,structuralNovelty,chooseLayout,learnLayout,layoutContext,chooseTool,learnTool,toolContext,combinationStats,chooseCombination,learnCombination,sequenceStats,chooseSequence,learnSequence,genomeStats,chooseGenome,compareGenome,learnGenome,structureStats,chooseStructure,learnStructure,motorStats,chooseMotorGenome,learnMotorGenome,maxNodes,maxEdges};if(typeof module!=='undefined')module.exports=api;else root.Brain=api;
})(globalThis);
