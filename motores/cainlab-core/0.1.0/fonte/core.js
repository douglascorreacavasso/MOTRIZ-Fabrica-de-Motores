/* CAIN v0.1 — bounded creative policies and world mutations; no generated code is executed. */
(function(root){
'use strict';
const DNA=Object.freeze({create:true,seekNovelty:true,learnFeedback:true,mayIgnoreInput:true,maxObjects:180,maxArchive:400,maxInputs:30});
const TYPES=['sphere','cube','ring','pyramid','line','spark'];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const num=(v,f=0)=>typeof v==='number'&&Number.isFinite(v)?v:f;
const str=(v,n=160)=>typeof v==='string'?v.slice(0,n):'';
function rng(seed){let x=seed>>>0;return()=>{x=(x+0x6D2B79F5)>>>0;let t=Math.imul(x^(x>>>15),x|1);t^=t+Math.imul(t^(t>>>7),t|61);return ((t^(t>>>14))>>>0)/4294967296;};}
function hash(s){let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);return h>>>0;}
function state(){return {cycle:0,pressure:0,impulse:0.92,inputs:[],objects:[],archive:[],preferences:{},last:null,dimension:3};}
function accept(s,a){s.inputs.unshift(a);s.inputs=s.inputs.slice(0,DNA.maxInputs);}
function decide(s,random=Math.random,command='auto'){
 let p=clamp(s.pressure/100,0,1),r=random(),source=null;
 if(s.inputs.length&&r<0.67){source=s.inputs[Math.floor(random()*Math.min(s.inputs.length,6))];}
 const modes=['constellation','orbit','architecture','swarm','fracture','garden','rhythm','sculpture'];
 const recent=s.archive.slice(-5).map(a=>a.mode);
 const weights=modes.map(m=>Math.max(.15,1+(s.preferences[m]||0)*.2-(recent.includes(m)?(.45+p*.35):0)));
 let pick=random()*weights.reduce((a,b)=>a+b,0),mode=modes[0];for(let i=0;i<modes.length;i++){pick-=weights[i];if(pick<=0){mode=modes[i];break;}}
 let actionRoll=random(),replaceProbability=.14+p*.19,action=actionRoll<replaceProbability?'replace':'add';
 return {source,mode,action,command,pressure:p,seed:Math.floor(random()*4294967296),policy:{initialSource:source?.name||null,sourceRoll:r,sourceProbability:.67,initialMode:mode,actionRoll,replaceProbability,proposedAction:action}};
}
// V0.4 — reusable composition recipes, chosen rather than hard-coded sequences.
const RECIPES=['espiral','rede','simetria','ondas','torres','anéis','órgão','portal','mosaico'];
function procedural(s,d,forcedRecipe=null){
 const r=rng(d.seed^(d.source?hash(d.source.fingerprint||d.source.name):0));
 const palette=(d.source?.palette||[]).filter(c=>/^#[0-9a-f]{6}$/i.test(c));
 if(!palette.length)palette.push('#ff5268','#53e5f9','#f9be58','#a98aff','#55eea4');
 const text=(d.source?.text||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
 const cells=Array.isArray(d.source?.cells)?d.source.cells.filter(c=>typeof c==='string'&&/^#[0-9a-f]{6}$/i.test(c)):[];
 const options={constellation:['rede','espiral','simetria'],orbit:['anéis','portal','espiral'],architecture:['torres','rede','portal'],swarm:['órgão','rede','simetria'],fracture:['rede','ondas','simetria'],garden:['órgão','simetria','torres'],rhythm:['ondas','anéis','espiral'],sculpture:['espiral','portal','órgão']};
 let choices=[...(options[d.mode]||RECIPES.slice(0,8))];if(cells.length===36)choices.push('mosaico');
 const recent=s.archive.slice(-6).map(a=>a.recipe),stats=s.brain?.recipeStats||{};
 let weights=choices.map(k=>Math.max(.12,1+(stats[k]?.mean||0)*.4-(recent.includes(k)?.65:0)+(k==='mosaico'?.5:0)));
 let pick=r()*weights.reduce((a,b)=>a+b,0),recipe=choices.find((_,i)=>(pick-=weights[i])<=0)||choices[0];
 const theme=/\b(flor|flores|flower|rosa|margarida)\b/.test(text)?'flor':/\b(arvore|floresta|tree)\b/.test(text)?'árvore':/\b(oceano|mar|onda|agua)\b/.test(text)?'oceano':/\b(cidade|casa|predio|castelo)\b/.test(text)?'cidade':null;
 if(theme&&r()<.6)recipe=({flor:'simetria','árvore':'órgão',oceano:'ondas',cidade:'torres'})[theme];
 if(forcedRecipe&&RECIPES.slice(0,8).includes(forcedRecipe))recipe=forcedRecipe;
 const objects=[],tau=Math.PI*2,rot=r()*tau, n=12+Math.floor(r()*9+d.pressure*12),R=2.1+r()*.9;
 const add=(kind,x,y,z,size,color,motion=0,phase=0)=>objects.push({kind,x,y,z,size,color,motion,phase});
 const col=i=>palette[i%palette.length];
 if(recipe==='mosaico'){
  for(let i=0;i<36;i++){let x=(i%6-2.5)*.95,y=(2.5-Math.floor(i/6))*.95,c=cells[i],lum=(parseInt(c.slice(1,3),16)+parseInt(c.slice(3,5),16)+parseInt(c.slice(5,7),16))/765;add(r()<.18?'sphere':'cube',x,y,(lum-.5)*4,.35+lum*.22,c,.15,i*.17);}
 }else if(recipe==='órgão'&&theme==='árvore'){
  for(let i=0;i<8;i++)add('sphere',0,-3+i*.53,0,.35,'#a9794c');
  for(let i=0;i<24;i++){let a=i*2.39996,rad=.65+Math.sqrt(i/24)*2.1;add('sphere',Math.cos(a)*rad,1.1+Math.cos(rad)*1.3,Math.sin(a)*rad,.28+r()*.33,col(i),.5,a%tau);}
 }else if(recipe==='simetria'&&theme==='flor'){
  let petals=5+Math.floor(r()*5);for(let i=0;i<petals;i++){let a=i*tau/petals;for(let j=1;j<=3;j++)add('sphere',Math.cos(a)*j*.52,1+Math.sin(a)*j*.52,Math.sin(a*2)*j*.1,.25+j*.09,col(i),.4,a);}
  add('sphere',0,1,0,.53,'#f9be58');for(let j=0;j<5;j++)add('sphere',0,-.3-j*.5,0,.22,'#55aa68');
 }else for(let i=0;i<n;i++){
  let a=i*tau/n+rot, t=i/(n-1),x,y,z,kind='sphere',size=.25+r()*.35;
  switch(recipe){
   case 'espiral': {let rad=.4+t*R;x=Math.cos(a*2.8)*rad;y=(t-.5)*6;z=Math.sin(a*2.8)*rad;kind=i%4?'sphere':'ring';break;}
   case 'rede': {let j=i%6,layer=Math.floor(i/6),b=j*tau/6+rot+layer*.3;x=Math.cos(b)*(1.1+layer*.32);y=(layer-2)*.95;z=Math.sin(b)*(1.1+layer*.32);kind=i%3?'sphere':'line';break;}
   case 'simetria': {let rad=R*(.5+.4*Math.cos(5*a));x=Math.cos(a)*rad;y=Math.sin(a)*rad;z=Math.sin(3*a)*.7;kind=i%4?'sphere':'spark';break;}
   case 'ondas': {x=(t-.5)*6.5;y=Math.sin(a*2)*1.6;z=Math.cos(a*3)*1.35;kind=i%5?'ring':'sphere';break;}
   case 'torres': {let j=i%5,level=Math.floor(i/5),b=j*tau/5+rot;x=Math.cos(b)*R;y=-3+level*.78;z=Math.sin(b)*R;kind=level===Math.floor((n-1)/5)?'pyramid':'cube';break;}
   case 'anéis': {let b=i*2.39996;x=Math.cos(b)*R;y=Math.sin(a*2)*1.4;z=Math.sin(b)*R;kind=i%3?'ring':'spark';break;}
   case 'órgão': {let b=i*2.39996, v=1-2*t,rad=Math.sqrt(1-v*v)*R;x=Math.cos(b)*rad;y=v*R;z=Math.sin(b)*rad;kind=i%4?'sphere':'pyramid';break;}
   case 'portal': default: {x=Math.cos(a)*R;y=Math.sin(a)*R;z=Math.sin(a*2)*.4;kind=i%3?'cube':'ring';break;}
  }
  // Mutação de composição aumenta com a pressão, sem abandonar sua estrutura.
  const jitter=d.pressure*.45;add(kind,x+(r()-.5)*jitter,y+(r()-.5)*jitter,z+(r()-.5)*jitter,size,col(i),.25+r()*1.4,a%tau);
 }
 const titles={'espiral':'Espiral em evolução','rede':'Rede interligada','simetria':'Simetria viva','ondas':'Ondas em camadas','torres':'Cidade de torres','anéis':'Constelação de anéis','órgão':'Organismo geométrico','portal':'Portal dimensional','mosaico':'Relevo cromático da imagem'};
 return {title:titles[recipe]+(theme?' · '+theme:''),recipe,objects,action:d.action,usedInput:!!d.source};
}
function validate(result,coordinateLimit=4.2){coordinateLimit=clamp(num(coordinateLimit,4.2),4.2,30);if(!result||!Array.isArray(result.objects))throw Error('Criação inválida');
 const objects=result.objects.slice(0,40).filter(o=>o&&TYPES.includes(o.kind)).map(o=>({kind:o.kind,x:clamp(num(o.x),-coordinateLimit,coordinateLimit),y:clamp(num(o.y),-coordinateLimit,coordinateLimit),z:clamp(num(o.z),-coordinateLimit,coordinateLimit),size:clamp(num(o.size,.5),.1,.85),color:/^#[0-9a-f]{6}$/i.test(o.color)?o.color:'#53e5f9',motion:clamp(num(o.motion),0,3),phase:clamp(num(o.phase),0,6.283)}));
 if(!objects.length)throw Error('Nenhum objeto válido');return {title:str(result.title,100)||'Criação sem título',objects,recipe:RECIPES.includes(result.recipe)?result.recipe:null,action:result.action==='replace'?'replace':'add',usedInput:result.usedInput===true};}
// Bounded declarative geometry genomes, never generated code.
const GEOMETRY_BASES=Object.freeze(RECIPES.slice(0,8)),GEOMETRY_SCALES=Object.freeze([.55,.7,.85]),GEOMETRY_SPACING=Object.freeze([1,1.8,2.4]),GEOMETRY_AXES=Object.freeze(['x','y','z']);
function validGenome(g,dimension=3){
 return !!g&&GEOMETRY_BASES.includes(g.a)&&GEOMETRY_BASES.includes(g.b)&&g.a!==g.b&&GEOMETRY_SCALES.includes(g.scale)&&GEOMETRY_SPACING.includes(g.spacing)&&GEOMETRY_AXES.includes(g.axis)&&(dimension!==2||g.axis!=='z')&&typeof g.mirror==='boolean';
}
function genomeId(g){return [g.a,g.b,g.scale,g.spacing,g.axis,g.mirror?1:0].join('~');}
function geometryPair(s,d,g){
 if(!validGenome(g,s.dimension))throw Error('Genoma inválido');
 const first=procedural(s,d,g.a),second=procedural(s,{...d,seed:(d.seed^0x9e3779b9)>>>0},g.b);
 const sample=items=>items.length<=20?items:Array.from({length:20},(_,i)=>items[Math.floor(i*items.length/20)]);
 const part=(result,sign,mirror)=>sample(validate(result).objects).map(o=>{
  const p={...o,x:o.x*g.scale,y:o.y*g.scale,z:o.z*g.scale,size:clamp(o.size*g.scale,.1,.85)};
  if(mirror)p[g.axis]*=-1;p[g.axis]+=sign*g.spacing/2;return p;
 });
 let objects=[...part(first,-1,false),...part(second,1,g.mirror)];
 const extent=Math.max(1,...objects.flatMap(o=>[Math.abs(o.x),Math.abs(o.y),Math.abs(o.z)]))/4.2;
 if(extent>1)objects=objects.map(o=>({...o,x:o.x/extent,y:o.y/extent,z:o.z/extent,size:clamp(o.size/extent,.1,.85)}));
 return {first,second,candidate:{title:'Composição experimental · '+g.a+' + '+g.b,recipe:null,objects,action:d.action,usedInput:!!d.source}};
}
function geometryClearance(objects,dimension=3){
 let overlap=0,pairs=0;
 for(let i=0;i<objects.length;i++)for(let j=0;j<i;j++){
  const a=objects[i],b=objects[j],distance=Math.hypot(a.x-b.x,a.y-b.y,dimension===2?0:a.z-b.z);
  overlap+=clamp(1-distance/Math.max(.1,a.size+b.size),0,1);pairs++;
 }
 return pairs?1-overlap/pairs:1;
}
// Normalized relative geometry; does not directly reward object count or position.
function shapeDescriptor(objects,dimension=3){
 const kinds=Array(TYPES.length).fill(0),dist=Array(8).fill(0),nearest=[];
 const n=objects.length;if(!n)return null;
 for(let i=0;i<n;i++){
  const a=objects[i];let maxOverlap=0;const k=TYPES.indexOf(a.kind);if(k>=0)kinds[k]++;
  for(let j=0;j<n;j++)if(i!==j){
   const b=objects[j],d=Math.hypot(a.x-b.x,a.y-b.y,dimension===2?0:a.z-b.z);
   if(j<i)dist[Math.min(7,Math.floor(d/1.5))]++;
   maxOverlap=Math.max(maxOverlap,clamp(1-d/Math.max(.1,a.size+b.size),0,1));
  }
  nearest.push(maxOverlap);
 }
 const pairs=n*(n-1)/2;
 return {version:2,dimension:dimension===2?2:3,kinds:kinds.map(x=>x/n),dist:dist.map(x=>pairs?x/pairs:0),clearance:1-nearest.reduce((a,b)=>a+b,0)/n};
}
function validDescriptor(d,dimension){
 return !!d&&d.version===2&&d.dimension===dimension&&Array.isArray(d.kinds)&&d.kinds.length===TYPES.length&&Array.isArray(d.dist)&&d.dist.length===8&&[...d.kinds,...d.dist,d.clearance].every(x=>Number.isFinite(x)&&x>=0&&x<=1);
}
function shapeDistance(a,b){
 if(!a||!validDescriptor(a,a.dimension)||!validDescriptor(b,a.dimension))return null;
 const tv=(x,y)=>x.reduce((n,v,i)=>n+Math.abs(v-y[i]),0)/2;
 return clamp(.35*tv(a.kinds,b.kinds)+.65*tv(a.dist,b.dist),0,1);
}
// Descriptive visual features from actual sampled pixels, without semantic guesses.
function visualFeatures(input){
 const cells=input?.cells;if(!Array.isArray(cells)||cells.length!==36||cells.some(c=>typeof c!=='string'||!/^#[0-9a-f]{6}$/i.test(c)))return [];
 const rgb=cells.map(c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)/255)),lum=rgb.map(([r,g,b])=>.2126*r+.7152*g+.0722*b),mean=lum.reduce((a,b)=>a+b,0)/36;
 const contrast=Math.sqrt(lum.reduce((n,v)=>n+(v-mean)**2,0)/36),sat=rgb.reduce((n,c)=>n+Math.max(...c)-Math.min(...c),0)/36;
 let mirror=0,variation=0,edges=0;
 for(let y=0;y<6;y++)for(let x=0;x<6;x++){const i=y*6+x;mirror+=Math.abs(lum[i]-lum[y*6+5-x]);if(x<5){variation+=Math.abs(lum[i]-lum[i+1]);edges++;}if(y<5){variation+=Math.abs(lum[i]-lum[i+6]);edges++;}}
 const labels=[mean<.35?'luminosidade baixa':mean>.65?'luminosidade alta':'luminosidade média',contrast>.22?'contraste alto':'contraste baixo ou moderado',sat>.3?'cores saturadas':'cores pouco saturadas',mirror/36<.1?'simetria luminosa horizontal aproximada':'assimetria luminosa horizontal',variation/edges>.17?'variação espacial acentuada':'variação espacial suave'];
 if(Number.isFinite(input.width)&&Number.isFinite(input.height)&&input.width>0&&input.height>0)labels.push(input.width/input.height>1.15?'formato horizontal':input.height/input.width>1.15?'formato vertical':'formato quase quadrado');
 return labels;
}
// Read-only sampled replay format; no commands, code or original image payload.
const REPLAY_MAX_FRAMES=120,REPLAY_MAX_OBJECTS=100000,REPLAY_FRAME_OBJECTS=4326;
function replayFrame(value){
 if(!value||!Number.isFinite(value.t)||value.t<0||!Number.isFinite(value.physicsTime)||value.physicsTime<0||![2,3].includes(value.dimension)||!Array.isArray(value.objects)||value.objects.length>REPLAY_FRAME_OBJECTS||!Array.isArray(value.links)||value.links.length>240)throw Error('Quadro de gravação inválido');
 const point=p=>Array.isArray(p)&&p.length===3&&p.every(x=>Number.isFinite(x)&&Math.abs(x)<=31);
 const objects=value.objects.map(o=>{
  if(!o||!TYPES.includes(o.kind)||!point([o.x,o.y,o.z])||!Number.isFinite(o.size)||o.size<.1||o.size>.85||!/^#[0-9a-f]{6}$/i.test(o.color))throw Error('Objeto de gravação inválido');
  return {kind:o.kind,x:o.x,y:o.y,z:o.z,size:o.size,color:o.color,motion:0,phase:0,physical:true,orb:o.orb===true};
 });
 const links=value.links.map(l=>{if(!l||!point(l.a)||!point(l.b)||!['barra','flexivel','motor'].includes(l.mode))throw Error('Conexão de gravação inválida');return {a:l.a.slice(),b:l.b.slice(),mode:l.mode,origin:l.origin==='CAIN'?'CAIN':'observador'};});
 const e=value.environment||{},environment={gravityMode:GRAVITY_MODES.includes(e.gravityMode)?e.gravityMode:'vertical',gravityStrength:clamp(num(e.gravityStrength,9.8),-20,20),gravityObjects:!!e.gravityObjects,gravityOrbs:!!e.gravityOrbs,windX:clamp(num(e.windX),-5,5),fieldStrength:clamp(num(e.fieldStrength),-8,8),materialMode:e.materialMode==='variado'?'variado':'uniforme',collisions:!!e.collisions,gravityZones:sanitizeZones(e.gravityZones)};
 return {t:value.t,physicsTime:value.physicsTime,dimension:value.dimension,room:roomShape(value.room||{}),objects,links,environment};
}
function validateReplay(data){
 if(data?.format!=='cain-replay-v1'||!Array.isArray(data.frames)||!data.frames.length||data.frames.length>REPLAY_MAX_FRAMES)throw Error('Gravação incompatível');
 let total=0,last=-1;
 const frames=data.frames.map(value=>{const frame=replayFrame(value);total+=frame.objects.length;if(total>REPLAY_MAX_OBJECTS||frame.t<last)throw Error('Limite ou ordem de gravação inválidos');last=frame.t;return frame;});
 return {format:'cain-replay-v1',frames};
}
function signature(o){return [o.kind,Math.round(o.x),Math.round(o.y),Math.round(o.z),o.color].join(':');}
function spatial(objects){
 const n=objects.length;if(!n)return {count:0,centerCount:0,centerFraction:0,centroid:null,bounds:null};
 const round=v=>Math.round(v*1000)/1000,centroid={},bounds={};
 for(const k of ['x','y','z']){const v=objects.map(o=>o[k]);centroid[k]=round(v.reduce((a,b)=>a+b,0)/n);bounds[k]=[round(Math.min(...v)),round(Math.max(...v))];}
 const centerCount=objects.filter(o=>Math.hypot(o.x,o.y,o.z)<=2.5).length;
 return {count:n,centerCount,centerFraction:round(centerCount/n),centroid,bounds};
}
// Measurements are separate from actions: seeing a room never changes it.
function observeRoom(samples,flags={}){
 const rows=samples.filter(o=>o&&['x','y','z','ox','oy','oz'].every(k=>Number.isFinite(o[k])));
 const stats=spatial(rows),n=rows.length;
 const floor=rows.filter(o=>o.y-(Number.isFinite(o.size)?o.size:0)<=-4.8).length;
 const moved=rows.filter(o=>Math.hypot(o.x-o.ox,o.y-o.oy,o.z-o.oz)>.15).length;
 const movement=n?rows.reduce((a,o)=>a+Math.hypot(o.x-o.ox,o.y-o.oy,o.z-o.oz),0)/n:0;
 return {...stats,floorCount:floor,movedCount:moved,meanDisplacement:Math.round(movement*1000)/1000,
 gravityObjects:!!flags.gravityObjects,gravityOrbs:!!flags.gravityOrbs,entities:Math.max(0,Math.min(6,Math.floor(num(flags.entities)))),dimension:flags.dimension===2?2:3};
}
// Optional spatial actions available to the learner. Only the new creation is affected.
const LAYOUTS=Object.freeze(['original','esquerda','direita','alto','baixo','frente','fundo']);
function layoutCreation(result,action,dimension=3){
 if(action==='original'||!LAYOUTS.includes(action))return result;
 if(dimension===2&&['frente','fundo'].includes(action))return result;
 const v=validate(result),axis={esquerda:'x',direita:'x',alto:'y',baixo:'y',frente:'z',fundo:'z'}[action],
 sign=['esquerda','baixo','fundo'].includes(action)?-1:1;
 // Fit a common translation into the room without squeezing or clamping individual points.
 const lo=Math.min(...v.objects.map(o=>o[axis])),hi=Math.max(...v.objects.map(o=>o[axis]));
 const delta=clamp(sign*2,-4.2-lo,4.2-hi);
 return {...result,objects:v.objects.map(o=>({...o,[axis]:o[axis]+delta}))};
}
// Reversible observer physics. Bodies are independent visual copies of creation coordinates.
// Virtual material presets; these are dimensionless approximations, not real material data.
const MATERIALS=Object.freeze(Object.fromEntries(Object.entries({
 neutro:{density:1,bounce:.22,wall:.28,drag:1.1,wind:1},
 leve:{density:.35,bounce:.45,wall:.48,drag:1.6,wind:2},
 denso:{density:3,bounce:.12,wall:.16,drag:.6,wind:.35},
 elastico:{density:.8,bounce:.8,wall:.8,drag:.55,wind:1},
 amortecido:{density:1.2,bounce:.04,wall:.04,drag:2.2,wind:.8}
}).map(([k,v])=>[k,Object.freeze(v)])));
function materialName(o,mode){
 if(mode!=='variado')return 'neutro';
 return ({sphere:'elastico',cube:'denso',ring:'leve',pyramid:'denso',line:'amortecido',spark:'leve'})[o.kind]||'neutro';
}
function setMaterial(b,o,mode){
 const material=materialName(o,mode),p=MATERIALS[material];
 b.material=material;b.mass=material==='neutro'?1:Math.max(.08,p.density*Math.pow(b.r/.5,3));
 return b;
}
function physicalBody(o,mode='uniforme'){return setMaterial({x:o.x,y:o.y,z:o.z,r:clamp(o.size,.1,.85),vx:0,vy:0,vz:0},o,mode);}
function materialProperties(b){return Object.hasOwn(MATERIALS,b.material)?MATERIALS[b.material]:MATERIALS.neutro;}
// Signed vertical gravity and a bounded radial field centered at the room origin.
// Positive field attracts; negative repels. The field is not a material-specific magnet.
function fieldAcceleration(b,strength){
 const s=clamp(num(strength),-8,8),r=Math.hypot(b.x,b.y,b.z),factor=-s/Math.max(1,r);
 return {x:b.x*factor,y:b.y*factor,z:b.z*factor};
}
// Editable convex parallelepiped. Its six planes are used by the physical solver.
const GRAVITY_MODES=Object.freeze(['vertical','lateral','profundidade','radial','orbital','alternada','zero']);
// Capacity grows with available volume, bounded for interactive rendering.
function roomCapacity(r,dimension=3){const ratio=r.corners&&dimension===3?roomHull(r.corners).volume/1000:r.x*r.y*(dimension===2?5:r.z)/125;return Math.round(clamp(180*ratio,180,720));}
function objectCapacity(s){return Math.round(clamp(num(s.objectCapacity,180),180,720));}
function regionCells(r,dimension){
 const cells=[];for(const x of [-1,0,1])for(const y of [-1,0,1])for(const z of dimension===2?[0]:[-1,0,1]){
 const id=[x,y,z].join(',');cells.push({id,point:roomPoint(r,x*r.x*.65,y*r.y*.65,z*r.z*.65)});
 }
 return cells;
}
function explorationTarget(r,dimension,visits,random){
 const cells=regionCells(r,dimension).map(c=>({...c,visits:Math.max(0,num(visits[c.id]))}));
 const minimum=Math.min(...cells.map(c=>c.visits)),pool=cells.filter(c=>c.visits===minimum);
 return pool[Math.min(pool.length-1,Math.floor(random()*pool.length))];
}
// Fit a whole composition into a chosen region without clipping individual coordinates.
function placeRegion(objects,room,id,dimension){
 const cell=regionCells(room,dimension).find(c=>c.id===id);if(!cell)throw Error('Região inválida');
 const center=['x','y','z'].map(k=>objects.reduce((n,o)=>n+o[k],0)/objects.length);
 const planes=roomPlanes(room);let scale=1;
 for(const o of objects)for(const [x,y,z,d] of planes){
  const delta=x*(o.x-center[0])+y*(o.y-center[1])+z*(o.z-center[2])+o.size;
  const available=d-x*cell.point[0]-y*cell.point[1]-z*cell.point[2]-.15;
  if(delta>0)scale=Math.min(scale,available/delta);
 }
 scale=clamp(scale,.01,1);
 const placed=objects.map(o=>({...o,x:cell.point[0]+(o.x-center[0])*scale,y:cell.point[1]+(o.y-center[1])*scale,z:cell.point[2]+(o.z-center[2])*scale,size:Math.max(.1,o.size*scale)}));
 // Reject rather than distort a composition if minimum radius prevents fit.
 if(placed.some(o=>planes.some(([x,y,z,d])=>x*o.x+y*o.y+z*o.z+o.size>d+1e-8)))return {objects,applied:false,scale:1};
 return {objects:placed,applied:true,scale};
}
const ROOM_SIGNS=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]];
const hullCache=new WeakMap();
const dot3=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],sub3=(a,b)=>a.map((x,i)=>x-b[i]),cross3=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
// Convex hull of eight independent vertices: enumerate supporting planes, merge coplanar faces.
function roomHull(points){
 if(hullCache.has(points))return hullCache.get(points);
 if(!Array.isArray(points)||points.length!==8||points.some(p=>!Array.isArray(p)||p.length!==3||p.some(x=>!Number.isFinite(x)||Math.abs(x)>29)))return null;
 const planes=[],faces=[],used=new Set(),eps=1e-6;
 for(let i=0;i<8;i++)for(let j=i+1;j<8;j++)for(let k=j+1;k<8;k++){
  let n=cross3(sub3(points[j],points[i]),sub3(points[k],points[i])),length=Math.hypot(...n);if(length<eps)continue;n=n.map(x=>x/length);
  let d=dot3(n,points[i]),dist=points.map(p=>dot3(n,p)-d);
  if(dist.some(x=>x>eps)&&dist.some(x=>x< -eps))continue;
  if(dist.some(x=>x>eps)){n=n.map(x=>-x);d=-d;}
  if(planes.some(p=>Math.abs(p[3]-d)<eps&&dot3(p,n)>1-eps))continue;
  const ids=points.map((p,i)=>i).filter(i=>Math.abs(dot3(n,points[i])-d)<eps);
  const center=[0,1,2].map(k=>ids.reduce((a,i)=>a+points[i][k],0)/ids.length);
  let u=sub3(points[ids[0]],center);const ul=Math.hypot(...u);if(ul<eps)continue;u=u.map(x=>x/ul);const v=cross3(n,u);
  ids.sort((a,b)=>{const x=sub3(points[a],center),y=sub3(points[b],center);return Math.atan2(dot3(x,v),dot3(x,u))-Math.atan2(dot3(y,v),dot3(y,u));});
  planes.push([...n,d]);faces.push({ids,normal:n});ids.forEach(i=>used.add(i));
 }
 // Require every corner to remain an actual extreme point, and the origin to retain safe clearance.
 if(used.size!==8||planes.length<4||planes.some(p=>p[3]<1.25))return null;
 for(let i=0;i<8;i++){
  const ns=planes.filter(p=>Math.abs(dot3(p,points[i])-p[3])<eps);let independent=false;
  for(let a=0;a<ns.length;a++)for(let b=a+1;b<ns.length;b++)for(let c=b+1;c<ns.length;c++)if(Math.abs(dot3(ns[a],cross3(ns[b],ns[c])))>1e-4)independent=true;
  if(!independent)return null;
 }
 let volume=0;const edgeSet=new Set();
 for(const f of faces){for(let j=1;j<f.ids.length-1;j++)volume+=dot3(points[f.ids[0]],cross3(points[f.ids[j]],points[f.ids[j+1]]))/6;
  for(let j=0;j<f.ids.length;j++){const a=f.ids[j],b=f.ids[(j+1)%f.ids.length];edgeSet.add([Math.min(a,b),Math.max(a,b)].join(','));}}
 if(!Number.isFinite(volume)||volume<100)return null;
 const result={planes,faces,edges:[...edgeSet].map(x=>x.split(',').map(Number)),volume};hullCache.set(points,result);return result;
}
function roomShape(v={}){
 const r={x:clamp(num(v.x,5),3,12),y:clamp(num(v.y,5),3,12),z:clamp(num(v.z,5),3,12),sy:clamp(num(v.sy),-.6,.6),sz:clamp(num(v.sz),-.6,.6)};
 if(Array.isArray(v.corners)&&roomHull(v.corners))r.corners=v.corners.map(p=>p.slice());return r;
}
function defaultRoom(r){return !r.corners&&r.x===5&&r.y===5&&r.z===5&&!r.sy&&!r.sz;}
function roomVertices(r){return r.corners||ROOM_SIGNS.map(([x,y,z])=>[x*r.x+r.sy*y*r.y+r.sz*z*r.z,y*r.y,z*r.z]);}
function editRoomCorner(r,index,delta){
 if(!Number.isInteger(index)||index<0||index>7||!Array.isArray(delta)||delta.length!==3||delta.some(x=>!Number.isFinite(x)))return r;
 const points=roomVertices(r).map(p=>p.slice());points[index]=points[index].map((v,k)=>clamp(v+delta[k],-29,29));
 return roomHull(points)?{...r,corners:points}:r;
}
function roomPoint(r,x,y,z){
 if(!r.corners)return [x+r.sy*y+r.sz*z,y,z];
 const q=[clamp(x/r.x,-1,1),clamp(y/r.y,-1,1),clamp(z/r.z,-1,1)],p=[0,0,0];
 ROOM_SIGNS.forEach((sign,i)=>{const w=sign.reduce((a,v,k)=>a*(1+v*q[k])/2,1);for(let k=0;k<3;k++)p[k]+=w*r.corners[i][k];});return p;
}
function roomPlanes(r){
 if(r.corners)return roomHull(r.corners).planes;
 const n=Math.hypot(1,r.sy,r.sz);return [[1/n,-r.sy/n,-r.sz/n,r.x/n],[-1/n,r.sy/n,r.sz/n,r.x/n],[0,1,0,r.y],[0,-1,0,r.y],[0,0,1,r.z],[0,0,-1,r.z]];
}
function constrainRoom(b,r,reflect=true){
 const planes=roomPlanes(r),radius=clamp(num(b.r,.1),.1,.85);
 for(let j=0;j<(r.corners?32:5);j++){let corrected=false;for(const [x,y,z,d] of planes){
  const excess=x*b.x+y*b.y+z*b.z-d+radius;if(excess<=0)continue;
  corrected=true;b.x-=x*excess;b.y-=y*excess;b.z-=z*excess;
  if(reflect){const dot=x*num(b.vx)+y*num(b.vy)+z*num(b.vz);if(dot>0){const k=(1+materialProperties(b).wall)*dot;b.vx-=k*x;b.vy-=k*y;b.vz-=k*z;}}
 }if(!corrected)break;}
 return b;
}
function gravityVector(b,strength,mode='vertical',time=0){
 const g=clamp(num(strength,9.8),-20,20),r=Math.max(.5,Math.hypot(b.x,b.y,b.z)),h=Math.max(.5,Math.hypot(b.x,b.z));
 if(mode==='zero')return {x:0,y:0,z:0};
 if(mode==='lateral')return {x:-g,y:0,z:0};
 if(mode==='profundidade')return {x:0,y:0,z:-g};
 if(mode==='radial')return {x:-g*b.x/r,y:-g*b.y/r,z:-g*b.z/r};
 if(mode==='orbital')return {x:-g*b.z/h,y:0,z:g*b.x/h};
 if(mode==='alternada')return {x:0,y:-g*Math.cos(time*2*Math.PI*.5),z:0};
 return {x:0,y:-g,z:0};
}
function sanitizeZones(zones){
 const result={};for(const {id} of regionCells(roomShape(),3)){const z=zones?.[id];if(z&&GRAVITY_MODES.includes(z.mode)&&Number.isFinite(z.strength))result[id]={mode:z.mode,strength:clamp(z.strength,-20,20)};}return result;
}
function regionalGravity(b,settings){
 let mode=settings.gravityMode,strength=settings.gravityStrength;
 if(settings.zoneCells?.length){let nearest=null,d=Infinity;for(const c of settings.zoneCells){const q=(b.x-c.point[0])**2+(b.y-c.point[1])**2+(b.z-c.point[2])**2;if(q<d){d=q;nearest=c;}}const z=settings.zones?.[nearest?.id];if(z){mode=z.mode;strength=z.strength;}}
 return gravityVector(b,strength,mode,settings.time);
}
function stepBody(b,dt,gravity,wind=0,options={}){
 dt=clamp(dt,0,.05);if(!dt)return b;
 const g=gravity?regionalGravity(b,options):{x:0,y:0,z:0};
 const a=fieldAcceleration(b,options.field);
 const material=materialProperties(b);a.x+=clamp(num(wind),-5,5)*material.wind+g.x;a.y+=g.y;a.z+=g.z;
 const drag=Math.exp(-material.drag*dt);
 for(const k of ['x','y','z']){
  const v='v'+k,lo=-5+b.r,hi=5-b.r;
  b[v]=clamp((b[v]+a[k]*dt)*drag,-12,12);b[k]+=b[v]*dt;
  if(!options.room&&b[k]<lo){b[k]=lo;b[v]=Math.abs(b[v])*material.wall;}
  if(!options.room&&b[k]>hi){b[k]=hi;b[v]=-Math.abs(b[v])*material.wall;}
  if(Math.abs(a[k])<1e-9&&Math.abs(b[v])<.025)b[v]=0;
 }
 if(options.room)return constrainRoom(b,options.room);
 if(a.y<0&&b.y<=-5+b.r+.015&&Math.abs(b.vy)<.16)b.vy=0;
 if(a.y>0&&b.y>=5-b.r-.015&&Math.abs(b.vy)<.16)b.vy=0;
 return b;
}
// Broad-phase grid, approximate spherical contact volumes, no mesh collision.
function collideBodies(bodies,held=null,room=null){
 const cell=1.7,grid=new Map(),key=(x,y,z)=>x+','+y+','+z;
 let contacts=0;
 for(let i=0;i<bodies.length;i++){
  const b=bodies[i],ix=Math.floor(b.x/cell),iy=Math.floor(b.y/cell),iz=Math.floor(b.z/cell);
  for(let x=ix-1;x<=ix+1;x++)for(let y=iy-1;y<=iy+1;y++)for(let z=iz-1;z<=iz+1;z++){
   for(const a of grid.get(key(x,y,z))||[]){
    let dx=b.x-a.x,dy=b.y-a.y,dz=b.z-a.z,dist=Math.hypot(dx,dy,dz),sum=a.r+b.r;
    if(dist>=sum)continue;
    const wa=a===held?0:1/clamp(num(a.mass,1),.08,30),wb=b===held?0:1/clamp(num(b.mass,1),.08,30),total=wa+wb;if(!total)continue;
    contacts++;
    if(dist<1e-8){dx=1;dy=0;dz=0;}else{dx/=dist;dy/=dist;dz/=dist;}
    const correction=(sum-dist)*.9/total;
    const nx=[dx,dy,dz],relative=(b.vx-a.vx)*dx+(b.vy-a.vy)*dy+(b.vz-a.vz)*dz;
    const restitution=Math.min(materialProperties(a).bounce,materialProperties(b).bounce);
    const impulse=relative<0?-(1+restitution)*relative/total:0;
    for(const [k,n] of ['x','y','z'].map((k,j)=>[k,nx[j]])){
     a[k]=room?a[k]-n*correction*wa:clamp(a[k]-n*correction*wa,-5+a.r,5-a.r);b[k]=room?b[k]+n*correction*wb:clamp(b[k]+n*correction*wb,-5+b.r,5-b.r);
     a['v'+k]=clamp(a['v'+k]-n*impulse*wa,-12,12);b['v'+k]=clamp(b['v'+k]+n*impulse*wb,-12,12);
    }
   }
  }
  const k=key(Math.floor(b.x/cell),Math.floor(b.y/cell),Math.floor(b.z/cell));
  if(!grid.has(k))grid.set(k,[]);grid.get(k).push(b);
 }
 return contacts;
}
// Distance constraints: point joints with no angular constraint or rigid mesh.
const MAX_LINKS=240;
function makeLink(a,b,mode='barra'){
 if(!a||!b||a===b||!['barra','flexivel','motor'].includes(mode))return null;
 const rest=Math.hypot(b.x-a.x,b.y-a.y,b.z-a.z);
 if(!Number.isFinite(rest)||rest<.05)return null;
 return {a,b,rest,mode,...(mode==='motor'?{phase:0,target:rest}: {})};
}
function linkTarget(l){return l.mode==='motor'?clamp(num(l.target,l.rest),.05,18):l.rest;}
function linkError(link){return Math.abs(Math.hypot(link.b.x-link.a.x,link.b.y-link.a.y,link.b.z-link.a.z)-linkTarget(link));}
// Linear actuator: bounded oscillation of the desired length, not a rotational joint.
function advanceMotors(links,dt,settings={}){
 if(!settings.enabled)return;
 const frequency=clamp(num(settings.frequency,.6),.1,2),amplitude=clamp(num(settings.amplitude,.25),0,.45);
 for(const l of links)if(l.mode==='motor'){
  l.phase=(num(l.phase)+2*Math.PI*frequency*dt)%(2*Math.PI);
  l.target=Math.max(.05,l.rest*(1+amplitude*Math.sin(l.phase+num(l.phaseOffset))));
 }
}
function solveLinks(links,held=null,room=null){
 for(const l of links.slice(0,MAX_LINKS)){
  const {a,b}=l,rest=linkTarget(l);
  let dx=b.x-a.x,dy=b.y-a.y,dz=b.z-a.z,dist=Math.hypot(dx,dy,dz);
  if(!Number.isFinite(dist)||!Number.isFinite(rest)||rest<.05)continue;
  if(dist<1e-8){dx=1;dy=0;dz=0;}else{dx/=dist;dy/=dist;dz/=dist;}
  const wa=a===held?0:1/clamp(num(a.mass,1),.08,30),wb=b===held?0:1/clamp(num(b.mass,1),.08,30),sum=wa+wb;
  if(!sum)continue;
  const correction=clamp((dist-rest)*(l.mode==='flexivel'?.18:.9),-.6,.6)/sum;
  const relative=(b.vx-a.vx)*dx+(b.vy-a.vy)*dy+(b.vz-a.vz)*dz;
  const impulse=relative*(l.mode==='flexivel'?.12:.8)/sum;
  for(const [k,n] of [['x',dx],['y',dy],['z',dz]]){
   a[k]=room?a[k]+n*correction*wa:clamp(a[k]+n*correction*wa,-5+a.r,5-a.r);b[k]=room?b[k]-n*correction*wb:clamp(b[k]-n*correction*wb,-5+b.r,5-b.r);
   a['v'+k]=clamp(a['v'+k]+n*impulse*wa,-12,12);b['v'+k]=clamp(b['v'+k]-n*impulse*wb,-12,12);
  }
 }
}
// Deterministic nearest-neighbor spanning tree, one connected network when possible.
function connectBodies(bodies,mode='barra',limit=MAX_LINKS){
 const list=[...new Set(bodies)].slice(0,40);if(list.length<2)return [];
 const connected=[list.shift()],links=[];
 while(list.length&&links.length<Math.min(MAX_LINKS,limit)){
  let best=null;
  for(const a of connected)for(let i=0;i<list.length;i++){
   const l=makeLink(a,list[i],mode);if(l&&(!best||l.rest<best.link.rest))best={link:l,i};
  }
  if(!best)break;
  links.push(best.link);connected.push(list.splice(best.i,1)[0]);
 }
 return links;
}
// Structural plans are bounded indexed connections, not executable instructions.
const STRUCTURES=Object.freeze(['livre','corrente','arvore','reforcada','flexivel']);
function structurePlan(objects,kind){
 if(!STRUCTURES.includes(kind))throw Error('Estratégia estrutural inválida');
 const o=validate({objects}).objects,bodies=o.map(x=>physicalBody(x)),index=new Map(bodies.map((b,i)=>[b,i]));
 if(kind==='livre')return [];
 const mode=kind==='flexivel'?'flexivel':'barra',links=[];
 if(kind==='corrente'){
  for(let i=1;i<bodies.length;i++){const l=makeLink(bodies[i-1],bodies[i],mode);if(l)links.push(l);}
 }else links.push(...connectBodies(bodies,mode));
 if(kind==='reforcada'){
  const pairs=[];
  for(let i=0;i<bodies.length;i++)for(let j=0;j<i;j++){
   const a=bodies[j],b=bodies[i],l=makeLink(a,b,mode);
   if(l&&!links.some(x=>x.a===a&&x.b===b||x.a===b&&x.b===a))pairs.push(l);
  }
  pairs.sort((a,b)=>a.rest-b.rest);
  links.push(...pairs.slice(0,Math.min(bodies.length,MAX_LINKS-links.length)));
 }
 return links.map(l=>({a:index.get(l.a),b:index.get(l.b),mode:l.mode}));
}
function instantiateStructure(bodies,plan){
 if(!Array.isArray(plan)||plan.length>MAX_LINKS)throw Error('Plano estrutural inválido');
 const links=[],seen=new Set();
 for(const p of plan){
  if(!p||!Number.isInteger(p.a)||!Number.isInteger(p.b)||p.a<0||p.b<0||p.a>=bodies.length||p.b>=bodies.length)throw Error('Índice de conexão inválido');
  const key=Math.min(p.a,p.b)+':'+Math.max(p.a,p.b);
  if(seen.has(key))throw Error('Conexão repetida');seen.add(key);
  const l=makeLink(bodies[p.a],bodies[p.b],p.mode);if(!l)throw Error('Conexão inválida');links.push(l);
 }
 return links;
}
function structuralTrial(objects,plan,obs,seed){
 const original=validate({objects}).objects,bodies=original.map(o=>physicalBody(o,obs.materialMode)),links=instantiateStructure(bodies,plan),r=rng(seed);
 // Identical disturbance for candidate and baseline.
 const target=Math.floor(r()*bodies.length);
 throwBody(bodies[target],{x:(r()-.5)*8,y:2+r()*3,z:(r()-.5)*8});
 const entries=bodies.map(body=>({body,gravity:!!obs.gravityObjects,wind:num(obs.windX),field:num(obs.fieldStrength)}));
 let contacts=0,maxError=0;
 for(let i=0;i<60;i++){
  contacts+=stepWorld(entries,1/60,{links,collisions:!!obs.collisions,gravityStrength:num(obs.gravityStrength,9.8)});
  for(const l of links)maxError=Math.max(maxError,linkError(l));
 }
 const retention=geometryRetention(original,bodies),cost=.025*plan.length/Math.max(1,bodies.length);
 return {steps:60,connections:links.length,retention,cost,score:retention-cost,contacts,maxError};
}
function compareStructure(objects,kind,obs,seed){
 const plan=structurePlan(objects,kind),evaluations=[];
 for(const v of [seed>>>0,(seed^0x9e3779b9)>>>0]){
  const baseline=structuralTrial(objects,[],obs,v),candidate=plan.length?structuralTrial(objects,plan,obs,v):{...baseline};
  evaluations.push({seed:v,baseline,candidate,improvement:candidate.score-baseline.score});
 }
 const improvement=evaluations.reduce((n,e)=>n+e.improvement,0)/evaluations.length;
 return {kind,plan,evaluations,improvement,better:plan.length>0&&improvement>.015&&evaluations.every(e=>e.improvement>.005),objective:'preservação de distâncias sob perturbação menos custo de conexões'};
}
// Experimental motor genomes, restricted to finite safe parameter sets.
const MOTOR_PHASES=Object.freeze(['sincrono','alternado','onda']);
const MOTOR_FREQS=Object.freeze([.5,1,1.5]),MOTOR_AMPS=Object.freeze([.1,.2,.3]);
function validMotorGenome(g){
 return !!g&&['corrente','arvore','reforcada'].includes(g.topology)&&MOTOR_PHASES.includes(g.pattern)&&MOTOR_FREQS.includes(g.frequency)&&MOTOR_AMPS.includes(g.amplitude);
}
function motorGenomeId(g){return [g.topology,g.pattern,g.frequency,g.amplitude].join('~');}
function motorPlan(objects,g){
 if(!validMotorGenome(g))throw Error('Genoma motor inválido');
 const base=structurePlan(objects,g.topology);
 // Alternate actuators and passive links; phases indexed only over actuators.
 let n=0;return base.map((l,i)=>i%2===0?{...l,mode:'motor',phaseOffset:g.pattern==='sincrono'?0:g.pattern==='alternado'?(n++%2)*Math.PI:(n++%4)*Math.PI/2}:{...l});
}
function motorTrial(objects,g,obs={},variant='candidate'){
 if(!['candidate','passive','sync'].includes(variant))throw Error('Variante inválida');
 const original=validate({objects}).objects,bodies=original.map(o=>physicalBody(o,obs.materialMode)),plan=motorPlan(original,g);
 const links=instantiateStructure(bodies,plan);
 for(let i=0;i<links.length;i++)if(links[i].mode==='motor')links[i].phaseOffset=variant==='sync'?0:num(plan[i].phaseOffset);
 const entries=bodies.map(body=>({body,gravity:!!obs.gravityObjects,wind:num(obs.windX),field:num(obs.fieldStrength)}));
 const centroid=rows=>['x','y','z'].map(k=>rows.reduce((n,o)=>n+o[k],0)/rows.length);
 const initial=centroid(bodies);let error=0,contacts=0,motion=0,previous=bodies.map(b=>({...b}));
 for(let i=0;i<120;i++){
  contacts+=stepWorld(entries,1/60,{links,collisions:!!obs.collisions,gravityStrength:num(obs.gravityStrength,9.8),motors:{enabled:variant!=='passive',frequency:g.frequency,amplitude:g.amplitude}});
  error+=links.reduce((n,l)=>n+linkError(l)/Math.max(.1,linkTarget(l)),0)/Math.max(1,links.length);
  motion+=bodies.reduce((n,b,j)=>n+Math.hypot(b.x-previous[j].x,b.y-previous[j].y,b.z-previous[j].z),0)/bodies.length;
  previous=bodies.map(b=>({...b}));
 }
 const final=centroid(bodies),displacement=Math.hypot(...final.map((x,i)=>x-initial[i])),retention=geometryRetention(original,bodies),strain=error/120;
 // Fixed objective, not a claim of locomotion: net centroid displacement + retention - strain.
 const score=.45*clamp(displacement/5,0,1)+.45*retention-.1*clamp(strain,0,1);
 return {variant,steps:120,actuators:links.filter(l=>l.mode==='motor').length,connections:links.length,displacement,retention,strain,motion,contacts,score};
}
function compareMotorGenome(objects,g,obs){
 const passive=motorTrial(objects,g,obs,'passive'),sync=motorTrial(objects,g,obs,'sync'),candidate=g.pattern==='sincrono'?{...sync,variant:'candidate'}:motorTrial(objects,g,obs);
 const improvement=candidate.score-Math.max(passive.score,sync.score);
 return {objective:'deslocamento líquido do centro + preservação de forma - erro das conexões',passive,sync,candidate,improvement,better:improvement>.01,plan:motorPlan(objects,g)};
}
function stepWorld(entries,dt,options={}){
 const elapsed=clamp(num(dt),0,.2);if(!elapsed)return 0;
 const steps=Math.max(1,Math.ceil(elapsed/(1/60))),h=elapsed/steps;
 let contacts=0;
 const zoneCells=options.zones&&Object.keys(options.zones).length?regionCells(options.room||roomShape(),options.dimension):null;
 const present=new Set(entries.map(e=>e.body)),links=Array.isArray(options.links)?options.links.slice(0,MAX_LINKS).filter(l=>l&&present.has(l.a)&&present.has(l.b)):[];
 for(let i=0;i<steps;i++){
  for(const e of entries)if(e.body!==options.held)stepBody(e.body,h,e.gravity,e.wind||0,{gravityStrength:options.gravityStrength,gravityMode:options.gravityMode,time:num(options.time)+i*h,room:options.room,zones:options.zones,zoneCells,field:e.field||0});
  if(options.collisions)contacts+=collideBodies(entries.map(e=>e.body),options.held,options.room);
  advanceMotors(links,h,options.motors);
  for(let j=0;j<4&&links.length;j++)solveLinks(links,options.held,options.room);
  if(options.room)for(const e of entries)constrainRoom(e.body,options.room);
 }
 return contacts;
}
function throwBody(b,v){for(const k of ['x','y','z'])b['v'+k]=clamp(Number.isFinite(v[k])?v[k]:0,-12,12);return b;}
// Isolated, bounded tool experiments. Objective: preserve relative geometry.
// The comparison is mechanical, not an inferred aesthetic or human preference.
const TOOLS=Object.freeze(['observar','impulso alto','impulso esquerda','impulso direita','dispersar','aproximar']);
function toolImpulse(b,action){
 if(action==='impulso alto')return throwBody(b,{x:0,y:4,z:0});
 if(action==='impulso esquerda'||action==='impulso direita')return throwBody(b,{x:action==='impulso esquerda'?-3:3,y:0,z:0});
 if(action==='dispersar'||action==='aproximar'){
  const n=Math.max(.5,Math.hypot(b.x,b.y,b.z)),k=(action==='dispersar'?3:-3)/n;
  return throwBody(b,{x:b.x*k,y:b.y*k,z:b.z*k});
 }
 return b;
}
// Composite tools are declarative pairs, never executable code.
const COMBINATIONS=Object.freeze(TOOLS.slice(1).flatMap((a,i)=>TOOLS.slice(i+2).map(b=>Object.freeze([a,b]))));
function combinationId(parts){return parts.join(' + ');}
function validCombination(parts){return Array.isArray(parts)&&parts.length===2&&COMBINATIONS.some(p=>p[0]===parts[0]&&p[1]===parts[1]);}
function compositeImpulse(b,parts){
 if(!validCombination(parts))throw Error('Combinação inválida');
 const v={x:0,y:0,z:0};
 for(const action of parts){
  const copy={...b,vx:0,vy:0,vz:0};toolImpulse(copy,action);
  for(const k of ['x','y','z'])v[k]+=copy['v'+k];
 }
 return throwBody(b,v);
}
function geometryRetention(before,after){
 let total=0,pairs=0;
 for(let i=0;i<before.length;i++)for(let j=0;j<i;j++){
  const a=before[i],b=before[j],c=after[i],d=after[j];
  const initial=Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z),final=Math.hypot(c.x-d.x,c.y-d.y,c.z-d.z);
  total+=Math.min(1,Math.abs(initial-final)/Math.max(.3,initial));pairs++;
 }
 return pairs?1-total/pairs:1;
}
function trialTool(objects,action,obs={}){
 if(!TOOLS.includes(action)&&!validCombination(action))throw Error('Ferramenta inválida');
 const original=validate({objects}).objects,bodies=original.map(o=>physicalBody(o,obs.materialMode));
 for(const b of bodies)Array.isArray(action)?compositeImpulse(b,action):toolImpulse(b,action);
 const entries=bodies.map(body=>({body,gravity:!!obs.gravityObjects,wind:num(obs.windX),field:num(obs.fieldStrength)}));
 let contacts=0;
 for(let i=0;i<45;i++)contacts+=stepWorld(entries,1/60,{collisions:!!obs.collisions,gravityStrength:num(obs.gravityStrength,9.8)});
 const round=x=>Math.round(x*10000)/10000;
 return {action,steps:45,seconds:.75,objects:bodies.length,retention:round(geometryRetention(original,bodies)),meanDisplacement:round(bodies.reduce((s,b,i)=>s+Math.hypot(b.x-original[i].x,b.y-original[i].y,b.z-original[i].z),0)/bodies.length),contacts};
}
function compareTool(objects,action,obs){
 const baseline=trialTool(objects,'observar',obs),candidate=action==='observar'?{...baseline}:trialTool(objects,action,obs);
 return {objective:'preservação de distâncias relativas',baseline,candidate,reward:Math.round((candidate.retention-baseline.retention)*10000)/10000};
}
function compareCombination(objects,parts,obs){
 if(!validCombination(parts))throw Error('Combinação inválida');
 const baseline=trialTool(objects,'observar',obs),components=parts.map(p=>trialTool(objects,p,obs)),candidate=trialTool(objects,parts,obs);
 const round=x=>Math.round(x*10000)/10000;
 const reward=round(candidate.retention-baseline.retention);
 const improvement=round(candidate.retention-Math.max(baseline.retention,...components.map(c=>c.retention)));
 return {objective:'preservação de distâncias relativas',baseline,components,candidate,reward,improvement,better:improvement>.005};
}
// Ordered, parameterized tools. Every operation is constrained to a finite vocabulary.
// All trials start from the same validated geometry, with a fixed simulation horizon.
const SEQUENCE_OBJECTIVES=Object.freeze(['forma','estabilidade','deslocamento']);
const SEQUENCE_DELAYS=Object.freeze([10,20,30]),SEQUENCE_GAINS=Object.freeze([.5,1,1.5]);
function validSequence(plan){
 return !!plan&&TOOLS.slice(1).includes(plan.first)&&TOOLS.slice(1).includes(plan.second)&&SEQUENCE_DELAYS.includes(plan.delay)&&SEQUENCE_GAINS.includes(plan.gain);
}
function sequenceId(p){return [p.first,p.second,p.delay,p.gain].join('|');}
function sequenceImpulse(body,action,gain){
 const probe={...body,vx:0,vy:0,vz:0};toolImpulse(probe,action);
 return throwBody(body,{x:probe.vx*gain,y:probe.vy*gain,z:probe.vz*gain});
}
function sequenceTrial(objects,plan,obs={},variant='sequence'){
 if(!validSequence(plan)||!['sequence','baseline','first','second','parallel'].includes(variant))throw Error('Plano inválido');
 const original=validate({objects}).objects,bodies=original.map(o=>physicalBody(o,obs.materialMode));
 const entries=bodies.map(body=>({body,gravity:!!obs.gravityObjects,wind:num(obs.windX),field:num(obs.fieldStrength)}));
 if(variant==='sequence'||variant==='first')for(const b of bodies)sequenceImpulse(b,plan.first,plan.gain);
 if(variant==='parallel')for(const b of bodies){
  const a={...b},c={...b};sequenceImpulse(a,plan.first,plan.gain);sequenceImpulse(c,plan.second,plan.gain);
  throwBody(b,{x:a.vx+c.vx,y:a.vy+c.vy,z:a.vz+c.vz});
 }
 let contacts=0;
 for(let i=0;i<45;i++){
  if(i===plan.delay&&(variant==='sequence'||variant==='second'))for(const b of bodies)sequenceImpulse(b,plan.second,plan.gain);
  contacts+=stepWorld(entries,1/60,{collisions:!!obs.collisions,gravityStrength:num(obs.gravityStrength,9.8)});
 }
 const round=x=>Math.round(x*10000)/10000;
 const retention=geometryRetention(original,bodies),speed=bodies.reduce((s,b)=>s+Math.hypot(b.vx,b.vy,b.vz),0)/bodies.length;
 const displacement=bodies.reduce((s,b,i)=>s+Math.hypot(b.x-original[i].x,b.y-original[i].y,b.z-original[i].z),0)/bodies.length;
 return {variant,steps:45,retention:round(retention),meanSpeed:round(speed),meanDisplacement:round(displacement),contacts,
 scores:{forma:round(retention),estabilidade:round(.5*retention+.5*(1-clamp(speed/12,0,1))),deslocamento:round(.5*retention+.5*clamp(displacement/8,0,1))}};
}
function compareSequence(objects,plan,obs,objective='forma'){
 if(!SEQUENCE_OBJECTIVES.includes(objective))throw Error('Objetivo inválido');
 const baseline=sequenceTrial(objects,plan,obs,'baseline'),first=sequenceTrial(objects,plan,obs,'first'),second=sequenceTrial(objects,plan,obs,'second'),parallel=sequenceTrial(objects,plan,obs,'parallel'),candidate=sequenceTrial(objects,plan,obs);
 const improvement=Math.round((candidate.scores[objective]-Math.max(...[baseline,first,second,parallel].map(x=>x.scores[objective])))*10000)/10000;
 return {objective,baseline,first,second,parallel,candidate,improvement,better:improvement>.005};
}

// Object identities are scoped to an entity. Never trust identities from a generated proposal.
const OBJECT_ID_LIMIT=1000000000000;
function objectNumber(id){if(typeof id!=='string'||!/^obj:[1-9][0-9]{0,12}$/.test(id))return 0;const n=Number(id.slice(4));return Number.isSafeInteger(n)&&n<=OBJECT_ID_LIMIT?n:0;}
function nextObjectId(s){if(s.objectSerial>=OBJECT_ID_LIMIT)throw Error('Limite de identificadores de objetos atingido');return 'obj:'+(++s.objectSerial);}
function ensureObjectIds(s){
 let serial=Number.isSafeInteger(s.objectSerial)&&s.objectSerial>=0&&s.objectSerial<=OBJECT_ID_LIMIT?s.objectSerial:0;
 for(const o of s.objects)serial=Math.max(serial,objectNumber(o.objectId));
 s.objectSerial=serial;const seen=new Set();
 for(const o of s.objects){if(!objectNumber(o.objectId)||seen.has(o.objectId))o.objectId=nextObjectId(s);seen.add(o.objectId);o.generation=Number.isSafeInteger(o.generation)&&o.generation>=0?Math.min(o.generation,1000000):0;}
 return s.objects;
}
function restoreObjects(s){
 const restored=[];for(const original of s.objects.slice(-720)){
  if(!original||!TYPES.includes(original.kind))continue;
  const o=validate({objects:[original]},30).objects[0];
  o.objectId=original.objectId;o.generation=original.generation;restored.push(o);
 }
 s.objects=restored;ensureObjectIds(s);return restored;
}
// A bounded "what if?" experiment with real existing objects, not two fresh recipes.
// Copies are evaluated in canonical geometry, never in the live physics layer.
function reuseWorld(s,d){
 ensureObjectIds(s);const pool=s.objects.slice(-60);
 if(pool.length<2)return {adopted:false,reason:'São necessários dois objetos existentes.'};
 const r=rng(d.seed>>>0),depth=Math.max(...pool.map(o=>o.generation));
 const advanced=pool.filter(o=>o.generation===depth),a=advanced[Math.floor(r()*advanced.length)];
 const peers=pool.filter(o=>o!==a),b=peers[Math.floor(r()*peers.length)];
 const parents=[a.objectId,b.objectId],dimension=s.dimension===2?2:3;
 const origin=shapeDescriptor([a,b],dimension),history=s.archive.slice(-12).map(x=>x.shapeDescriptor).filter(x=>validDescriptor(x,dimension));
 const generation=Math.min(1000000,1+Math.max(a.generation,b.generation));
 const layouts=[['espelhamento',[[ -1.4,-1.4,0],[1.4,-1.4,0],[1.4,1.4,0],[-1.4,1.4,0]]],['empilhamento',[[0,-2.4,0],[0,-.8,0],[0,.8,0],[0,2.4,0]]],['alternância',[[ -2.4,-.7,0],[-.8,.7,0],[.8,-.7,0],[2.4,.7,0]]]];
 if(dimension===3)layouts.push(['órbita espacial',[[ -1.5,-1.5,-1.5],[1.5,-1.5,1.5],[-1.5,1.5,1.5],[1.5,1.5,-1.5]]]);
 const trials=layouts.map(([name,positions])=>{
  const objects=positions.map(([x,y,z],i)=>{const p=i%2?b:a;return {...p,x,y,z,size:clamp(p.size*.8,.1,.85)};});
  const descriptor=shapeDescriptor(objects,dimension),difference=shapeDistance(descriptor,origin),novelty=history.length?Math.min(...history.map(h=>shapeDistance(descriptor,h))):difference;
  return {name,objects,difference,novelty,clearance:descriptor.clearance,score:.5*novelty+.3*difference+.2*descriptor.clearance};
 });
 const eligible=trials.filter(t=>t.clearance>=.95&&t.difference>.05).sort((x,y)=>y.score-x.score);
 const best=eligible[0],audit={parents,generation,dimension,seed:d.seed>>>0,scope:'cópias de objetos existentes; geometria canônica, sem ensaio físico',trials:trials.map(({objects,...metrics})=>metrics),adopted:!!best,selected:best?.name||null};
 if(!best)return {...audit,reason:'Nenhuma configuração ultrapassou os critérios geométricos.'};
 return {...audit,result:{title:'E se? '+best.name+' · geração '+generation,objects:best.objects,recipe:null,action:'add',usedInput:false}};
}


// Budgeted curiosity: compare new hypotheses to actual retained discoveries.
const CURIOSITY_MEMORY_LIMIT=96,CURIOSITY_BUDGET=8;
function curiosityMemory(records,dimension){
 if(!Array.isArray(records))return [];
 return records.slice(-CURIOSITY_MEMORY_LIMIT).filter(x=>x&&typeof x.key==='string'&&x.key.length<=100&&[2,3].includes(x.descriptor?.dimension)&&(dimension===undefined||x.descriptor.dimension===dimension)&&validDescriptor(x.descriptor,x.descriptor.dimension));
}
function curiousWorld(s,d,baseline,records=[]){
 ensureObjectIds(s);
 const dimension=s.dimension===2?2:3,pool=s.objects.slice(-60),r=rng(d.seed>>>0);
 if(pool.length<2)return {version:2,adopted:false,dimension,trials:[],reason:'São necessários dois objetos existentes.'};
 const depth=Math.max(...pool.map(o=>o.generation)),advanced=pool.filter(o=>o.generation===depth),a=advanced[Math.floor(r()*advanced.length)];
 const peers=pool.filter(o=>o!==a),b=peers[Math.floor(r()*peers.length)],parents=[a.objectId,b.objectId],generation=Math.min(1000000,1+Math.max(a.generation,b.generation));
 const family=[a.kind,b.kind].sort().join('+'),memory=curiosityMemory(records,dimension),known=new Set(memory.map(x=>x.key)),origin=shapeDescriptor([a,b],dimension);
 const recent=s.archive.slice(-12).map(x=>x.shapeDescriptor).filter(x=>validDescriptor(x,dimension));
 const reference=[...recent,...memory.map(x=>x.descriptor)];
 const metrics=objects=>{const descriptor=shapeDescriptor(objects,dimension),difference=shapeDistance(descriptor,origin),novelty=reference.length?Math.min(...reference.map(x=>shapeDistance(descriptor,x))):difference;return {descriptor,difference,novelty,clearance:descriptor.clearance,score:.55*novelty+.25*difference+.20*descriptor.clearance};};
 const baselineMetrics=metrics(validate(baseline).objects);
 const layouts=['linha','anel','zigue-zague','grade','arco',...(dimension===3?['hélice']:[])],plans=[];
 for(const layout of layouts)for(const count of [3,4,5,6])for(const spacing of [.9,1.25,1.6]){
  const key=[family,layout,count,spacing].join(':');if(!known.has(key))plans.push({key,layout,count,spacing,rank:r()});
 }
 plans.sort((x,y)=>x.rank-y.rank);
 const trials=plans.slice(0,CURIOSITY_BUDGET).map(({rank,...p})=>{
  const objects=Array.from({length:p.count},(_,i)=>{
   const t=i-(p.count-1)/2,theta=i*2*Math.PI/p.count,step=p.spacing;let x=0,y=0,z=0;
   if(p.layout==='linha')y=t*step;
   if(p.layout==='anel'){x=Math.cos(theta)*step*1.6;y=Math.sin(theta)*step*1.6;}
   if(p.layout==='zigue-zague'){x=t*step;y=(i%2?.65:-.65)*step;}
   if(p.layout==='grade'){x=(i%3-1)*step;y=(Math.floor(i/3)-(p.count>3?.5:0))*step;}
   if(p.layout==='arco'){const q=Math.PI*i/(p.count-1);x=Math.cos(q)*step*1.8;y=Math.sin(q)*step*1.8-step*.5;}
   if(p.layout==='hélice'){x=Math.cos(theta)*step;y=Math.sin(theta)*step;z=t*step*.8;}
   const parent=i%2?b:a;return {...parent,x,y,z,size:clamp(parent.size*.8,.1,.85)};
  });
  const m=metrics(objects),eligible=m.novelty>=.035&&m.difference>.05&&m.clearance>=.95;
  return {...p,...m,eligible,objects};
 });
 const best=trials.filter(t=>t.eligible).sort((x,y)=>y.score-x.score||x.key.localeCompare(y.key))[0];
 const audit={version:2,dimension,parents,generation,seed:d.seed>>>0,scope:'hipóteses geométricas parametrizadas em cópias; não simula física',memoryCount:memory.length,remaining:plans.length,baseline:{novelty:baselineMetrics.novelty,score:baselineMetrics.score},trials:trials.map(({objects,descriptor,...m})=>m),adopted:!!best,selected:best?.key||null};
 if(!best)return {...audit,reason:plans.length?'Nenhuma hipótese amostrada satisfez novidade, diferença e clearance.':'Repertório conhecido para este par de tipos; nenhuma hipótese restante.'};
 return {...audit,selectedLayout:best.layout,descriptor:best.descriptor,deltaBaseline:best.score-baselineMetrics.score,result:{title:'E se? '+best.layout+' · '+best.count+' objetos · G'+generation,objects:best.objects,recipe:null,action:'add',usedInput:false}};
}


// Causal functional bench: fixed environment, independent copies, matched controls.
// No live physics, no generated code, no claim about real materials.
const FUNCTION_PLANS=Object.freeze(['corrente','arvore','reforcada','flexivel']);
const FUNCTION_GOALS=Object.freeze(['transmissao','estabilidade']);
function functionGeometry(objects){
 const source=validate({objects}).objects;if(source.length<2)return [];
 const count=Math.min(12,source.length);
 const chosen=Array.from({length:count},(_,i)=>source[Math.floor(i*source.length/count)]);
 const center=['x','y','z'].map(k=>chosen.reduce((n,o)=>n+o[k],0)/count);
 const extent=Math.max(1,...chosen.flatMap(o=>['x','y','z'].map((k,i)=>Math.abs(o[k]-center[i]))));
 return chosen.map(o=>({...o,x:(o.x-center[0])*2.5/extent,y:(o.y-center[1])*2.5/extent,z:(o.z-center[2])*2.5/extent}));
}
function functionContext(objects,materialMode){
 const n=Math.min(12,objects.length);return 'bench1|3D|'+(materialMode==='variado'?'variado':'uniforme')+'|'+(n<=4?'2-4':n<=8?'5-8':'9-12');
}
function functionTrial(objects,plan,source,target,velocity,materialMode){
 const bodies=objects.map(o=>physicalBody(o,materialMode)),links=instantiateStructure(bodies,plan);
 throwBody(bodies[source],velocity);
 const entries=bodies.map(body=>({body,gravity:false,wind:0,field:0}));
 for(let i=0;i<36;i++)stepWorld(entries,1/60,{links,collisions:false,gravityStrength:0,motors:{enabled:false}});
 const p=objects[target],q=bodies[target];
 return {target:[q.x-p.x,q.y-p.y,q.z-p.z],retention:geometryRetention(objects,bodies),maxError:Math.max(0,...links.map(linkError))};
}

 // Fingerprint of the sampled geometry: sorted kinds, sizes and pair distances.
function functionFingerprint(objects){
 const o=functionGeometry(objects);if(o.length<2)return null;
 const q=v=>Math.round(v*1000),label=x=>x.kind+':'+q(x.size),pairs=[];
 for(let i=0;i<o.length;i++)for(let j=0;j<i;j++){
  const a=o[i],b=o[j];pairs.push([label(a),label(b)].sort().join('/')+':'+q(Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)));
 }
 return o.map(label).sort().join(',')+'|'+pairs.sort().join(',');
}
function compareFunction(objects,kind,materialMode,seed){
 if(!FUNCTION_PLANS.includes(kind))throw Error('Plano funcional inválido');
 const original=functionGeometry(objects);if(original.length<2)return {version:1,skipped:true,reason:'São necessários dois objetos.'};
 let source=0,target=1,distance=0;
 for(let i=0;i<original.length;i++)for(let j=0;j<i;j++){const a=original[i],b=original[j],d=Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);if(d>distance){source=j;target=i;distance=d;}}
 if(distance<.15)return {version:1,skipped:true,reason:'Geometria sem separação suficiente.'};
 const plan=structurePlan(original,kind);if(!plan.length)return {version:1,skipped:true,reason:'Nenhuma conexão válida.'};
 const a=original[source],b=original[target],axis=['x','y','z'].map(k=>(b[k]-a[k])/distance);
 const zero={x:0,y:0,z:0},evaluations=[];
 // Four matched conditions: connected/free, with/without intervention.
 const quietFree=functionTrial(original,[],source,target,zero,materialMode),quietLinked=functionTrial(original,plan,source,target,zero,materialMode);
 for(const v of [seed>>>0,(seed^0x9e3779b9)>>>0,(seed^0x85ebca6b)>>>0]){
  const r=rng(v),speed=2.5+r()*1.5,direction=r()<.5?-1:1;
  const velocity=Object.fromEntries(['x','y','z'].map((k,i)=>[k,axis[i]*speed*direction]));
  const free=functionTrial(original,[],source,target,velocity,materialMode),linked=functionTrial(original,plan,source,target,velocity,materialMode);
  const response=(x,q)=>Math.hypot(...x.target.map((u,i)=>u-q.target[i]))/(speed*.6);
  const transmission=clamp(response(linked,quietLinked)-response(free,quietFree),-1,1);
  const stability=clamp((linked.retention-quietLinked.retention)-(free.retention-quietFree.retention),-1,1);
  evaluations.push({seed:v,speed,direction,free,linked,transmission,stability});
 }
 const summarize=k=>{const gains=evaluations.map(e=>e[k]);return {mean:gains.reduce((a,b)=>a+b,0)/gains.length,wins:gains.filter(x=>x>.025).length,consistent:gains.every(x=>x>.025)};};
 return {version:1,fingerprint:functionFingerprint(objects),context:functionContext(original,materialMode),kind,objects:original.length,source,target,distance,plan,quietFree,quietLinked,evaluations,goals:{transmissao:summarize('transmission'),estabilidade:summarize('stability')},scope:'3D, 0.6 s, sem gravidade, colisões ou campo; quatro condições em cópias independentes'};
}

function commit(s,result,d,engine){let v=validate(result);let region=null;if(d.auditLive&&d.regionPlacement){const p=placeRegion(v.objects,roomShape(d.regionPlacement.room),d.regionPlacement.id,s.dimension);v.objects=p.objects;region={...d.regionPlacement,applied:p.applied,scale:p.scale};}let last=new Set((s.last?.signatures||[])),sig=v.objects.map(signature),novelty=1-sig.filter(x=>last.has(x)).length/sig.length;
 let before=s.objects.length,trace=d.auditLive,prior=trace?spatial(s.objects):null;
 const capacity=objectCapacity(s);let removedIds=[];
 if(trace){ensureObjectIds(s);const existing=s.objects.slice();for(const o of v.objects){o.objectId=nextObjectId(s);o.generation=d.reuse?.adopted===true?d.reuse.generation:0;}const retained=(v.action==='replace'?[]:existing).concat(v.objects).slice(-capacity);const alive=new Set(retained.map(o=>o.objectId));removedIds=existing.filter(o=>!alive.has(o.objectId)).map(o=>({id:o.objectId,kind:o.kind,generation:o.generation}));s.objects=retained;}
 else s.objects=(v.action==='replace'?[]:s.objects).concat(v.objects).slice(-capacity);
 s.cycle++;
 let item={cycle:s.cycle,title:v.title,mode:d.mode,engine,source:v.usedInput&&d.source?d.source.name:null,offered:(d.offered||d.source)?.name||null,recipe:v.recipe,count:v.objects.length,novelty,signatures:sig,pressure:s.pressure,action:v.action,removed:v.action==='replace'?before:Math.max(0,before+v.objects.length-capacity),preview:v.objects};
 if(trace){item.shapeDescriptor=shapeDescriptor(v.objects,s.dimension);}
 if(trace)item.audit={version:1,agentId:trace.agentId,at:trace.at,command:d.command,policy:d.policy||null,seed:d.seed,mode:d.mode,recipe:v.recipe,engine,offered:item.offered,selectedSource:d.source?.name||null,usedSource:item.source,sourceDecision:trace.sourceDecision,keepBefore:trace.keepBefore,keepAtCommit:trace.keepAtCommit,actionAfterPolicy:trace.actionAfterPolicy,motorAction:trace.motorAction,finalAction:v.action,removedByReplacement:v.action==='replace'?before:0,removedByCapacity:v.action==='replace'?0:item.removed,capacity,before:prior,created:spatial(v.objects),after:spatial(s.objects),worldBefore:trace.worldBefore,worldAfter:trace.worldOtherCount+s.objects.length,impulse:s.impulse,pressure:s.pressure,layoutOrigin:engine==='procedural'?'coordenadas de receita programada; nenhuma escolha aprendida de posição':'coordenadas propostas pelo modelo, limitadas pelo validador; intenção não verificada'};
 if(trace){item.audit.objectLifecycle={created:v.objects.map(o=>o.objectId),removed:removedIds,reason:v.action==='replace'?'replacement':'capacity'};if(d.reuse)item.audit.reuse=d.reuse;}
 if(region&&item.audit)item.audit.regionPlacement=region;s.last=item;s.archive.push(item);s.archive=s.archive.slice(-DNA.maxArchive);if(s.archive.length>30)delete s.archive[s.archive.length-31].preview;return item;}
function feedback(s,score){if(!s.last)return;const m=s.last.mode;s.preferences[m]=clamp((s.preferences[m]||0)+clamp(score,-1,1),-5,5);}
function demand(s){s.pressure=clamp(s.pressure+8,0,100);}
const api={DNA,TYPES,RECIPES,ensureObjectIds,restoreObjects,reuseWorld,FUNCTION_PLANS,FUNCTION_GOALS,functionContext,functionFingerprint,compareFunction,curiousWorld,curiosityMemory,CURIOSITY_MEMORY_LIMIT,CURIOSITY_BUDGET,clamp,rng,hash,state,accept,decide,procedural,validate,commit,spatial,observeRoom,LAYOUTS,layoutCreation,MATERIALS,materialName,setMaterial,physicalBody,GRAVITY_MODES,roomCapacity,objectCapacity,regionCells,explorationTarget,placeRegion,roomShape,defaultRoom,roomVertices,roomHull,editRoomCorner,roomPoint,roomPlanes,constrainRoom,sanitizeZones,regionalGravity,gravityVector,stepBody,fieldAcceleration,stepWorld,collideBodies,MAX_LINKS,makeLink,linkTarget,linkError,advanceMotors,solveLinks,connectBodies,STRUCTURES,structurePlan,instantiateStructure,structuralTrial,compareStructure,MOTOR_PHASES,MOTOR_FREQS,MOTOR_AMPS,validMotorGenome,motorGenomeId,motorPlan,motorTrial,compareMotorGenome,throwBody,TOOLS,toolImpulse,trialTool,compareTool,COMBINATIONS,combinationId,validCombination,compositeImpulse,compareCombination,SEQUENCE_OBJECTIVES,SEQUENCE_DELAYS,SEQUENCE_GAINS,validSequence,sequenceId,sequenceTrial,compareSequence,geometryRetention,GEOMETRY_BASES,GEOMETRY_SCALES,GEOMETRY_SPACING,GEOMETRY_AXES,validGenome,genomeId,geometryPair,geometryClearance,shapeDescriptor,validDescriptor,shapeDistance,visualFeatures,REPLAY_MAX_FRAMES,REPLAY_MAX_OBJECTS,REPLAY_FRAME_OBJECTS,replayFrame,validateReplay,signature,feedback,demand};if(typeof module!=='undefined')module.exports=api;else root.Cain=api;
})(globalThis);
