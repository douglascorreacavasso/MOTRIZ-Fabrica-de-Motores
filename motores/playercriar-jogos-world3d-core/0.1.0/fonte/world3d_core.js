'use strict';
(function(G){
const Contact=typeof module==='object'&&module.exports?require('./solid_contact.js'):G.PlayerSolidContact;
const TYPES=['chao','cubo','moeda','inicio','chegada','inimigo'],solid=o=>o.t==='chao'||o.t==='cubo',copy=o=>JSON.parse(JSON.stringify(o)),finite=v=>Number.isFinite(v)&&Math.abs(v)<=1000;
const sizes={chao:[6,1,6],cubo:[2,1,2],moeda:[.35,.35,.35],inicio:[.7,1,.7],chegada:[.8,1,.8],inimigo:[.7,1,.7]},colors={chao:'#7a9a62',cubo:'#b48e72',moeda:'#f5d05e',inicio:'#6ae2d5',chegada:'#73e18c',inimigo:'#ed897a'};
function box(o){const p=[o.x,o.y,o.z],s=[o.w,o.h,o.d];return {min:p.map((v,k)=>v-s[k]/2),max:p.map((v,k)=>v+s[k]/2)};}
function object(t,p=[0,0,0]){if(!TYPES.includes(t))throw Error('Tipo inválido');const [w,h,d]=sizes[t];return {t,x:p[0],y:p[1],z:p[2],w,h,d,cor:colors[t]};}
const FACE_KEYS=['front','right','top','back','left','bottom'];
// R36: discrete orthographic camera; fixed world-space face UVs and independent camera orientation.
const FACE_GEOMETRY={
 front:{ids:[4,5,7,6],shade:.72,normal:[0,0,1]},right:{ids:[1,3,7,5],shade:.84,normal:[1,0,0]},top:{ids:[2,6,7,3],shade:1,normal:[0,1,0]},
 back:{ids:[1,0,2,3],shade:.72,normal:[0,0,-1]},left:{ids:[4,6,2,0],shade:.84,normal:[-1,0,0]},bottom:{ids:[4,0,1,5],shade:1,normal:[0,-1,0]}
};
// R37: orthographic orbit; preserve legacy discrete camera.
const cameraClamp=(v,d,a,b)=>Number.isFinite(v)?Math.max(a,Math.min(b,v)):d;
const dot3=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
function orbit(input={}){
 const azimuth=Number.isFinite(input.azimuth)?((input.azimuth%360)+360)%360:32,elevation=cameraClamp(input.elevation,30,-89,89),zoom=cameraClamp(input.zoom,1,.15,8);
 const pan=Array.isArray(input.pan)&&input.pan.length===2?input.pan.map(v=>cameraClamp(v,0,-4,4)):[0,0];
 const target=Array.isArray(input.target)&&input.target.length===3&&input.target.every(v=>Number.isFinite(v)&&Math.abs(v)<=1000)?input.target.slice():null;
 return {mode:'orbit',azimuth,elevation,zoom,pan,target};
}
function orbitFrom(input={}){
 if(input.mode==='orbit')return orbit(input);
 const v=camera(input).view;return orbit({azimuth:Math.atan2(v[0],v[2])*180/Math.PI,elevation:Math.atan2(v[1],Math.hypot(v[0],v[2]))*180/Math.PI});
}
function orbitCamera(input){
 const o=orbit(input),a=o.azimuth*Math.PI/180,e=o.elevation*Math.PI/180,right=[Math.cos(a),0,-Math.sin(a)],up=[-Math.sin(a)*Math.sin(e),Math.cos(e),-Math.cos(a)*Math.sin(e)],view=[Math.sin(a)*Math.cos(e),Math.sin(e),Math.cos(a)*Math.cos(e)];
 const transform=p=>[dot3(p,right),dot3(p,up),dot3(p,view)],inverse=([x,y,z])=>right.map((v,i)=>v*x+up[i]*y+view[i]*z);
 return {...o,transform,inverse,view,visible:FACE_KEYS.filter(k=>dot3(FACE_GEOMETRY[k].normal,view)>1e-9)};
}
function orbitMove(input,{dx=0,dy=0,pan=false,zoomFactor=1}={}){
 const o=orbitFrom(input),x=cameraClamp(dx,0,-2000,2000),y=cameraClamp(dy,0,-2000,2000);
 return orbit({...o,azimuth:o.azimuth+(pan?0:x*.4),elevation:o.elevation+(pan?0:y*.4),pan:pan?[o.pan[0]+x/800,o.pan[1]+y/450]:o.pan,zoom:o.zoom*cameraClamp(zoomFactor,1,.1,10)});
}
function camera(input={}){
 if(input?.mode==='orbit')return orbitCamera(input);
 const yaw=Number.isInteger(input?.yaw)?((input.yaw%4)+4)%4:0,below=input?.below===true;
 const transform=([x,y,z])=>{const [u,v]=[[x,z],[-z,x],[-x,-z],[z,-x]][yaw];return [u,below?-y:y,v];};
 const inverse=([x,y,z])=>{const [u,v]=[[x,z],[z,-x],[-x,-z],[-z,x]][yaw];return [u,below?-y:y,v];};
 const pairs=[['front','right'],['right','back'],['back','left'],['left','front']];
 const visible=[...pairs[yaw],below?'bottom':'top'],view=inverse([.62,.667,1]);
 return {yaw,below,transform,inverse,visible,view};
}
function cameraForFace(face,input={}){
 const c=camera(input);
 if(input.mode==='orbit'){
  const o=orbit(input);if(!FACE_KEYS.includes(face)||c.visible.includes(face))return o;
  const angle={front:0,right:90,back:180,left:270};
  return orbit({...o,azimuth:angle[face]??o.azimuth,elevation:face==='top'?45:face==='bottom'?-45:o.elevation});
 }
 if(!FACE_KEYS.includes(face)||c.visible.includes(face))return {yaw:c.yaw,below:c.below};
 if(face==='top'||face==='bottom')return {yaw:c.yaw,below:face==='bottom'};
 for(let d=1;d<=3;d++){const q=camera({yaw:c.yaw+d,below:c.below});if(q.visible.includes(face))return {yaw:q.yaw,below:q.below};}
 return {yaw:c.yaw,below:c.below};
}
function visibleFaces(a,object,orientation={}){
 const c=camera(orientation),v=Array.from({length:8},(_,i)=>[0,1,2].map(k=>i&(1<<k)?a.max[k]:a.min[k]));
 return c.visible.map(side=>{const g=FACE_GEOMETRY[side],ps=g.ids.map(i=>v[i]);return {side,ps,normal:g.normal.slice(),shade:g.shade,material:faceRecipe(object,side),depth:ps.reduce((sum,p)=>{const [x,y,z]=c.transform(p);return c.mode==='orbit'?sum+z:sum+x*.62+y*.45+z;},0)/4};});
}
function faceRecipe(o,face){return FACE_KEYS.includes(face)&&o?.faceMaterials?.[face]||o?.material||null;}
function setMaterial(o,face,recipe,normalize){
 if(!o||!TYPES.includes(o.t)||!['all',...FACE_KEYS].includes(face)||typeof normalize!=='function')throw Error('Atribuição de material inválida');
 const out=copy(o);
 if(face==='all'){if(recipe===null)delete out.material;else out.material=normalize(recipe);}
 else {const f={};for(const k of FACE_KEYS)if(out.faceMaterials?.[k])f[k]=out.faceMaterials[k];if(recipe===null)delete f[face];else f[face]=normalize(recipe);if(Object.keys(f).length)out.faceMaterials=f;else delete out.faceMaterials;}
 return out;
}
function audit(input){
 const errors=[];if(!input||!Array.isArray(input.objetos)||input.objetos.length<2||input.objetos.length>256)return {ok:false,errors:['Mundo requer 2–256 objetos.'],world:null};
 const objects=[];for(let i=0;i<input.objetos.length;i++){const o=input.objetos[i];if(!o||!TYPES.includes(o.t)||![o.x,o.y,o.z].every(finite)){errors.push('Objeto '+i+': tipo ou posição inválida');continue;}
 const n={...object(o.t,[o.x,o.y,o.z]),...copy(o)};if(![n.w,n.h,n.d].every(v=>finite(v)&&v>=.01&&v<=200)){errors.push('Objeto '+i+': dimensão inválida');continue;}
 if(n.t==='inicio'){[n.w,n.h,n.d]=sizes.inicio;}if(!/^#[0-9a-f]{6}$/i.test(n.cor||''))n.cor=colors[n.t];objects.push({...n,index:i});}
 if(errors.length)return {ok:false,errors,world:null};
 const starts=objects.filter(o=>o.t==='inicio'),ends=objects.filter(o=>o.t==='chegada'),walls=objects.filter(solid);
 if(starts.length!==1)errors.push('Exatamente um início necessário');if(ends.length!==1)errors.push('Exatamente uma chegada necessária');if(!walls.length)errors.push('Pelo menos um sólido necessário');
 for(let i=0;i<walls.length;i++)for(let j=i+1;j<walls.length;j++)if(Contact.penetration(box(walls[i]),box(walls[j])))errors.push('Sólidos '+walls[i].index+' e '+walls[j].index+' interpenetrados');
 for(const o of [...starts,...ends])for(const w of walls)if(Contact.penetration(box(o),box(w)))errors.push(o.t+' '+o.index+' dentro do sólido '+w.index);
 const world={...copy(input),objetos:objects.map(({index,...o})=>o),ceu:/^#[0-9a-f]{6}$/i.test(input.ceu||'')?input.ceu:'#2a3350'};
 return {ok:!errors.length,errors,world};
}
function create(project){const r=audit(project?.mundo3d);if(!r.ok)throw Error(r.errors.join('; '));const world=r.world,objects=world.objetos,obstacles=objects.filter(solid).map(box),start=objects.find(o=>o.t==='inicio'),initial=box(start),coins=objects.map((o,i)=>o.t==='moeda'?i:-1).filter(i=>i>=0),goal=box(objects.find(o=>o.t==='chegada')),hazards=objects.filter(o=>o.t==='inimigo').map(box),lives=project.regras?.vidas,limit=project.regras?.tempo,meta=project.regras?.meta;
 const state={body:copy(initial),vy:0,grounded:false,paused:false,pausa:false,t:0,vidas:Number.isInteger(lives)&&lives>0?Math.min(99,lives):3,moedas:0,pontos:0,removed:[],fim:null},collected=new Set(),fall=Math.min(...obstacles.map(b=>b.min[1]))-6;
 const end=(venceu,motivo)=>{state.fim={venceu,motivo,pontos:state.pontos,t:state.t,vidas:state.vidas,moedas:state.moedas};};
 function damage(){state.vidas--;if(state.vidas<=0){end(false,'vidas');return;}state.body=copy(initial);state.vy=0;state.grounded=false;}
 // Evaluate sensors along actual collision-resolved movement, not the intended path.
 // Equal-time priority: hazard, coin, goal. A goal only wins when its coin requirement is met.
 const sensors=[...hazards.map((b,i)=>({kind:'hazard',i,b,priority:0})),...coins.map(i=>({kind:'coin',i,b:box(objects[i]),priority:1})),{kind:'goal',i:0,b:goal,priority:2}];
 const need=meta?.tipo==='moedas'?Math.max(0,Number(meta.n)||0):0;
 function triggers(paths){
  for(const segment of paths){
   const events=sensors.filter(s=>s.kind!=='coin'||!collected.has(s.i)).map(s=>({...s,time:Contact.sweepOverlap(segment.body,s.b,segment.delta)})).filter(s=>s.time!==null).sort((a,b)=>a.time-b.time||a.priority-b.priority||a.i-b.i);
   for(const e of events){
    if(e.kind==='hazard'){damage();return true;}
    if(e.kind==='coin'&&!collected.has(e.i)){collected.add(e.i);state.removed.push(e.i);state.moedas++;state.pontos+=10;}
    if(e.kind==='goal'&&state.moedas>=need){end(true,'chegada');return true;}
   }
  }
  return false;
 }
 function step(input={}){
  if(state.fim||state.pausa||state.paused)return state;const dt=1/60;state.t+=dt;
  const x=Number(!!input.dir)-Number(!!input.esq),z=Number(!!input.baixo)-Number(!!input.cima),l=Math.max(1,Math.hypot(x,z)),speed=4.8;
  const ground=Contact.move(state.body,obstacles,[0,-.015,0]);state.grounded=ground.blocked;
  if(input.pulo&&state.grounded)state.vy=7.2;
  const horizontal=Contact.move(state.body,obstacles,[x/l*speed*dt,0,z/l*speed*dt]);state.body=horizontal.body;
  state.vy=Math.max(-30,state.vy-18*dt);const vertical=Contact.move(state.body,obstacles,[0,state.vy*dt,0]);state.body=vertical.body;if(vertical.blocked){state.grounded=state.vy<0;state.vy=0;}else state.grounded=false;
  const paths=[...horizontal.path,...vertical.path];
  // Include stationary endpoint so overlapping sensors are not lost when standing still.
  paths.push({body:state.body,delta:[0,0,0]});
  const stopped=triggers(paths);
  if(!stopped&&state.body.min[1]<fall)damage();
  // A respawn must not defer the time limit; an already terminal result wins.
  if(!state.fim&&Number.isFinite(limit)&&limit>0&&state.t>=limit)end(false,'tempo');
  return state;
 }
 return {world,state,step};
}
const api={FACE_KEYS,orbit,orbitFrom,orbitMove,camera,cameraForFace,visibleFaces,faceRecipe,setMaterial,TYPES,object,box,solid,audit,create};if(typeof module==='object'&&module.exports)module.exports=api;else G.PlayerWorld3D=api;
})(typeof globalThis!=='undefined'?globalThis:this);
