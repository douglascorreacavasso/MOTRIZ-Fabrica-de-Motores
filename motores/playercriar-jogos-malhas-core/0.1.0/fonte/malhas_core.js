'use strict';
(function(G){
const Solid=typeof module==='object'&&module.exports?require('./engines/solid_guard.js'):G.PlayerSolidGuard;
const MAX=60000, copy=m=>JSON.parse(JSON.stringify(m)), key=(a,b)=>a<b?a+':'+b:b+':'+a;
const sub=(a,b)=>a.map((x,i)=>x-b[i]), add=(a,b)=>a.map((x,i)=>x+b[i]), scale=(a,s)=>a.map(x=>x*s);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=a=>{const n=Math.hypot(...a);return n>1e-12?scale(a,1/n):[0,0,0];};
function primitive(kind){
 if(kind==='plane')return {v:[[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],f:[[0,1,2],[0,2,3]]};
 if(kind==='cube')return {v:[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],f:[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]};
 if(kind==='sphere'){const m={v:[[0,0,1],[0,0,-1],[1,0,0],[0,1,0],[-1,0,0],[0,-1,0]],f:[]};for(let i=0;i<4;i++){let a=2+i,b=2+(i+1)%4;m.f.push([0,a,b],[1,b,a]);}return m;}
 throw Error('Primitiva desconhecida');
}
function normals(m){const n=m.v.map(()=>[0,0,0]);for(const [a,b,c] of m.f){const w=cross(sub(m.v[b],m.v[a]),sub(m.v[c],m.v[a]));for(const i of [a,b,c])n[i]=add(n[i],w);}return n.map(unit);}
function inspect(m){
 if(!m||!Array.isArray(m.v)||!Array.isArray(m.f)||m.v.length>MAX||m.f.length>MAX*2)return {ok:false,error:'estrutura ou limite inválido'};
 let invalid=0,degenerate=0,duplicate=0;const edges=new Map(),seen=new Set(),used=new Set();
 for(const f of m.f){if(!Array.isArray(f)||f.length!==3||f.some(i=>!Number.isInteger(i)||i<0||i>=m.v.length)){invalid++;continue;}
 if(f.some(i=>!Array.isArray(m.v[i])||m.v[i].length!==3||!m.v[i].every(Number.isFinite))){invalid++;continue;}
 const fk=[...f].sort((a,b)=>a-b).join(':');if(seen.has(fk))duplicate++;seen.add(fk);
 if(new Set(f).size!==3||Math.hypot(...cross(sub(m.v[f[1]],m.v[f[0]]),sub(m.v[f[2]],m.v[f[0]])))<1e-10)degenerate++;
 f.forEach(i=>used.add(i));for(let j=0;j<3;j++){const a=f[j],b=f[(j+1)%3],k=key(a,b),e=edges.get(k)||[0,0];e[0]++;e[1]+=a<b?1:-1;edges.set(k,e);}
 }
 const badVertices=m.v.filter(v=>!Array.isArray(v)||v.length!==3||!v.every(Number.isFinite)).length;
 let boundary=0,nonManifold=0,winding=0;for(const [n,d] of edges.values()){if(n===1)boundary++;if(n>2)nonManifold++;if(n===2&&d!==0)winding++;}
 const isolated=m.v.length-used.size;
 return {ok:m.f.length>0&&!invalid&&!badVertices&&!degenerate&&!duplicate&&!nonManifold&&!winding&&!isolated,vertices:m.v.length,faces:m.f.length,edges:edges.size,boundary,nonManifold,winding,invalid,badVertices,degenerate,duplicate,isolated,closed:boundary===0&&nonManifold===0&&m.f.length>0};
}
function checked(m){const v=inspect(m);if(!v.ok)throw Error('Malha inválida: '+JSON.stringify(v));return m;}
function assertSolid(m){checked(m);return Solid.assert(m);}
function transitionSolid(before,after){checked(after);return Solid.transition(before,after);}
function subdivide(m,spherical=false){checked(m);if(m.f.length*4>MAX*2)throw Error('Limite de subdivisão');const out={v:copy(m.v),f:[]},cache=new Map();
 function mid(a,b){const k=key(a,b);if(cache.has(k))return cache.get(k);let p=scale(add(m.v[a],m.v[b]),.5);if(spherical)p=unit(p);if(out.v.length>=MAX)throw Error('Limite de vértices');const i=out.v.push(p)-1;cache.set(k,i);return i;}
 for(const [a,b,c] of m.f){const x=mid(a,b),y=mid(b,c),z=mid(c,a);out.f.push([a,x,z],[x,b,y],[z,y,c],[x,y,z]);}return assertSolid(out);
}
function move(m,i,delta){checked(m);if(!Number.isInteger(i)||i<0||i>=m.v.length||!Array.isArray(delta)||delta.length!==3||!delta.every(Number.isFinite))throw Error('Seleção inválida');const o=copy(m);o.v[i]=add(o.v[i],delta);return transitionSolid(m,o);}
function extrude(m,i,d){checked(m);if(!Number.isInteger(i)||i<0||i>=m.f.length||!Number.isFinite(d)||Math.abs(d)<1e-6||m.v.length+3>MAX)throw Error('Extrusão inválida');const o=copy(m),f=o.f[i],n=unit(cross(sub(o.v[f[1]],o.v[f[0]]),sub(o.v[f[2]],o.v[f[0]]))),top=f.map(j=>o.v.push(add(o.v[j],scale(n,d)))-1);o.f[i]=top;for(let j=0;j<3;j++){const k=(j+1)%3;o.f.push([f[j],f[k],top[k]],[f[j],top[k],top[j]]);}return assertSolid(o);}
function displace(m,amount,frequency=3){checked(m);if(!Number.isFinite(amount)||Math.abs(amount)>.5||!Number.isFinite(frequency)||frequency<1||frequency>32)throw Error('Amplitude/frequência inválida');const n=normals(m),o=copy(m);o.v=o.v.map((p,i)=>add(p,scale(n[i],amount*Math.sin(p[0]*frequency+0.7)*Math.cos(p[1]*frequency+0.3)*Math.cos(p[2]*frequency))));return transitionSolid(m,o);}
function smooth(m,factor=.25){checked(m);if(!Number.isFinite(factor)||factor<0||factor>.5)throw Error('Fator inválido');const near=m.v.map(()=>new Set()),counts=new Map();for(const f of m.f)for(let i=0;i<3;i++){const a=f[i],b=f[(i+1)%3];near[a].add(b);near[b].add(a);const k=key(a,b);counts.set(k,(counts.get(k)||0)+1);}const border=new Set();for(const [k,n] of counts)if(n===1)k.split(':').forEach(i=>border.add(+i));
 const o=copy(m);o.v=m.v.map((p,i)=>{if(border.has(i)||!near[i].size)return [...p];let a=[0,0,0];for(const j of near[i])a=add(a,m.v[j]);return add(scale(p,1-factor),scale(a,factor/near[i].size));});return transitionSolid(m,o);}
function uv(m){checked(m);return m.f.map(([a,b,c])=>{const n=cross(sub(m.v[b],m.v[a]),sub(m.v[c],m.v[a])).map(Math.abs),axis=n.indexOf(Math.max(...n)),axes=[0,1,2].filter(i=>i!==axis);return [a,b,c].map(i=>axes.map(j=>m.v[i][j]*.5+.5));});}
function obj(m){assertSolid(m);const u=uv(m),n=normals(m),s=['# PLAYER mesh / UV projetado por face'];for(const p of m.v)s.push('v '+p.join(' '));for(const f of u)for(const t of f)s.push('vt '+t.join(' '));for(const p of n)s.push('vn '+p.join(' '));m.f.forEach((f,i)=>s.push('f '+f.map((j,k)=>(j+1)+'/'+(i*3+k+1)+'/'+(j+1)).join(' ')));return s.join('\n')+'\n';}

function insetFace(m,i,t=.25){checked(m);if(!Number.isInteger(i)||i<0||i>=m.f.length||!Number.isFinite(t)||t<=.01||t>=.9||m.v.length+3>MAX)throw Error('Inset inválido');const o=copy(m),f=m.f[i],center=scale(f.reduce((p,j)=>p.map((x,k)=>x+m.v[j][k]),[0,0,0]),1/3),inner=f.map(j=>o.v.push(m.v[j].map((x,k)=>x*(1-t)+center[k]*t))-1);o.f[i]=inner;for(let j=0;j<3;j++){const k=(j+1)%3;o.f.push([f[j],f[k],inner[k]],[f[j],inner[k],inner[j]]);}return assertSolid(o);}
const recipes=[
['Bloco low-poly','cube',0,'Cor sólida, silhueta, câmera ampla; primitiva.'],
['Objeto texturizado','cube',1,'UV0 e diffuse 256; extrusão e corte.'],
['Arquitetura modular','cube',2,'UV1 e lightmap a produzir; inset.'],
['Superfície normal-mapped','sphere',2,'Normais, suavização; silhueta preservada.'],
['Objeto PBR','sphere',3,'Albedo, normal, roughness, metallic e AO.'],
['Superfície detalhada','sphere',4,'Microtexturas, desgaste; câmera próxima.'],
['Forma procedural','sphere',4,'Máscaras e blend; triplanar pendente.'],
['Relevo geométrico','sphere',5,'Displacement real; luz lateral para inspeção.'],
['Malha para reconstrução','sphere',5,'LOD e UV; fotogrametria pendente.'],
['Malha para cinema','sphere',6,'High-poly; baking, GI e path tracing pendentes.']];
function example(level){if(!Number.isInteger(level)||level<1||level>10)throw Error('Nível inválido');const r=recipes[level-1];let m=primitive(r[1]);for(let i=0;i<r[2];i++)m=subdivide(m,r[1]==='sphere');if(level>=8)m=displace(m,.09,8);return m;}


function edgeList(m){checked(m);const es=new Map();for(let i=0;i<m.f.length;i++){const f=m.f[i];for(let j=0;j<3;j++){const a=f[j],b=f[(j+1)%3],k=key(a,b);if(!es.has(k))es.set(k,{a:Math.min(a,b),b:Math.max(a,b),faces:[]});es.get(k).faces.push(i);}}return [...es.values()];}
function validEdge(m,a,b){const e=edgeList(m).find(e=>key(e.a,e.b)===key(a,b));if(!Number.isInteger(a)||!Number.isInteger(b)||!e)throw Error('Aresta inexistente');return e;}
function moveEdge(m,a,b,d){validEdge(m,a,b);if(!Array.isArray(d)||d.length!==3||!d.every(Number.isFinite))throw Error('Vetor inválido');const o=copy(m);o.v[a]=add(o.v[a],d);o.v[b]=add(o.v[b],d);return transitionSolid(m,o);}
function splitEdge(m,a,b,t=.5){validEdge(m,a,b);if(!Number.isFinite(t)||t<=.001||t>=.999||m.v.length>=MAX)throw Error('Posição do corte inválida');const o={v:copy(m.v),f:[]},i=o.v.push(add(scale(m.v[a],1-t),scale(m.v[b],t)))-1;for(const f of m.f){if(!f.includes(a)||!f.includes(b)){o.f.push([...f]);continue;}const j=f.findIndex((x,k)=>(x===a&&f[(k+1)%3]===b)||(x===b&&f[(k+1)%3]===a));const x=f[j],y=f[(j+1)%3],z=f[(j+2)%3];o.f.push([x,i,z],[i,y,z]);}return assertSolid(o);}
function vertexFans(m){checked(m);const incident=m.v.map(()=>[]);for(let i=0;i<m.f.length;i++)for(const j of m.f[i])incident[j].push(i);const bad=[];for(let v=0;v<incident.length;v++){const fs=incident[v],adj=new Map(),seen=new Set();for(const i of fs){for(const k of m.f[i])if(k!==v){if(!adj.has(k))adj.set(k,[]);adj.get(k).push(i);}}const stack=[fs[0]];while(stack.length){const i=stack.pop();if(seen.has(i))continue;seen.add(i);for(const k of m.f[i])if(k!==v)for(const j of adj.get(k))if(!seen.has(j))stack.push(j);}if(seen.size!==fs.length)bad.push(v);}return bad;}
function collapseEdge(m,a,b){const e=validEdge(m,a,b),es=edgeList(m),na=new Set(),nb=new Set(),op=new Set();if(vertexFans(m).length)throw Error('Corrija leques desconectados antes de soldar');for(const f of m.f){if(f.includes(a))f.filter(i=>i!==a).forEach(i=>na.add(i));if(f.includes(b))f.filter(i=>i!==b).forEach(i=>nb.add(i));if(f.includes(a)&&f.includes(b))f.filter(i=>i!==a&&i!==b).forEach(i=>op.add(i));}const common=[...na].filter(i=>nb.has(i));if(common.length!==op.size||common.some(i=>!op.has(i)))throw Error('Soldagem violaria a topologia local');const border=new Set(es.filter(e=>e.faces.length===1).flatMap(e=>[e.a,e.b]));if(e.faces.length===2&&(border.has(a)||border.has(b)))throw Error('Soldagem interna junto à fronteira bloqueada');const old=inspect(m),o=copy(m);o.v[a]=scale(add(o.v[a],o.v[b]),.5);o.f=o.f.filter(f=>!(f.includes(a)&&f.includes(b))).map(f=>f.map(i=>i===b?a:i));o.v.splice(b,1);o.f=o.f.map(f=>f.map(i=>i>b?i-1:i));checked(o);if(inspect(o).closed!==old.closed||vertexFans(o).length)throw Error('Soldagem alteraria o fechamento ou os leques');return assertSolid(o);}
function atlasUV(m,padding=.08){checked(m);if(!Number.isFinite(padding)||padding<.01||padding>.25)throw Error('Margem UV inválida');const n=Math.ceil(Math.sqrt(m.f.length)),raw=uv(m);return raw.map((tri,i)=>{const x=i%n,y=Math.floor(i/n),min=[Math.min(...tri.map(p=>p[0])),Math.min(...tri.map(p=>p[1]))],max=[Math.max(...tri.map(p=>p[0])),Math.max(...tri.map(p=>p[1]))],d=Math.max(max[0]-min[0],max[1]-min[1]);if(!(d>0))throw Error('UV degenerado');return tri.map(p=>[(x+padding+(p[0]-min[0])/d*(1-2*padding))/n,(y+padding+(p[1]-min[1])/d*(1-2*padding))/n]);});}
function objAtlas(m){assertSolid(m);const u=atlasUV(m),n=normals(m),s=['# PLAYER / atlas UV por triangulo'];for(const p of m.v)s.push('v '+p.join(' '));for(const f of u)for(const t of f)s.push('vt '+t.join(' '));for(const p of n)s.push('vn '+p.join(' '));m.f.forEach((f,i)=>s.push('f '+f.map((j,k)=>(j+1)+'/'+(i*3+k+1)+'/'+(j+1)).join(' ')));return s.join('\n')+'\n';}


function displaceHeight(m,sample,amount=.1,repeat=1){
 checked(m);if(typeof sample!=='function'||!Number.isFinite(amount)||Math.abs(amount)>.3||!Number.isFinite(repeat)||repeat<.25||repeat>8)throw Error('Parâmetros do mapa inválidos');
 const n=normals(m),o=copy(m);
 o.v=m.v.map((p,i)=>{const w=n[i].map(Math.abs),sum=w.reduce((a,b)=>a+b,0);if(sum<1e-9)throw Error('Normal inválida');
 const h=(w[0]*sample(p[1]*repeat*.5+.5,p[2]*repeat*.5+.5)+w[1]*sample(p[0]*repeat*.5+.5,p[2]*repeat*.5+.5)+w[2]*sample(p[0]*repeat*.5+.5,p[1]*repeat*.5+.5))/sum;
 if(!Number.isFinite(h)||h<0||h>1)throw Error('Altura fora de 0–1');return add(p,scale(n[i],amount*(h-.5)));});
 checked(o);for(let i=0;i<m.f.length;i++){const [a,b,c]=m.f[i],old=cross(sub(m.v[b],m.v[a]),sub(m.v[c],m.v[a])),next=cross(sub(o.v[b],o.v[a]),sub(o.v[c],o.v[a]));if(old.reduce((s,x,j)=>s+x*next[j],0)<=0)throw Error('Deslocamento inverteria uma face; reduza a amplitude');}
 return transitionSolid(m,o);
}

const api={assertSolid,transitionSolid,displaceHeight,edgeList,moveEdge,splitEdge,collapseEdge,atlasUV,vertexFans,objAtlas,MAX,primitive,normals,inspect,subdivide,move,extrude,displace,smooth,uv,obj,copy,insetFace,recipes,example};
if(typeof module==='object'&&module.exports)module.exports=api;else G.PlayerMesh=api;
})(typeof globalThis!=='undefined'?globalThis:this);
