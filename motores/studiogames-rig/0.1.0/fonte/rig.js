(function(root){'use strict';
// Fixed humanoid bind skeleton in normalized entity coordinates. Parent indices are topological.
const bones=[
 ['pelvis',-1,[0,.49,0]],['spine',0,[0,.58,0]],['chest',1,[0,.72,0]],['neck',2,[0,.82,0]],['head',3,[0,.86,0]],
 ['upperArmL',2,[.145,.74,0]],['forearmL',5,[.28,.59,0]],['handL',6,[.365,.455,0]],
 ['upperArmR',2,[-.145,.74,0]],['forearmR',8,[-.28,.59,0]],['handR',9,[-.365,.455,0]],
 ['thighL',0,[.09,.49,0]],['shinL',11,[.105,.265,0]],['footL',12,[.11,.07,0]],
 ['thighR',0,[-.09,.49,0]],['shinR',14,[-.105,.265,0]],['footR',15,[-.11,.07,0]]
];
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),scale=(a,k)=>a.map(v=>v*k),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>scale(a,1/(Math.hypot(...a)||1)),mul=(a,b)=>a.map((v,i)=>v*b[i]);
const identity=()=>[[1,0,0],[0,1,0],[0,0,1]],apply=(m,v)=>m.map(row=>dot(row,v)),matrixMul=(a,b)=>a.map(row=>b[0].map((_,j)=>row.reduce((s,x,k)=>s+x*b[k][j],0)));
function rotation(a){const [x,y,z]=a.map(v=>v*Math.PI/180),cx=Math.cos(x),sx=Math.sin(x),cy=Math.cos(y),sy=Math.sin(y),cz=Math.cos(z),sz=Math.sin(z);return matrixMul([[cz,-sz,0],[sz,cz,0],[0,0,1]],matrixMul([[cy,0,sy],[0,1,0],[-sy,0,cy]],[[1,0,0],[0,cx,-sx],[0,sx,cx]]));}
function legacyBody(){
 const vertices=[],faces=[],weights=[];
 const w=(i,j,t)=>j===undefined?[[i,1]]:[[i,1-t],[j,t]];
 // Each limb has continuous ring topology across its joints; body has separate closed shells.
 function tube(nodes,seg=12){
  const start=vertices.length;
  for(let i=0;i<nodes.length;i++){
   const [c,r,d,weight]=nodes[i],prev=nodes[Math.max(0,i-1)][0],next=nodes[Math.min(nodes.length-1,i+1)][0],axis=unit(sub(next,prev)),u=unit(cross(axis,[0,0,1])),v=unit(cross(axis,u));
   for(let j=0;j<seg;j++){const a=j*2*Math.PI/seg;vertices.push(add(c,add(scale(u,Math.cos(a)*r),scale(v,Math.sin(a)*d))));weights.push(weight.map(x=>x.slice()));}
  }
  for(let i=0;i<nodes.length-1;i++)for(let j=0;j<seg;j++){const a=start+i*seg+j,b=start+i*seg+(j+1)%seg,c=b+seg,d=a+seg;faces.push([a,b,d],[b,c,d]);}
  const bottom=vertices.length;vertices.push(nodes[0][0].slice(),nodes.at(-1)[0].slice());weights.push(nodes[0][3].map(x=>x.slice()),nodes.at(-1)[3].map(x=>x.slice()));const end=start+(nodes.length-1)*seg;
  for(let j=0;j<seg;j++){const k=(j+1)%seg;faces.push([bottom,start+k,start+j],[bottom+1,end+j,end+k]);}
 }
 tube([[[0,.435,0],.065,.075,w(0)],[[0,.49,0],.13,.115,w(0)],[[0,.56,0],.105,.09,w(0,1,.5)],[[0,.65,0],.135,.105,w(1,2,.45)],[[0,.73,0],.16,.105,w(2)],[[0,.79,0],.09,.075,w(2,3,.5)],[[0,.845,0],.045,.055,w(3)]]);
 tube([[[0,.835,0],.043,.055,w(3,4,.5)],[[0,.875,0],.075,.095,w(4)],[[0,.93,0],.085,.10,w(4)],[[0,.98,0],.04,.05,w(4)]]);
 for(const [s,u,f,h,t,k,foot] of [[1,5,6,7,11,12,13],[-1,8,9,10,14,15,16]]){
  tube([[[s*.125,.75,0],.044,.062,w(2,u,.6)],[[s*.18,.70,0],.055,.065,w(u)],[[s*.255,.615,0],.046,.055,w(u,f,.25)],[[s*.28,.59,0],.04,.049,w(u,f,.5)],[[s*.31,.545,0],.041,.045,w(f)],[[s*.365,.455,0],.026,.034,w(f,h,.5)],[[s*.394,.415,0],.036,.043,w(h)],[[s*.421,.385,0],.02,.03,w(h)]]);
  tube([[[s*.085,.505,0],.063,.085,w(0,t,.5)],[[s*.09,.45,0],.073,.09,w(t)],[[s*.102,.31,0],.052,.065,w(t,k,.2)],[[s*.105,.265,0],.044,.057,w(t,k,.5)],[[s*.108,.22,0],.053,.06,w(k)],[[s*.11,.09,0],.032,.045,w(k,foot,.35)],[[s*.11,.065,0],.032,.045,w(k,foot,.6)],[[s*.11,.035,0],.04,.06,w(foot)]]);
  tube([[[s*.11,.012,.025],.035,.042,w(foot)],[[s*.11,.032,.025],.048,.08,w(foot)],[[s*.11,.066,.025],.035,.045,w(foot)]]);
 }
 return {mesh:{vertices,faces},rig:{type:'humanoid-v1',pose:{},weights}};
}
// One exterior isosurface of the union of anatomical volumes. No internal caps or overlapping shells.
function body(){
 const segments=[
 [[0,.47,0],[0,.60,0],.10,.115,0,1],[[0,.60,0],[0,.73,0],.115,.145,1,2],[[0,.73,0],[0,.83,0],.145,.045,2,3],[[0,.83,0],[0,.90,0],.045,.079,3,4],[[0,.90,0],[0,.925,0],.079,.065,4,4]
 ];
 for(const [s,u,f,h,t,k,foot] of [[1,5,6,7,11,12,13],[-1,8,9,10,14,15,16]])segments.push(
 [[s*.125,.735,0],[s*.28,.59,0],.054,.039,u,f],
 [[s*.28,.59,0],[s*.365,.455,0],.039,.027,f,h],
 [[s*.365,.455,0],[s*.41,.40,0],.027,.029,h,h],
 [[s*.082,.49,0],[s*.105,.265,0],.07,.043,t,k],
 [[s*.105,.265,0],[s*.11,.075,0],.043,.033,k,foot],
 [[s*.11,.075,0],[s*.11,.046,.045],.033,.036,foot,foot]);
 const metric=v=>[v[0],v[1],v[2]*1.3];
 const prepared=segments.map(([a,b,r,s,i,j])=>{a=metric(a);b=metric(b);return {a,d:sub(b,a),r,s,i,j};});
 function field(v){const p=metric(v);let best=Infinity;for(const q of prepared){const t=Math.max(0,Math.min(1,dot(sub(p,q.a),q.d)/(dot(q.d,q.d)||1)));best=Math.min(best,Math.hypot(...sub(p,add(q.a,scale(q.d,t))))-(q.r+(q.s-q.r)*t));}return best;}
 // Freudenthal triangulation of a regular grid; crossing vertices are shared by edge ID.
 const nx=25,ny=25,nz=10,pts=[],values=[],vertices=[],faces=[],edges=new Map();
 const idx=(x,y,z)=>(y*(nz+1)+z)*(nx+1)+x;
 for(let y=0;y<=ny;y++)for(let z=0;z<=nz;z++)for(let x=0;x<=nx;x++){const v=[x/nx-.5,y/ny,(z/nz-.5)*.4];pts.push(v);let d=field(v);values.push(Math.abs(d)<1e-9?1e-9:d);}
 function edge(a,b){const k=a<b?a+':'+b:b+':'+a;if(!edges.has(k)){const t=values[a]/(values[a]-values[b]);edges.set(k,vertices.length);vertices.push(pts[a].map((v,i)=>v+(pts[b][i]-v)*t));}return edges.get(k);}
 function face(a,b,c,out){const n=cross(sub(vertices[b],vertices[a]),sub(vertices[c],vertices[a]));faces.push(dot(n,out)>0?[a,b,c]:[a,c,b]);}
 const tets=[[0,1,3,7],[0,1,5,7],[0,2,3,7],[0,2,6,7],[0,4,5,7],[0,4,6,7]];
 for(let y=0;y<ny;y++)for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){
 const cube=Array.from({length:8},(_,i)=>idx(x+(i&1),y+((i>>1)&1),z+((i>>2)&1)));if(cube.every(i=>values[i]>0)||cube.every(i=>values[i]<0))continue;
 for(const tet of tets){const v=tet.map(i=>cube[i]),inside=v.filter(i=>values[i]<0),outside=v.filter(i=>values[i]>0);if(!inside.length||!outside.length)continue;
 const center=ids=>scale(ids.reduce((s,i)=>add(s,pts[i]),[0,0,0]),1/ids.length),out=sub(center(outside),center(inside));
 if(inside.length===1){const [a,b,c]=outside.map(i=>edge(inside[0],i));face(a,b,c,out);}
 else if(outside.length===1){const [a,b,c]=inside.map(i=>edge(i,outside[0]));face(a,b,c,out);}
 else{const [a,b]=inside,[c,d]=outside,A=edge(a,c),B=edge(a,d),C=edge(b,c),D=edge(b,d);face(A,B,D,out);face(A,D,C,out);}
 }}
 if(vertices.length>4096||faces.length>8192)throw Error('Limite do corpo unificado');
 // Smooth Gaussian distance weights avoid hard seams at joint transitions.
 const weights=vertices.map(v=>{const scores=bones.map(([name,parent,p],i)=>{const child=bones.find(b=>b[1]===i),d=sub(child?child[2]:p,p),t=Math.max(0,Math.min(1,dot(sub(v,p),d)/(dot(d,d)||1)));return [i,Math.hypot(...sub(v,add(p,scale(d,t))))];}).sort((a,b)=>a[1]-b[1]).slice(0,4),min=scores[0][1]**2,raw=scores.map(([i,d])=>[i,Math.exp(-(d*d-min)/(.065**2))]),sum=raw.reduce((s,x)=>s+x[1],0);return raw.map(([i,w])=>[i,w/sum]);});
 return {mesh:{vertices,faces},rig:{type:'humanoid-v1',pose:{},weights,solidSkin:true}};
}
function valid(mesh,rig){return !!(mesh&&rig&&rig.type==='humanoid-v1'&&(rig.fit===undefined||validFit(rig.fit))&&(rig.motion===undefined||validMotion(rig.motion))&&rig.pose&&typeof rig.pose==='object'&&!Array.isArray(rig.pose)&&Object.entries(rig.pose).every(([k,v])=>bones.some(b=>b[0]===k)&&Array.isArray(v)&&v.length===3&&v.every(x=>Number.isFinite(x)&&Math.abs(x)<=180))&&Array.isArray(rig.weights)&&rig.weights.length===mesh.vertices.length&&rig.weights.every(w=>Array.isArray(w)&&w.length>=1&&w.length<=4&&new Set(w.map(x=>Array.isArray(x)?x[0]:null)).size===w.length&&w.every(x=>Array.isArray(x)&&x.length===2&&Number.isInteger(x[0])&&x[0]>=0&&x[0]<bones.length&&Number.isFinite(x[1])&&x[1]>=0&&x[1]<=1)&&Math.abs(w.reduce((s,x)=>s+x[1],0)-1)<1e-6));}
function transforms(rig,size,pose=rig.pose){const result=[];for(const [name,parent,coord] of bones){const bind=mul(jointCoord(name,coord,rig.fit),size),r=rotation(pose[name]||[0,0,0]);if(parent<0)result.push({bind,origin:bind,matrix:r});else{const p=result[parent];result.push({bind,origin:add(p.origin,apply(p.matrix,sub(bind,p.bind))),matrix:matrixMul(p.matrix,r)});}}return result;}
function deform(mesh,rig,size,pose=rig.pose){const t=transforms(rig,size,pose);return mesh.vertices.map((v,i)=>{const p=mul(v,size);return rig.weights[i].reduce((out,[b,w])=>{const q=t[b];return add(out,scale(add(q.origin,apply(q.matrix,sub(p,q.bind))),w));},[0,0,0]);});}
function preset(name){if(name==='rest')return {};if(name==='wave')return {upperArmL:[0,0,90],forearmL:[0,0,30]};if(name==='stride')return {thighL:[25,0,0],thighR:[-25,0,0],shinL:[-25,0,0],upperArmL:[-20,0,0],upperArmR:[20,0,0]};throw Error('Pose inválida');}
// Procedural movement clips, not learned motion capture. Each node is an editable pose.
const frame=(t,pose)=>({t,pose});
const walkPose=(a,b)=>({thighL:[a,0,0],thighR:[-a,0,0],shinL:[Math.min(0,-b),0,0],shinR:[Math.min(0,b),0,0],upperArmL:[-a*.7,0,0],upperArmR:[a*.7,0,0]});
const library={
 idle:{duration:2,loop:true,keys:[frame(0,{}),frame(1,{chest:[2,0,0],neck:[-2,0,0]}),frame(2,{})]},
 walk:{duration:1,loop:true,keys:[frame(0,walkPose(25,15)),frame(.25,walkPose(0,32)),frame(.5,walkPose(-25,-15)),frame(.75,walkPose(0,-32)),frame(1,walkPose(25,15))]},
 run:{duration:.65,loop:true,keys:[frame(0,walkPose(42,35)),frame(.1625,walkPose(0,60)),frame(.325,walkPose(-42,-35)),frame(.4875,walkPose(0,-60)),frame(.65,walkPose(42,35))]},
 wave:{duration:1.6,loop:true,keys:[frame(0,{}),frame(.4,{upperArmL:[0,0,90],forearmL:[0,0,30]}),frame(.8,{upperArmL:[0,0,90],forearmL:[0,0,-15]}),frame(1.2,{upperArmL:[0,0,90],forearmL:[0,0,30]}),frame(1.6,{})]},
 crouch:{duration:1.2,loop:false,keys:[frame(0,{}),frame(.6,{thighL:[-45,0,0],thighR:[-45,0,0],shinL:[75,0,0],shinR:[75,0,0],spine:[20,0,0]}),frame(1.2,{thighL:[-45,0,0],thighR:[-45,0,0],shinL:[75,0,0],shinR:[75,0,0],spine:[20,0,0]})]},
 reach:{duration:1,loop:false,keys:[frame(0,{}),frame(.5,{upperArmR:[-65,0,0],forearmR:[-20,0,0],chest:[10,0,0]}),frame(1,{})]},
 jump:{duration:.8,loop:false,keys:[frame(0,{}),frame(.2,{thighL:[-35,0,0],thighR:[-35,0,0],shinL:[55,0,0],shinR:[55,0,0]}),frame(.4,{upperArmL:[-70,0,0],upperArmR:[-70,0,0],thighL:[20,0,0],thighR:[20,0,0]}),frame(.8,{})]},
 aim:{duration:.8,loop:false,keys:[frame(0,{}),frame(.4,{upperArmL:[-65,0,15],upperArmR:[-65,0,-15],forearmL:[-25,0,0],forearmR:[-25,0,0]}),frame(.8,{upperArmL:[-65,0,15],upperArmR:[-65,0,-15],forearmL:[-25,0,0],forearmR:[-25,0,0]})]},
 react:{duration:.65,loop:false,keys:[frame(0,{}),frame(.2,{spine:[-15,0,0],head:[-15,0,0],upperArmL:[-20,0,20],upperArmR:[-20,0,-20]}),frame(.65,{})]}
};
function validPose(p){return !!p&&typeof p==='object'&&!Array.isArray(p)&&Object.entries(p).every(([k,v])=>bones.some(b=>b[0]===k)&&Array.isArray(v)&&v.length===3&&v.every(x=>Number.isFinite(x)&&Math.abs(x)<=180));}
function validClip(c){return !!c&&(c.events===undefined||(Array.isArray(c.events)&&c.events.length<=100&&c.events.every((e,i)=>e&&Number.isFinite(e.t)&&e.t>0&&e.t<=c.duration&&typeof e.name==='string'&&/^[a-zA-Z0-9_-]{1,40}$/.test(e.name)&&(!i||e.t>=c.events[i-1].t))))&&Number.isFinite(c.duration)&&c.duration>=.1&&c.duration<=60&&typeof c.loop==='boolean'&&Array.isArray(c.keys)&&c.keys.length>=2&&c.keys.length<=120&&c.keys[0]?.t===0&&c.keys.at(-1)?.t===c.duration&&c.keys.every((k,i)=>k&&Number.isFinite(k.t)&&k.t>=0&&k.t<=c.duration&&(!i||k.t>c.keys[i-1].t)&&validPose(k.pose));}
library.shoot={duration:.9,loop:true,keys:[frame(0,{upperArmL:[-65,0,15],upperArmR:[-65,0,-15],forearmL:[-25,0,0],forearmR:[-25,0,0]}),frame(.4,{upperArmL:[-65,0,15],upperArmR:[-65,0,-15],forearmL:[-25,0,0],forearmR:[-25,0,0]}),frame(.5,{upperArmL:[-59,0,15],upperArmR:[-59,0,-15],forearmL:[-30,0,0],forearmR:[-30,0,0]}),frame(.9,{upperArmL:[-65,0,15],upperArmR:[-65,0,-15],forearmL:[-25,0,0],forearmR:[-25,0,0]})],events:[{t:.4,name:'virtual-fire'}]};
library.aim.events=[{t:.4,name:'aim-ready'}];library.reach.events=[{t:.5,name:'interact'}];library.walk.events=[{t:.25,name:'step'},{t:.75,name:'step'}];
function clip(name){if(!Object.hasOwn(library,name))throw Error('Movimento desconhecido');return JSON.parse(JSON.stringify(library[name]));}
function sample(c,t){if(!validClip(c)||!Number.isFinite(t))throw Error('Clipe inválido');t=c.loop?((t%c.duration)+c.duration)%c.duration:Math.max(0,Math.min(c.duration,t));let i=1;while(i<c.keys.length-1&&c.keys[i].t<t)i++;const a=c.keys[i-1],b=c.keys[i],f=(t-a.t)/(b.t-a.t);return Object.fromEntries(bones.map(([name])=>[name,(a.pose[name]||[0,0,0]).map((v,j)=>v+((b.pose[name]||[0,0,0])[j]-v)*f)]));}
function crossedEvents(c,from,to){if(!validClip(c)||!Number.isFinite(from)||!Number.isFinite(to)||from<0||to<from||to-from>60)throw Error('Intervalo de movimento inválido');const out=[];if(!c.events?.length)return out;if(!c.loop){return c.events.filter(e=>e.t>from&&e.t<=to).map(e=>({...e}));}for(let cycle=Math.floor(from/c.duration);cycle<=Math.floor(to/c.duration);cycle++){for(const e of c.events){const t=cycle*c.duration+e.t;if(t>from&&t<=to)out.push({t,name:e.name});if(out.length>=256)return out;}}return out;}
function validMotion(m){return !!m&&['auto','clip'].includes(m.mode)&&(m.gait===undefined||['walk','run'].includes(m.gait))&&validClip(m.clip)&&Number.isFinite(m.speed)&&m.speed>=.1&&m.speed<=4;}
function validFit(f){return !!f&&Array.isArray(f.offset)&&f.offset.length===3&&f.offset.every(x=>Number.isFinite(x)&&Math.abs(x)<=.5)&&Array.isArray(f.scale)&&f.scale.length===3&&f.scale.every(x=>Number.isFinite(x)&&x>=.1&&x<=2)&&(f.joints===undefined||!!f.joints&&typeof f.joints==='object'&&!Array.isArray(f.joints)&&Object.entries(f.joints).every(([k,v])=>bones.some(b=>b[0]===k)&&Array.isArray(v)&&v.length===3&&v.every((x,i)=>Number.isFinite(x)&&x>=(i===1?0:-.5)&&x<=(i===1?1:.5))));}
function bindCoord(coord,fit){return fit?coord.map((x,i)=>(x-(i===1?.5:0))*fit.scale[i]+(i===1?.5:0)+fit.offset[i]):coord;}
function jointCoord(name,coord,fit){return fit?.joints?.[name]?.slice()||bindCoord(coord,fit);}
function bind(mesh,size,fit={offset:[0,0,0],scale:[1,1,1]}){
 if(!validFit(fit)||!Array.isArray(mesh?.vertices)||mesh.vertices.length<3||mesh.vertices.length>4096||!Array.isArray(size)||size.length!==3||size.some(x=>!Number.isFinite(x)||x<=0))throw Error('Ajuste do esqueleto inválido');
 const joints=bones.map(b=>jointCoord(b[0],b[2],fit)),segments=bones.map((b,i)=>{const child=bones.findIndex(x=>x[1]===i);return [joints[i],child>=0?joints[child]:joints[i]];});
 const weights=mesh.vertices.map(p=>{const scores=segments.map(([a,b],i)=>{const d=sub(b,a),t=Math.max(0,Math.min(1,dot(sub(p,a),d)/(dot(d,d)||1))),dist=Math.hypot(...sub(p,add(a,scale(d,t))));return [i,dist];}).sort((a,b)=>a[1]-b[1]).slice(0,4),min=scores[0][1]**2,raw=scores.map(([i,d])=>[i,Math.exp(-(d*d-min)/(.065**2))]),sum=raw.reduce((s,x)=>s+x[1],0);return raw.map(([i,w])=>[i,w/sum]);});
 return {type:'humanoid-v1',pose:{},weights,fit:JSON.parse(JSON.stringify(fit))};
}
// OBJ geometry-only import, positive and negative indices; polygon fans (convex faces).
function importOBJ(text){
 if(typeof text!=='string'||text.length>5e6)throw Error('OBJ maior que 5 MB');const vertices=[],faces=[];
 for(const line of text.split(/\r?\n/)){const a=line.split('#')[0].trim().split(/\s+/);if(a[0]==='v'){const v=a.slice(1,4).map(Number);if(v.length!==3||!v.every(Number.isFinite)||vertices.length>=4096)throw Error('Vértices OBJ inválidos ou excedem 4096');vertices.push(v);}else if(a[0]==='f'){const ids=a.slice(1).filter(x=>!x.startsWith('#')).map(x=>{const raw=x.split('/')[0];if(!/^-?\d+$/.test(raw))throw Error('Índice OBJ inválido');const n=Number(raw);return n<0?vertices.length+n:n-1;});if(ids.length<3||ids.some(i=>i<0||i>=vertices.length)||new Set(ids).size!==ids.length)throw Error('Face OBJ inválida');for(let j=1;j<ids.length-1;j++){if(faces.length>=8192)throw Error('Limite de 8192 triângulos');faces.push([ids[0],ids[j],ids[j+1]]);}}}
 if(vertices.length<3||!faces.length)throw Error('OBJ sem geometria');const lo=[0,1,2].map(i=>Math.min(...vertices.map(v=>v[i]))),hi=[0,1,2].map(i=>Math.max(...vertices.map(v=>v[i]))),extent=hi.map((x,i)=>x-lo[i]);if(extent.some(x=>x<1e-8))throw Error('Modelo deve ter volume nos três eixos');const size=extent.map(x=>Math.max(.02,x*1.8/extent[1]));if(size.some(x=>x>1000))throw Error('Proporção OBJ fora do limite');const mesh={vertices:vertices.map(v=>v.map((x,i)=>(x-lo[i])/extent[i]-(i===1?0:.5))),faces};if(faces.some(f=>{const [a,b,c]=f.map(i=>mesh.vertices[i]);return Math.hypot(...cross(sub(b,a),sub(c,a)))<1e-10;}))throw Error('OBJ contém face degenerada');return {mesh,size};
}
// Immutable key operations shared by the visual timeline and JSON editor.
function setKey(c,time,pose){if(!validClip(c)||!Number.isFinite(time)||time<0||time>c.duration||!validPose(pose))throw Error('Nó inválido');const q=JSON.parse(JSON.stringify(c));q.keys=q.keys.filter(k=>Math.abs(k.t-time)>1e-8);q.keys.push({t:time,pose:JSON.parse(JSON.stringify(pose))});q.keys.sort((a,b)=>a.t-b.t);if(!validClip(q))throw Error('Limite ou ordem dos nós');return q;}
function removeKey(c,index){if(!validClip(c)||!Number.isInteger(index)||index<=0||index>=c.keys.length-1)throw Error('Os nós inicial e final são obrigatórios');const q=JSON.parse(JSON.stringify(c));q.keys.splice(index,1);return q;}
function moveKey(c,index,time){if(!validClip(c)||!Number.isInteger(index)||index<=0||index>=c.keys.length-1||!Number.isFinite(time)||time<=c.keys[index-1].t+1e-6||time>=c.keys[index+1].t-1e-6)throw Error('O nó deve permanecer entre seus vizinhos');const q=JSON.parse(JSON.stringify(c));q.keys[index].t=time;return q;}
function resizeClip(c,duration){if(!validClip(c)||!Number.isFinite(duration)||duration<.1||duration>60)throw Error('Duração inválida');const q=JSON.parse(JSON.stringify(c)),scale=duration/c.duration;q.keys=q.keys.map(k=>({...k,t:k.t*scale}));q.keys[0].t=0;q.keys.at(-1).t=duration;if(q.events)q.events=q.events.map(e=>({...e,t:Math.min(duration,e.t*scale)}));q.duration=duration;if(!validClip(q))throw Error('Duração inválida');return q;}
function adjustJoint(mesh,rig,size,name,position){if(!bones.some(b=>b[0]===name))throw Error('Osso desconhecido');const fit=JSON.parse(JSON.stringify(rig.fit||{offset:[0,0,0],scale:[1,1,1]}));fit.joints={...(fit.joints||{}),[name]:position};if(!validFit(fit))throw Error('Articulação fora do volume local');const centers=bones.map(b=>jointCoord(b[0],b[2],fit));for(let i=1;i<bones.length;i++)if(Math.hypot(...sub(centers[i],centers[bones[i][1]]))<.001)throw Error('Articulações sobrepostas');const next=bind(mesh,size,fit);if(rig.solidSkin)next.solidSkin=true;next.pose=JSON.parse(JSON.stringify(rig.pose));if(rig.motion)next.motion=JSON.parse(JSON.stringify(rig.motion));return next;}
function setWeight(mesh,rig,index,bone,weight){if(!valid(mesh,rig)||!Number.isInteger(index)||!mesh.vertices[index]||!Number.isInteger(bone)||!bones[bone]||!Number.isFinite(weight)||weight<0||weight>1)throw Error('Peso inválido');const q=JSON.parse(JSON.stringify(rig)),old=q.weights[index].filter(w=>w[0]!==bone&&w[1]>0).sort((a,b)=>b[1]-a[1]).slice(0,weight>0?3:4);if(weight<1&&!old.length)throw Error('Escolha um segundo osso para redistribuir o peso');const sum=old.reduce((s,w)=>s+w[1],0);q.weights[index]=old.filter(()=>weight<1).map(([i,w])=>[i,w/sum*(1-weight)]);if(weight>0)q.weights[index].push([bone,weight]);return q;}
// Two-joint CCD inverse kinematics in entity-local physical units.
const limbs=Object.freeze({handL:[7,6,5],handR:[10,9,8],footL:[13,12,11],footR:[16,15,14]});
const transpose=m=>m[0].map((_,i)=>m.map(r=>r[i]));
function axisRotation(axis,a){const [x,y,z]=axis,c=Math.cos(a),s=Math.sin(a),t=1-c;return [[t*x*x+c,t*x*y-s*z,t*x*z+s*y],[t*x*y+s*z,t*y*y+c,t*y*z-s*x],[t*x*z-s*y,t*y*z+s*x,t*z*z+c]];}
function toEuler(m){const y=Math.asin(Math.max(-1,Math.min(1,-m[2][0]))),cy=Math.cos(y);let x,z;if(Math.abs(cy)>1e-7){x=Math.atan2(m[2][1],m[2][2]);z=Math.atan2(m[1][0],m[0][0]);}else{x=0;z=Math.atan2(-m[0][1],m[1][1]);}return [x,y,z].map(a=>Math.max(-180,Math.min(180,a*180/Math.PI)));}
function solveIK(rig,size,limb,target,options={}){
 if(!Object.hasOwn(limbs,limb)||!validPose(rig?.pose)||!Array.isArray(size)||size.length!==3||size.some(v=>!Number.isFinite(v)||v<=0)||!Array.isArray(target)||target.length!==3||target.some(v=>!Number.isFinite(v)||Math.abs(v)>3))throw Error('Alvo IK inválido');
 const {iterations=48,tolerance=.002}=options;if(!Number.isInteger(iterations)||iterations<1||iterations>100||!Number.isFinite(tolerance)||tolerance<=0||tolerance>.1)throw Error('Parâmetros IK inválidos');
 const [end,...chain]=limbs[limb],goal=mul(target,size),pose=JSON.parse(JSON.stringify(rig.pose)),initial=transforms(rig,size,pose);let best=JSON.parse(JSON.stringify(pose)),error=Math.hypot(...sub(initial[end].origin,goal)),used=0;
 // A fixed limb chain avoids dragging the torso or unrelated limbs.
 for(let i=0;i<iterations&&error>tolerance;i++){used=i+1;for(const j of chain){const t=transforms(rig,size,pose),pivot=t[j].origin,u=sub(t[end].origin,pivot),v=sub(goal,pivot),lu=Math.hypot(...u),lv=Math.hypot(...v);if(lu<1e-9||lv<1e-9)continue;
 const a=scale(u,1/lu),b=scale(v,1/lv),cos=Math.max(-1,Math.min(1,dot(a,b)));if(cos>1-1e-12)continue;let axis=cross(a,b);if(Math.hypot(...axis)<1e-8)axis=cross(a,Math.abs(a[0])<.8?[1,0,0]:[0,1,0]);const parent=bones[j][1],pm=parent>=0?t[parent].matrix:identity(),localAxis=apply(transpose(pm),unit(axis)),angle=Math.min(Math.acos(cos),Math.PI/3);
 pose[bones[j][0]]=toEuler(matrixMul(axisRotation(localAxis,angle),rotation(pose[bones[j][0]]||[0,0,0])));
 const e=Math.hypot(...sub(transforms(rig,size,pose)[end].origin,goal));if(e<error){error=e;best=JSON.parse(JSON.stringify(pose));}
 if(error<=tolerance)break;
 }}
 return {pose:best,error,reached:error<=tolerance,iterations:used,position:transforms(rig,size,best)[end].origin.map((v,i)=>v/size[i])};
}
// Local weighted-region edit, preserving the original mesh and normalized influences.
function paintWeights(mesh,rig,size,index,bone,radius,strength,target){
 if(!valid(mesh,rig)||!Number.isInteger(index)||!mesh.vertices[index]||!Number.isInteger(bone)||!bones[bone]||!Array.isArray(size)||size.length!==3||size.some(v=>!Number.isFinite(v)||v<=0)||!Number.isFinite(radius)||radius<=0||radius>10||!Number.isFinite(strength)||strength<0||strength>1||!Number.isFinite(target)||target<0||target>1)throw Error('Pincel de pesos inválido');
 const next=JSON.parse(JSON.stringify(rig)),center=mul(mesh.vertices[index],size);let count=0;
 for(let i=0;i<mesh.vertices.length;i++){const d=Math.hypot(...sub(mul(mesh.vertices[i],size),center));if(d>=radius)continue;const old=rig.weights[i],w=old.find(v=>v[0]===bone)?.[1]||0,f=strength*(1-d/radius)**2,value=w+(target-w)*f;if(Math.abs(value-w)<1e-8)continue;
 let rest=old.filter(v=>v[0]!==bone&&v[1]>0).sort((a,b)=>b[1]-a[1]).slice(0,value>1e-8?3:4);
 if(!rest.length&&value<1-1e-8){const parent=bones[bone][1];rest=[[parent<0?1:parent,1]];}
 const total=rest.reduce((s,v)=>s+v[1],0);const weights=value>=1-1e-8?[[bone,1]]:rest.map(([b,w])=>[b,w/total*(1-value)]);if(value>1e-8&&value<1-1e-8)weights.push([bone,value]);const sum=weights.reduce((s,v)=>s+v[1],0);next.weights[i]=weights.map(([b,w])=>[b,w/sum]);count++;
 }return {rig:next,count};
}
const api={bones,body,legacyBody,valid,transforms,deform,preset,library,clip,sample,crossedEvents,validClip,validMotion,validFit,bind,importOBJ,jointCoord,adjustJoint,setWeight,setKey,removeKey,moveKey,resizeClip,limbs,solveIK,paintWeights};if(typeof module!=='undefined')module.exports=api;else root.SGRig=api;
})(globalThis);
