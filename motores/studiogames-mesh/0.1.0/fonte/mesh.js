(function(root){'use strict';
function box(){const m=(typeof module!=='undefined'?require('./geometry.js'):root.SGGeometry).build('box');return {vertices:m.vertices.map(v=>v.slice()),faces:m.faces.map(f=>f.slice())};}
function subdivide(m){if(m.faces.length*4>8192)throw Error('Limite de subdivisão: 8192 triângulos por peça');const vertices=m.vertices.map(v=>v.slice()),faces=[],edges=new Map();
function mid(a,b){const k=[Math.min(a,b),Math.max(a,b)].join(':');if(!edges.has(k)){if(vertices.length>=4096)throw Error('Limite de 4096 vértices');edges.set(k,vertices.length);vertices.push(vertices[a].map((x,i)=>(x+vertices[b][i])/2));}return edges.get(k);}
for(const [a,b,c] of m.faces){const ab=mid(a,b),bc=mid(b,c),ca=mid(c,a);faces.push([a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]);}return {vertices,faces,...(m.faceSlots?{faceSlots:m.faceSlots.flatMap(s=>[s,s,s,s])}:{})};}
function moveVertex(m,index,v){if(!Number.isInteger(index)||!m.vertices[index]||!Array.isArray(v)||v.length!==3||v.some((x,i)=>!Number.isFinite(x)||x<(i===1?0:-.5)||x>(i===1?1:.5)))throw Error('Vértice fora dos limites locais');const vertices=m.vertices.map((p,i)=>i===index?v.slice():p.slice());return {vertices,faces:m.faces.map(f=>f.slice()),...(m.faceSlots?{faceSlots:m.faceSlots.slice()}:{})};}
// Closed, convex-section stone with tapered caps and seeded irregularity.
// Local coordinates stay within the same normalized box used by collision bounds.
function stone(seed=1,wear=.65){
 if(!Number.isInteger(seed)||seed<0||seed>2147483647||!Number.isFinite(wear)||wear<0||wear>1)throw Error('Parâmetros da pedra inválidos');
 let state=seed>>>0;const random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 const ring=[[-.5,-.31],[-.31,-.5],[.31,-.5],[.5,-.31],[.5,.31],[.31,.5],[-.31,.5],[-.5,.31]];
 const jitter=ring.map(()=>.90+random()*.10),vertices=[],faces=[];
 const levels=[.03,.17,.48,.83,.97],taper=[.70,.96,1,.96,.72];
 for(let j=0;j<levels.length;j++)for(let i=0;i<8;i++){
  const [x,z]=ring[i],f=taper[j]*(1-wear*(1-jitter[i]))*(1-wear*random()*.055);
  vertices.push([x*f,levels[j]+(random()-.5)*.04*wear,z*f]);
 }
 for(let j=0;j<4;j++)for(let i=0;i<8;i++){const a=j*8+i,b=j*8+(i+1)%8,c=b+8,d=a+8;faces.push([a,d,c],[a,c,b]);}
 const bottom=vertices.length;vertices.push([0,.03,0],[0,.97,0]);
 for(let i=0;i<8;i++){const k=(i+1)%8;faces.push([bottom,i,k],[bottom+1,32+k,32+i]);}
 return {vertices,faces};
}
const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.hypot(...a);
function topology(m){const edges=new Map(),neighbors=m.vertices.map(()=>new Set()),normals=m.vertices.map(()=>[0,0,0]);let degenerate=0;
 for(const f of m.faces){const [a,b,c]=f.map(i=>m.vertices[i]),n=cross(sub(b,a),sub(c,a));if(norm(n)<1e-10)degenerate++;
 for(const i of f)normals[i]=normals[i].map((x,j)=>x+n[j]);
 for(let i=0;i<3;i++){const a=f[i],b=f[(i+1)%3],key=[Math.min(a,b),Math.max(a,b)].join(':');edges.set(key,(edges.get(key)||0)+1);neighbors[a].add(b);neighbors[b].add(a);}}
 return {edges:[...edges.keys()].map(k=>k.split(':').map(Number)),boundary:[...edges.values()].filter(n=>n===1).length,nonManifold:[...edges.values()].filter(n=>n>2).length,degenerate,neighbors,normals};}
function sculpt(m,index,mode,radius,strength){
 if(!Number.isInteger(index)||!m.vertices[index]||!['inflate','deflate','smooth'].includes(mode)||!Number.isFinite(radius)||radius<.01||radius>2||!Number.isFinite(strength)||strength<0||strength>1)throw Error('Pincel inválido');
 const t=topology(m),center=m.vertices[index],original=m.vertices,clamp=(x,i)=>Math.max(i===1?0:-.5,Math.min(i===1?1:.5,x));
 if(t.degenerate)throw Error('Corrija faces degeneradas antes de esculpir');
 const delta=original.map((v,i)=>{const distance=norm(sub(v,center));if(distance>=radius)return [0,0,0];const w=(1-distance/radius)**2*strength;
 if(mode==='smooth'){const adjacent=[...t.neighbors[i]];if(!adjacent.length)return [0,0,0];return v.map((x,j)=>(adjacent.reduce((s,k)=>s+original[k][j],0)/adjacent.length-x)*w*.5);}
 const n=t.normals[i],len=norm(n)||1;return n.map(x=>x/len*w*.12*(mode==='inflate'?1:-1));});
 // Backtracking rejects collapsed or reversed faces; no claim of global self-intersection detection.
 for(let scale=1;scale>=1/128;scale/=2){const vertices=original.map((v,i)=>v.map((x,j)=>clamp(x+delta[i][j]*scale,j)));
 if(m.faces.every(f=>{const [a,b,c]=f.map(i=>original[i]),[d,e,g]=f.map(i=>vertices[i]),before=cross(sub(b,a),sub(c,a)),after=cross(sub(e,d),sub(g,d));return norm(after)>Math.max(1e-10,norm(before)*.05)&&dot(before,after)>0;}))return {vertices,faces:m.faces.map(f=>f.slice()),...(m.faceSlots?{faceSlots:m.faceSlots.slice()}:{})};}
 throw Error('Pincel bloqueado para preservar as faces');}
function worldVertices(e){const a=e.rotationY*Math.PI/180,c=Math.cos(a),s=Math.sin(a);return e.mesh.vertices.map(v=>{const [x,y,z]=v.map((n,i)=>n*e.size[i]);return [e.position[0]+c*x+s*z,e.position[1]+y,e.position[2]-s*x+c*z];});}
function pickVertex(points,x,y,tolerance=12){let best=null;for(let i=0;i<points.length;i++){const q=points[i];if(!q.every(Number.isFinite)||q[2]<=.1)continue;const d=Math.hypot(q[0]-x,q[1]-y);if(d>tolerance)continue;if(!best||d<best.d-2||(Math.abs(d-best.d)<=2&&q[2]<best.depth))best={index:i,d,depth:q[2]};}return best?.index??null;}
// One stroke is sampled at bounded screen-space intervals, independent of frame rate.
function strokeSamples(from,to,spacing=10,limit=16){
 if(!Array.isArray(from)||!Array.isArray(to)||from.length!==2||to.length!==2||![...from,...to,spacing].every(Number.isFinite)||spacing<=0||!Number.isInteger(limit)||limit<1||limit>64)throw Error('Traçado inválido');
 const dx=to[0]-from[0],dy=to[1]-from[1],d=Math.hypot(dx,dy),n=Math.min(limit,Math.floor(d/spacing));if(!n)return [];
 return Array.from({length:n},(_,i)=>{const t=(i+1)*spacing/d;return [from[0]+dx*t,from[1]+dy*t];});
}
// Inset an individual triangle, preserving its outer edges and winding.
function insetFace(m,index,amount=.25){
 if(!Number.isInteger(index)||!m.faces[index]||!Number.isFinite(amount)||amount<=0||amount>=.95)throw Error('Inset: escolha uma face e um fator entre 0 e 0,95');
 if(m.vertices.length+3>4096||m.faces.length+6>8192)throw Error('Limite de topologia');
 const f=m.faces[index],pts=f.map(i=>m.vertices[i]),n=cross(sub(pts[1],pts[0]),sub(pts[2],pts[0]));
 if(norm(n)<1e-10)throw Error('Face degenerada');
 const center=pts[0].map((_,i)=>(pts[0][i]+pts[1][i]+pts[2][i])/3),vertices=m.vertices.map(v=>v.slice()),inner=pts.map(v=>{const i=vertices.length;vertices.push(v.map((x,j)=>x+(center[j]-x)*amount));return i;});
 const faces=m.faces.map(f=>f.slice());faces[index]=inner;
 for(let i=0;i<3;i++){const j=(i+1)%3;faces.push([f[i],f[j],inner[j]],[f[i],inner[j],inner[i]]);}
 for(const t of [faces[index],...faces.slice(-6)]){const [a,b,c]=t.map(i=>vertices[i]);if(norm(cross(sub(b,a),sub(c,a)))<1e-10)throw Error('Inset pequeno demais para a face');}
 return {vertices,faces};
}
// Pick projected triangle under cursor; depth is perspective-correct (reciprocal interpolation).
function pickFace(points,faces,x,y){
 let best=null;
 for(let i=0;i<faces.length;i++){const [a,b,c]=faces[i].map(j=>points[j]);if(![a,b,c].every(p=>p&&p.every(Number.isFinite)&&p[2]>.1))continue;
 const det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);if(Math.abs(det)<1e-8)continue;
 const u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/det,v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/det,w=1-u-v;
 if(Math.min(u,v,w)<-1e-7)continue;
 const depth=1/(u/a[2]+v/b[2]+w/c[2]);if(!best||depth<best.depth)best={index:i,depth};
 }
 return best?.index??null;
}
// Extrude a triangular cap along its oriented local normal. Reject out-of-bounds geometry.
function extrudeFace(m,index,distance){
 if(!Number.isInteger(index)||!m.faces[index]||!Number.isFinite(distance)||Math.abs(distance)<.0001||Math.abs(distance)>.5)throw Error('Extrusão: distância absoluta entre 0,0001 e 0,5');
 if(m.vertices.length+3>4096||m.faces.length+6>8192)throw Error('Limite de topologia');
 const f=m.faces[index],pts=f.map(i=>m.vertices[i]),n=cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])),len=norm(n);
 if(len<1e-10)throw Error('Face degenerada');
 const vertices=m.vertices.map(v=>v.slice()),cap=pts.map(v=>{const q=v.map((x,j)=>x+n[j]/len*distance);if(q.some((x,j)=>x<(j===1?0:-.5)-1e-10||x>(j===1?1:.5)+1e-10))throw Error('Extrusão fora dos limites da peça; use distância menor ou negativa');const i=vertices.length;vertices.push(q.map((x,j)=>Math.max(j===1?0:-.5,Math.min(j===1?1:.5,x))));return i;});
 const faces=m.faces.map(f=>f.slice());faces[index]=cap;
 for(let i=0;i<3;i++){const j=(i+1)%3;faces.push([f[i],f[j],cap[j]],[f[i],cap[j],cap[i]]);}
 const result={vertices,faces};if(topology(result).degenerate)throw Error('Extrusão gerou face degenerada');return result;
}
// Split all incident faces, avoiding T-junctions on shared edges.
function splitEdge(m,a,b,factor=.5){
 if(!Number.isInteger(a)||!Number.isInteger(b)||a===b||!m.vertices[a]||!m.vertices[b]||!Number.isFinite(factor)||factor<=.001||factor>=.999)throw Error('Divisão de aresta inválida');
 const incident=m.faces.filter(f=>f.includes(a)&&f.includes(b)).length;
 if(!incident||incident>2)throw Error('Aresta inexistente ou não-manifold');
 if(m.vertices.length+1>4096||m.faces.length+incident>8192)throw Error('Limite de topologia');
 const vertices=m.vertices.map(v=>v.slice()),mid=vertices.length;vertices.push(vertices[a].map((x,i)=>x+(vertices[b][i]-x)*factor));
 const faces=[];for(const f of m.faces){if(!f.includes(a)||!f.includes(b)){faces.push(f.slice());continue;}for(let i=0;i<3;i++){const x=f[i],y=f[(i+1)%3],z=f[(i+2)%3];if((x===a&&y===b)||(x===b&&y===a)){faces.push([x,mid,z],[mid,y,z]);break;}}}
 const result={vertices,faces};if(topology(result).degenerate)throw Error('Divisão gerou face degenerada');return result;
}
function pickEdge(points,edges,x,y,tolerance=10){
 let best=null;for(let i=0;i<edges.length;i++){const [a,b]=edges[i].map(j=>points[j]);if(![a,b].every(p=>p&&p.every(Number.isFinite)&&p[2]>.1))continue;const dx=b[0]-a[0],dy=b[1]-a[1],d2=dx*dx+dy*dy;if(d2<1e-8)continue;const t=Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/d2)),d=Math.hypot(x-a[0]-t*dx,y-a[1]-t*dy),depth=1/((1-t)/a[2]+t/b[2]);if(d<=tolerance&&(!best||d<best.d-2||(Math.abs(d-best.d)<=2&&depth<best.depth)))best={index:i,d,depth};}return best?.index??null;
}
// Extrude a connected planar disk as one cap, with walls only on its boundary.
function extrudeRegion(m,indices,distance){
 if(!Array.isArray(indices)||indices.length<2||indices.length>8192||new Set(indices).size!==indices.length||indices.some(i=>!Number.isInteger(i)||!m.faces[i])||!Number.isFinite(distance)||Math.abs(distance)<.0001||Math.abs(distance)>.5)throw Error('Região ou distância inválida');
 const selected=new Set(indices),edges=new Map(),verts=new Set(),faceNormals=new Map(),adj=new Map(indices.map(i=>[i,[]]));
 const key=(a,b)=>[Math.min(a,b),Math.max(a,b)].join(':');
 const all=new Map();
 for(let i=0;i<m.faces.length;i++){const f=m.faces[i];for(let j=0;j<3;j++){const a=f[j],b=f[(j+1)%3],k=key(a,b);if(!all.has(k))all.set(k,[]);all.get(k).push({a,b,i});}}
 const first=m.faces[indices[0]].map(i=>m.vertices[i]),n=cross(sub(first[1],first[0]),sub(first[2],first[0])),len=norm(n);if(len<1e-10)throw Error('Face degenerada');const normal=n.map(x=>x/len);
 for(const i of indices){const f=m.faces[i],p=f.map(j=>m.vertices[j]),v=cross(sub(p[1],p[0]),sub(p[2],p[0])),l=norm(v);if(l<1e-10||dot(v,normal)/l<.999999||p.some(x=>Math.abs(dot(sub(x,first[0]),normal))>1e-6))throw Error('Selecione faces coplanares com mesma orientação');
  for(let j=0;j<3;j++){const a=f[j],b=f[(j+1)%3],k=key(a,b);verts.add(a);if(!edges.has(k))edges.set(k,[]);edges.get(k).push({a,b,i});}}
 const boundary=[];
 for(const [k,es] of edges){const incident=all.get(k);if(incident.length!==2||incident[0].a!==incident[1].b||es.length>2)throw Error('Região exige malha fechada e orientada');
  if(es.length===2){adj.get(es[0].i).push(es[1].i);adj.get(es[1].i).push(es[0].i);}
  else{const e=es[0],other=incident.find(v=>!selected.has(v.i));if(!other)throw Error('Borda inválida');
   // Inward motion along an adjacent face would produce overlapping side walls.
   if(distance<0){const q=m.faces[other.i].map(j=>m.vertices[j]),v=cross(sub(q[1],q[0]),sub(q[2],q[0]));if(Math.abs(dot(v,normal))<=norm(v)*1e-6)throw Error('Aplique inset antes de rebaixar esta borda');}
   boundary.push(e);}}
 const visited=new Set([indices[0]]),queue=[indices[0]];for(let i=0;i<queue.length;i++)for(const j of adj.get(queue[i]))if(!visited.has(j)){visited.add(j);queue.push(j);}if(visited.size!==indices.length)throw Error('Região deve ser conectada por arestas');
 const next=new Map(),incoming=new Set();for(const {a,b} of boundary){if(next.has(a)||incoming.has(b))throw Error('Contorno ramificado');next.set(a,b);incoming.add(b);}
 if(!boundary.length)throw Error('Região sem contorno');let v=boundary[0].a,steps=0;do{v=next.get(v);if(v===undefined||++steps>boundary.length)throw Error('Contorno inválido');}while(v!==boundary[0].a);if(steps!==boundary.length)throw Error('Região com múltiplos contornos não suportada');
 const boundaryVerts=new Set(next.keys()),external=new Set(m.faces.flatMap((f,i)=>selected.has(i)?[]:f));for(const v of verts)if(!boundaryVerts.has(v)&&external.has(v))throw Error('Vértice interno compartilhado fora da região');
 if(m.vertices.length+boundaryVerts.size>4096||m.faces.length+boundary.length*2>8192)throw Error('Limite de topologia');
 const vertices=m.vertices.map(v=>v.slice()),map=new Map();for(const i of verts){const p=m.vertices[i].map((x,j)=>x+normal[j]*distance);if(p.some((x,j)=>x<(j===1?0:-.5)-1e-10||x>(j===1?1:.5)+1e-10))throw Error('Extrusão fora dos limites da peça');const q=p.map((x,j)=>Math.max(j===1?0:-.5,Math.min(j===1?1:.5,x)));if(boundaryVerts.has(i)){map.set(i,vertices.length);vertices.push(q);}else{map.set(i,i);vertices[i]=q;}}
 const faces=m.faces.map((f,i)=>selected.has(i)?f.map(j=>map.get(j)):f.slice());for(const {a,b} of boundary)faces.push([a,b,map.get(b)],[a,map.get(b),map.get(a)]);
 const result={vertices,faces};if(topology(result).degenerate)throw Error('Extrusão gerou face degenerada');return result;
}
// Reflect a whole mesh about its local midplane, correcting triangle winding.
function mirror(m,axis){
 if(![0,1,2].includes(axis))throw Error('Eixo de espelhamento inválido');
 return {vertices:m.vertices.map(v=>v.map((x,j)=>j===axis?(axis===1?1-x:-x):x)),faces:m.faces.map(([a,b,c])=>[a,c,b])};
}
// Edit existing symmetric vertex pairs; do not guess when pairing is ambiguous.
function symmetricMove(m,index,target,axis=0,tolerance=1e-5){
 if(![0,1,2].includes(axis)||!Number.isFinite(tolerance)||tolerance<=0||tolerance>.001)throw Error('Simetria inválida');
 const validated=moveVertex(m,index,target),reflect=v=>v.map((x,j)=>j===axis?(axis===1?1-x:-x):x),p=m.vertices[index],opposite=reflect(p),matches=m.vertices.map((v,i)=>norm(sub(v,opposite))<=tolerance?i:-1).filter(i=>i>=0);
 if(matches.length!==1)throw Error('Par simétrico ausente ou ambíguo');
 const pair=matches[0];if(pair===index){if(Math.abs(target[axis]-(axis===1?.5:0))>1e-10)throw Error('Vértice central deve permanecer no plano de simetria');}else{validated.vertices[pair]=reflect(target);}
 for(const f of m.faces){const [a,b,c]=f.map(i=>m.vertices[i]),[d,e,g]=f.map(i=>validated.vertices[i]),before=cross(sub(b,a),sub(c,a)),after=cross(sub(e,d),sub(g,d));if(norm(after)<1e-10||dot(before,after)<=0)throw Error('Simetria bloquearia ou inverteria uma face');}
 return validated;
}
const guard=fn=>(...args)=>{const result=fn(...args),S=typeof module!=='undefined'?require('./solidity.js'):root.SGSolid;if(!S.validSurface(result))throw Error('Operação bloqueada: superfícies cruzadas');return result;};
const api={box,subdivide:guard(subdivide),moveVertex:guard(moveVertex),stone,topology,sculpt:guard(sculpt),worldVertices,pickVertex,strokeSamples,insetFace:guard(insetFace),pickFace,extrudeFace:guard(extrudeFace),splitEdge:guard(splitEdge),pickEdge,extrudeRegion:guard(extrudeRegion),mirror:guard(mirror),symmetricMove:guard(symmetricMove)};if(typeof module!=='undefined')module.exports=api;else root.SGMesh=api;
})(globalThis);
