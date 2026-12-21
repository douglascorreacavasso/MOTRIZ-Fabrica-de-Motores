(function(root){'use strict';const C=typeof module!=='undefined'?require('./project.js'):root.SGCore,copy=C.clone,clamp=C.clamp,H=typeof module!=='undefined'?require('./rig.js'):root.SGRig,N=typeof module!=='undefined'?require('./navigation.js'):root.SGNav,S=typeof module!=='undefined'?require('./solidity.js'):root.SGSolid;
function terrain(p,x,z){if(p.environment.biome!=='valley')return 0;let r=Math.max(0,(Math.max(Math.abs(x),Math.abs(z))-p.area*.27)/Math.max(1,p.area*.23));return r*r*(2.4+1.5*Math.sin(x*.21+z*.15)**2)}
const G=typeof module!=='undefined'?require('./geometry.js'):root.SGGeometry;
const runtimeMeshes=new WeakSet(),localCache=new WeakMap();
// Runtime mesh topology and bind data are immutable during a simulation.
// Cache local deformed vertices per pose; reuse exact yaw bounds across translations.
// Public queries on editor entities are intentionally uncached.
function bounds(e){
 if(!e.mesh||!runtimeMeshes.has(e.mesh))return S.bounds(e);
 const key=e.rig?.pose||e.mesh,size=e.size.join(','),weights=e.rig?.weights,fit=e.rig?.fit;let item=localCache.get(key);
 if(!item||item.mesh!==e.mesh||item.size!==size||item.weights!==weights||item.fit!==fit){item={mesh:e.mesh,size,weights,fit,verts:G.localVertices(e),yaw:new Map()};localCache.set(key,item);}
 const angle=((e.rotationY%360)+360)%360;let box=item.yaw.get(angle);
 if(!box){box=G.worldBounds({...e,rotationY:angle,position:[0,0,0]},item.verts);if(item.yaw.size>=32)item.yaw.clear();item.yaw.set(angle,box);}
 return box.map(v=>v.map((x,i)=>x+e.position[i]));
}
function overlap(a,b){return [0,1,2].every(i=>a[0][i]<b[1][i]-1e-7&&a[1][i]>b[0][i]+1e-7)}
function clipAt(c,t){let total=c.duration+c.pause,t0=((t%total)+total)%total,k=c.keys;let time=Math.min(t0,c.duration),i=1;while(i<k.length-1&&k[i].t<time)i++;let a=k[i-1],b=k[i],f=(time-a.t)/(b.t-a.t);return {position:a.position.map((v,j)=>v+(b.position[j]-v)*f),rotationY:a.rotationY+(b.rotationY-a.rotationY)*f,waiting:t0>=c.duration}}
function create(p){C.validate(p);const scene=copy(p);for(const e of scene.entities){if(e.mesh)runtimeMeshes.add(e.mesh);if(e.mesh&&S.solid(e)&&!S.closedSolid(e.mesh).valid)throw Error((e.rig?'Corpo inválido':'Malha sólida inválida')+' antes da simulação: '+e.name+' — audite e repare a topologia');if(!e.rig)continue;const v=H.deform(e.mesh,e.rig,e.size);if(!S.closedSolid(e.mesh,v).valid||v.some(q=>q[1]<-1e-7))throw Error('Corpo inválido antes da simulação: '+e.name+' — audite e reconstrua ou corrija a malha/pose');}return {p:scene,original:copy(p.entities),t:0,acc:0,events:[],motionEvents:[],diagnostics:[],vel:Object.fromEntries(p.entities.map(e=>[e.id,[0,0,0]])),actors:Object.fromEntries(p.actors.map(a=>[a.id,{state:a.initial,age:0,way:0,task:0,taskAge:0,inventory:[],path:null,replan:0,motionTime:0,motionName:'',motionRejected:0,taskRejected:0,failure:null,health:100}]))}}
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[2]-b[2]);
function blockedMotion(s,e,q,exclude=new Set(),pivot={}){if(!S.solid(e))return false;const a=bounds(e);return s.p.entities.some(o=>o!==e&&!exclude.has(o.id)&&S.solid(o)&&S.angularSweep(e,o,q,o,{...pivot,boxA:a,boxB:bounds(o)}));}
function move(s,e,target,speed,dt){let d=dist(e.position,target);if(d<1e-6)return;let k=Math.min(1,speed*dt/d),next=e.position.map((v,i)=>i===1?v:v+(target[i]-v)*k);next[1]=terrain(s.p,next[0],next[2]);const lim=s.p.area/2;next[0]=clamp(next[0],-lim+e.size[0]/2,lim-e.size[0]/2);next[2]=clamp(next[2],-lim+e.size[2]/2,lim-e.size[2]/2);const heading=Math.atan2(next[0]-e.position[0],next[2]-e.position[2])*180/Math.PI,turn=((heading-e.rotationY+180)%360+360)%360-180;let q={...e,position:next,rotationY:e.rotationY+turn};if(!blockedMotion(s,e,q)){e.rotationY=q.rotationY;e.position=next}}
// Check each displayed sample, reuse the result for repeated animation cycles.
const poseCache=new WeakMap();
function applySafePose(s,e,clip,time,exact=false){
 const raw=clip.loop?((time%clip.duration)+clip.duration)%clip.duration:Math.min(time,clip.duration),phase=exact&&clip.loop&&time>0&&(raw<1e-9||clip.duration-raw<1e-9)?clip.duration:raw,sampleTime=exact||phase>=clip.duration?phase:Math.floor(phase*24+1e-8)/24,key=JSON.stringify([clip,sampleTime]);
 let cache=poseCache.get(e);if(!cache){cache=new Map();poseCache.set(e,cache);}let sample=cache.get(key);
 if(!sample){const pose=H.sample({...clip,loop:false},sampleTime),v=H.deform(e.mesh,e.rig,e.size,pose),box=[[0,1,2].map(i=>Math.min(...v.map(q=>q[i]))),[0,1,2].map(i=>Math.max(...v.map(q=>q[i])))];sample={pose,box,safe:box[0][1]>=-1e-7&&S.validSurface(e.mesh,v)};if(cache.size>=2048)cache.clear();cache.set(key,sample);}
 if(!sample.safe)return 'POSE_SURFACE';
 const q={...e,rig:{...e.rig,pose:sample.pose}};
 if(S.solid(e)&&s.p.entities.some(o=>o!==e&&S.solid(o)&&S.volume(bounds(q),bounds(o))>S.volume(bounds(e),bounds(o))+1e-8))return 'POSE_CONTACT';
 e.rig.pose=sample.pose;return null;
}
function diagnostic(s,id,code,details={}){const record={t:s.t,id,code,...details};s.diagnostics.push(record);if(s.diagnostics.length>200)s.diagnostics.shift();}
function animate(s,e,m,dt,moving,action){
 if(!e.rig){if(action){m.taskRejected++;if(m.taskRejected===1)diagnostic(s,e.id,'POSE_NO_RIG');}return [];}
 const settings=e.rig.motion;if(!settings&&!action)return [];
 const name=action||(settings.mode==='auto'?(moving?(settings.gait||'walk'):'idle'):'custom');
 if(m.motionName!==name){m.motionTime=0;m.motionName=name;m.motionRejected=0;}
 const previous=m.motionTime;m.motionTime+=dt*(settings?.speed??1);const clip=name==='custom'?settings.clip:H.library[name],emitted=[];
 function reject(code,event){m.motionRejected++;if(action)m.taskRejected++;if(event||m.motionRejected===1)diagnostic(s,e.id,code,{motion:name,...(event?{event:event.name,clipTime:event.t}:{clipTime:m.motionTime})});}
 // Exact marker pose must be accepted independently of 24 Hz visual sampling.
 const events=H.crossedEvents(clip,previous,m.motionTime);
 for(const event of events){const reason=applySafePose(s,e,clip,event.t,true);if(reason){reject(reason,event);continue;}emitted.push(event);s.motionEvents.push({t:s.t,id:e.id,motion:name,event:event.name,clipTime:event.t});if(s.motionEvents.length>200)s.motionEvents.shift();}
 // Keep the last exact accepted marker pose for this tick; do not overwrite
 // it with an earlier quantized sample. Non-event frames use bounded sampling.
 if(!events.length){const reason=applySafePose(s,e,clip,m.motionTime);if(reason)reject(reason);}
 return emitted;
}
function navigateTask(s,a,e,m,target,radius,dt,accept){
 m.replan-=dt;if(m.replan<=0){m.path=N.plan(s.p,e,target,radius,accept);m.replan=.65;}if(m.path?.length){while(m.path.length&&dist(e.position,m.path[0])<.06)m.path.shift();if(m.path.length){const before=e.position.slice();move(s,e,m.path[0],a.speed,dt);return dist(before,e.position)>1e-7;}}return false;
}
function duelStep(s,a,e,m,t,dt){
 const victim=s.actors[t.target],target=s.p.entities.find(o=>o.id===t.target),item=s.p.entities.find(o=>o.id===t.item);
 if(!victim||!target||!item||!m.inventory.includes(item.id)||!e.rig){m.state='blocked';return false;}
 if(victim.health<=0)return true;
 const boxes=N.obstacles(s.p,e,0,target.id),visible=q=>N.clear(q,target.position,boxes),range=item.ability.range;
 if(dist(e.position,target.position)<=range&&visible(e.position)){
  m.state='action';e.rotationY=Math.atan2(target.position[0]-e.position[0],target.position[2]-e.position[2])*180/Math.PI;
  for(const event of animate(s,e,m,dt,false,'shoot')||[]){if(event.name==='virtual-fire'){victim.health=Math.max(0,victim.health-item.ability.damage);s.events.push({t:s.t,id:e.id,from:'virtual-fire',to:'hit:'+target.id+':'+victim.health});if(s.events.length>200)s.events.shift();}}
  return victim.health===0;
 }
 const moving=navigateTask(s,a,e,m,target.position,range,dt,visible);m.state=moving?'navigate':'blocked';animate(s,e,m,dt,moving);return false;
}
function taskStep(s,a,e,m,dt){
 if(m.failure){m.state='failed';return;}const task=a.tasks[m.task];if(!task){m.state='done';if(e.rig?.motion?.mode==='auto')animate(s,e,m,dt,false);return;}
 m.taskAge+=dt;let action=null,moving=false,done=false;
 if(task.kind==='duel'){done=duelStep(s,a,e,m,task,dt);if(!done)return;}
 else if(task.kind==='play'){m.state='action';action=task.motion;done=m.taskAge>=task.seconds;}
 else{const item=task.kind==='collect'?s.p.entities.find(o=>o.id===task.target):null,target=item?.position||task.position;
 if(!target||item?.collectedBy&&item.collectedBy!==e.id){m.state='blocked';return;}
 if(dist(e.position,target)<=task.radius){if(item){item.collectedBy=e.id;if(!m.inventory.includes(item.id))m.inventory.push(item.id);}done=true;}
 else{m.replan-=dt;if(m.replan<=0){m.path=N.plan(s.p,e,target,task.radius);m.replan=.65;}if(m.path?.length){while(m.path.length&&dist(e.position,m.path[0])<.06)m.path.shift();if(m.path.length){const before=e.position.slice();move(s,e,m.path[0],a.speed,dt);moving=dist(before,e.position)>1e-7;}}m.state=moving?'navigate':'blocked';}}
 if(task.kind!=='duel')animate(s,e,m,dt,moving,action);
 if(done&&task.kind==='play'&&m.taskRejected){m.failure={task:m.task,code:'ACTION_POSE_REJECTED',rejected:m.taskRejected};m.state='failed';diagnostic(s,e.id,m.failure.code,m.failure);return;}
 if(done){s.events.push({t:s.t,id:a.id,from:m.state,to:'task:'+task.kind+':done'});if(s.events.length>200)s.events.shift();m.task++;m.taskAge=0;m.taskRejected=0;m.path=null;m.replan=0;m.motionName='';}
}
function tick(s,dt,input={}){s.t+=dt;let es=s.p.entities,player=s.p.actors.find(a=>a.kind==='player'),pe=es.find(e=>e.id===player?.id);
 for(let a of s.p.actors){let e=es.find(e=>e.id===a.id),m=s.actors[a.id];m.age+=dt;if(m.health<=0){m.state='defeated';continue;}if(a.kind==='npc'&&a.tasks?.length){taskStep(s,a,e,m,dt);continue;}const old=e.position.slice();if(a.kind==='player'){let x=clamp(Number(input.x)||0,-1,1),z=clamp(Number(input.z)||0,-1,1);move(s,e,[e.position[0]+x,e.position[1],e.position[2]+z],a.speed,dt);animate(s,e,m,dt,dist(old,e.position)>1e-7);continue}let dp=pe?dist(e.position,pe.position):Infinity,home=dist(e.position,a.home);let r=a.rules.find(r=>r.from===m.state&&r.to!==m.state&&(r.event==='always'||r.event==='near'&&!!pe&&dp<=r.value||r.event==='far'&&!!pe&&dp>=r.value||r.event==='timer'&&m.age>=r.value||r.event==='arrived'&&home<=r.value));if(r&&r.to!==m.state){s.events.push({t:s.t,id:a.id,from:m.state,to:r.to});if(s.events.length>200)s.events.shift();m.state=r.to;m.age=0}let target=m.state==='follow'?pe?.position:m.state==='return'?a.home:m.state==='patrol'?a.route[m.way]:null;if(target){if(m.state==='patrol'&&dist(e.position,target)<.1)m.way=(m.way+1)%a.route.length;else move(s,e,target,a.speed,dt)}animate(s,e,m,dt,dist(old,e.position)>1e-7);}
 for(let c of s.p.clips){let e=es.find(e=>e.id===c.target),v=clipAt(c,s.t),origin=s.original.find(o=>o.id===e.id),angle=(v.rotationY-origin.rotationY)*Math.PI/180,cs=Math.cos(angle),sn=Math.sin(angle),group=es.filter(o=>o.id===e.id||(e.group&&o.group===e.group)),ids=new Set(group.map(o=>o.id)),next=group.map(o=>{if(o===e)return {...o,position:v.position,rotationY:v.rotationY};let old=s.original.find(x=>x.id===o.id),dx=old.position[0]-origin.position[0],dz=old.position[2]-origin.position[2];return {...o,position:[v.position[0]+cs*dx+sn*dz,v.position[1]+old.position[1]-origin.position[1],v.position[2]-sn*dx+cs*dz],rotationY:old.rotationY+v.rotationY-origin.rotationY};});if(group.some((o,i)=>blockedMotion(s,o,next[i],ids,{pivotA:e.position,nextPivotA:v.position})))continue;for(let i=0;i<group.length;i++)Object.assign(group[i],{position:next[i].position,rotationY:next[i].rotationY});}
 for(let e of es){if(e.body!=='dynamic')continue;let v=s.vel[e.id];for(let axis of [0,2,1]){v[axis]=clamp(v[axis]+s.p.gravity[axis]*dt,-50,50);let q={...e,position:e.position.slice()};q.position[axis]+=v[axis]*dt;if(axis!==1){let h=s.p.area/2-e.size[axis]/2;if(Math.abs(q.position[axis])>h){v[axis]*=-e.restitution;continue}}
 let floor=terrain(s.p,q.position[0],q.position[2]);if(axis===1&&q.position[1]<floor){q.position[1]=floor;v[1]=Math.abs(v[1])*e.restitution;v[0]*=1-e.friction*dt*10;v[2]*=1-e.friction*dt*10}
 let hit=es.find(o=>o!==e&&S.solid(e)&&S.solid(o)&&S.angularSweep(e,o,q,o,{boxA:bounds(e),boxB:bounds(o)}));if(hit){if(axis===1&&v[1]<0&&e.position[1]>=bounds(hit)[1][1]-1e-6){e.position[1]=bounds(hit)[1][1];v[1]=-v[1]*e.restitution}else v[axis]*=-e.restitution}else e.position=q.position}
 }
}
function step(s,dt,input={}){if(!Number.isFinite(dt)||dt<0)throw Error('dt inválido');s.acc+=Math.min(dt,.25);while(s.acc>=1/120){tick(s,1/120,input);s.acc-=1/120}return s}
const api={terrain,bounds,overlap,clipAt,create,step};if(typeof module!=='undefined')module.exports=api;else root.SGRuntime=api;
})(globalThis);
