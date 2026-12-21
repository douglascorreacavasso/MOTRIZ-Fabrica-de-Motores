(function(root){'use strict';
// Shared solid geometry checks. Contact is permitted; penetration is not.
// Triangle tests use floating-point tolerances, not exact arithmetic.
const EPS=1e-8,sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],length=a=>Math.hypot(...a);
const solid=e=>!e.collectedBy&&(e.collision==='solid'||(e.collision!=='decoration'&&e.role!=='environment'));
function boxOf(v){return [[0,1,2].map(i=>Math.min(...v.map(p=>p[i]))),[0,1,2].map(i=>Math.max(...v.map(p=>p[i])))];}
function bounds(e){const a=e.rotationY*Math.PI/180,c=Math.cos(a),s=Math.sin(a),[w,h,d]=e.size;if(e.mesh){const G=typeof module!=='undefined'?require('./geometry.js'):root.SGGeometry;return G.worldBounds(e);}const rx=(Math.abs(c)*w+Math.abs(s)*d)/2,rz=(Math.abs(s)*w+Math.abs(c)*d)/2;return [[e.position[0]-rx,e.position[1],e.position[2]-rz],[e.position[0]+rx,e.position[1]+h,e.position[2]+rz]];}
function volume(a,b){const d=a[0].map((v,i)=>Math.min(a[1][i],b[1][i])-Math.max(v,b[0][i]));return d.every(v=>v>EPS)?d.reduce((s,v)=>s*v,1):0;}
function overlap(a,b){return volume(a,b)>0;}
// Swept AABB on pure translations: open intervals allow tangential contact.
function swept(a,b,delta){let enter=0,exit=1;for(let i=0;i<3;i++){const v=delta[i],low=b[0][i]-a[1][i]+EPS,high=b[1][i]-a[0][i]-EPS;if(low>=high)return false;if(Math.abs(v)<EPS){if(!(low<0&&0<high))return false;continue;}const t=low/v,u=high/v;enter=Math.max(enter,Math.min(t,u));exit=Math.min(exit,Math.max(t,u));if(enter>=exit)return false;}return enter<exit&&enter<1&&exit>0;}
function translationBlocked(a,b,delta){const end=a.map(p=>p.map((x,i)=>x+delta[i])),initial=volume(a,b);if(initial>0){ // Existing overlaps may only separate; never tunnel through the obstruction.
 const times=[0,1];for(let i=0;i<3;i++)if(Math.abs(delta[i])>EPS)for(const x of a.map(v=>v[i]))for(const y of b.map(v=>v[i])){const t=(y-x)/delta[i];if(t>0&&t<1)times.push(t);}times.sort((x,y)=>x-y);
 let previous=a[0].map((v,i)=>Math.min(a[1][i],b[1][i])-Math.max(v,b[0][i]));for(const t of times.slice(1)){const d=a[0].map((v,i)=>Math.min(a[1][i]+delta[i]*t,b[1][i])-Math.max(v+delta[i]*t,b[0][i]));if(d.some(x=>x<=EPS))return false;if(d.some((x,i)=>x>previous[i]+EPS))return true;previous=d;}return volume(end,b)>initial+EPS;
 }return swept(a,b,delta);}
function axisArea(poly){let sum=0;for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length];sum+=a[0]*b[1]-a[1]*b[0];}return sum/2;}
function coplanarArea(a,b,n){const axis=n.map(Math.abs).indexOf(Math.max(...n.map(Math.abs))),p=a.map(v=>v.filter((_,i)=>i!==axis)),q=b.map(v=>v.filter((_,i)=>i!==axis)),sign=axisArea(q)>=0?1:-1;let poly=p;
 for(let i=0;i<3&&poly.length;i++){const u=q[i],v=q[(i+1)%3],side=x=>sign*((v[0]-u[0])*(x[1]-u[1])-(v[1]-u[1])*(x[0]-u[0])),out=[];for(let j=0;j<poly.length;j++){const a=poly[j],b=poly[(j+1)%poly.length],sa=side(a),sb=side(b);if(sa>=0)out.push(a);if((sa<0)!==(sb<0)){const t=sa/(sa-sb);out.push(a.map((x,k)=>x+(b[k]-x)*t));}}poly=out;}return Math.abs(axisArea(poly));}
function within(p,t,n){for(let i=0;i<3;i++)if(dot(cross(sub(t[(i+1)%3],t[i]),sub(p,t[i])),n)<-EPS)return false;return true;}
function crosses(a,b){let na=cross(sub(a[1],a[0]),sub(a[2],a[0])),nb=cross(sub(b[1],b[0]),sub(b[2],b[0])),la=length(na),lb=length(nb);if(la<1e-12||lb<1e-12)return true;na=na.map(x=>x/la);nb=nb.map(x=>x/lb);const da=a.map(p=>dot(sub(p,b[0]),nb)),db=b.map(p=>dot(sub(p,a[0]),na));if(da.every(x=>x>EPS)||da.every(x=>x<-EPS)||db.every(x=>x>EPS)||db.every(x=>x<-EPS))return false;
 if(da.every(x=>Math.abs(x)<=EPS)&&db.every(x=>Math.abs(x)<=EPS))return coplanarArea(a,b,na)>1e-10;
 const edge=(p,d,t,n)=>{for(let i=0;i<3;i++){const j=(i+1)%3;if(d[i]*d[j]>=-EPS*EPS)continue;const k=d[i]/(d[i]-d[j]),v=p[i].map((x,l)=>x+(p[j][l]-x)*k);if(within(v,t,n))return true;}return false;};return edge(a,da,b,nb)||edge(b,db,a,na);
}
// Spatial broad phase; shared topology permits adjacent edge/vertex contact.
function sweepIntersections(mesh,vertices=mesh.vertices,limit=1){
 const records=mesh.faces.map((f,i)=>{const v=f.map(j=>vertices[j]);return {i,f,v,b:boxOf(v)};}).sort((a,b)=>a.b[0][0]-b.b[0][0]),hits=[];let active=[];
 for(const r of records){active=active.filter(a=>a.b[1][0]>=r.b[0][0]-EPS);for(const a of active){if([1,2].some(i=>a.b[1][i]<r.b[0][i]-EPS||r.b[1][i]<a.b[0][i]-EPS))continue;if(a.f.filter(i=>r.f.includes(i)).length===3){hits.push([a.i,r.i]);if(hits.length>=limit)return hits;continue;}if(crosses(a.v,r.v)){hits.push([a.i,r.i]);if(hits.length>=limit)return hits;}}active.push(r);}return hits;
}
// G01: refittable BVH. Leaves contain face indices only; bounds are recomputed
// from the supplied vertices on every query, so a changed pose cannot reuse stale boxes.
const treeCache=new WeakMap();
function triangleRecords(mesh,vertices){return mesh.faces.map((f,i)=>{const v=f.map(j=>vertices[j]),a=v[0],b=v[1],c=v[2];const n=cross(sub(b,a),sub(c,a)),l=length(n);return {i,f,v,n:l<1e-12?null:n.map(x=>x/l),b:[[Math.min(a[0],b[0],c[0]),Math.min(a[1],b[1],c[1]),Math.min(a[2],b[2],c[2])],[Math.max(a[0],b[0],c[0]),Math.max(a[1],b[1],c[1]),Math.max(a[2],b[2],c[2])]]};});}
function union(a,b){return [[Math.min(a[0][0],b[0][0]),Math.min(a[0][1],b[0][1]),Math.min(a[0][2],b[0][2])],[Math.max(a[1][0],b[1][0]),Math.max(a[1][1],b[1][1]),Math.max(a[1][2],b[1][2])]];}
function touches(a,b){return a[0][0]<=b[1][0]+EPS&&b[0][0]<=a[1][0]+EPS&&a[0][1]<=b[1][1]+EPS&&b[0][1]<=a[1][1]+EPS&&a[0][2]<=b[1][2]+EPS&&b[0][2]<=a[1][2]+EPS;}
function buildTree(records,ids){if(ids.length<=8)return {ids};let box=records[ids[0]].b;for(let i=1;i<ids.length;i++)box=union(box,records[ids[i]].b);const ext=box[1].map((v,i)=>v-box[0][i]),axis=ext.indexOf(Math.max(...ext));ids.sort((i,j)=>records[i].b[0][axis]+records[i].b[1][axis]-records[j].b[0][axis]-records[j].b[1][axis]||i-j);const mid=ids.length>>1;return {left:buildTree(records,ids.slice(0,mid)),right:buildTree(records,ids.slice(mid))};}
function refit(node,records){if(node.ids){let box=records[node.ids[0]].b;for(let i=1;i<node.ids.length;i++)box=union(box,records[node.ids[i]].b);return {ids:node.ids,b:box};}const left=refit(node.left,records),right=refit(node.right,records);return {left,right,b:union(left.b,right.b)};}
// Reuse each face normal across all narrow-phase candidate tests. Arithmetic
// and tolerances match crosses(); the sweep reference keeps the original predicate.
function recordCrosses(a,b){
 const na=a.n,nb=b.n;if(!na||!nb)return true;
 const distance=(p,o,n)=>(p[0]-o[0])*n[0]+(p[1]-o[1])*n[1]+(p[2]-o[2])*n[2];
 const da=a.v.map(p=>distance(p,b.v[0],nb));
 if(da.every(x=>x>EPS)||da.every(x=>x<-EPS))return false;
 const db=b.v.map(p=>distance(p,a.v[0],na));
 if(db.every(x=>x>EPS)||db.every(x=>x<-EPS))return false;
 if(da.every(x=>Math.abs(x)<=EPS)&&db.every(x=>Math.abs(x)<=EPS))return coplanarArea(a.v,b.v,na)>1e-10;
 const edge=(p,d,t,n)=>{for(let i=0;i<3;i++){const j=(i+1)%3;if(d[i]*d[j]>=-EPS*EPS)continue;const k=d[i]/(d[i]-d[j]),v=p[i].map((x,l)=>x+(p[j][l]-x)*k);if(within(v,t,n))return true;}return false;};
 return edge(a.v,da,b.v,nb)||edge(b.v,db,a.v,na);
}
function intersections(mesh,vertices=mesh.vertices,limit=1,stats){
 if(!mesh.faces.length)return [];
 const records=triangleRecords(mesh,vertices);let cached=treeCache.get(mesh);
 if(!cached||cached.count!==records.length||cached.faces!==mesh.faces){cached={count:records.length,faces:mesh.faces,tree:buildTree(records,records.map(r=>r.i))};treeCache.set(mesh,cached);}
 const tree=refit(cached.tree,records),hits=[];if(stats)Object.assign(stats,{nodes:0,candidates:0,triangles:0});
 function pair(i,j){const a=records[i],b=records[j];if(stats)stats.candidates++;if(!touches(a.b,b.b))return false;if(stats)stats.triangles++;
  if(a.f.every(v=>b.f.includes(v))||recordCrosses(a,b)){hits.push(i<j?[i,j]:[j,i]);return hits.length>=limit;}return false;
 }
 function visit(a,b,same){if(stats)stats.nodes++;if(!touches(a.b,b.b))return false;
  if(same){if(a.ids){for(let i=0;i<a.ids.length;i++)for(let j=i+1;j<a.ids.length;j++)if(pair(a.ids[i],a.ids[j]))return true;return false;}return visit(a.left,a.left,true)||visit(a.left,a.right,false)||visit(a.right,a.right,true);}
  if(a.ids&&b.ids){for(const i of a.ids)for(const j of b.ids)if(pair(i,j))return true;return false;}
  if(a.ids)return visit(a,b.left,false)||visit(a,b.right,false);if(b.ids)return visit(a.left,b,false)||visit(a.right,b,false);
  const extent=n=>n.b[1][0]-n.b[0][0]+n.b[1][1]-n.b[0][1]+n.b[1][2]-n.b[0][2];return extent(a)>=extent(b)?visit(a.left,b,false)||visit(a.right,b,false):visit(a,b.left,false)||visit(a,b.right,false);
 }
 visit(tree,tree,true);return hits;
}
function inspect(mesh,vertices=mesh.vertices){const edges=new Map(),adj=vertices.map(()=>[]);let degenerate=0;for(const f of mesh.faces){const [a,b,c]=f.map(i=>vertices[i]);if(length(cross(sub(b,a),sub(c,a)))<1e-10)degenerate++;for(let i=0;i<3;i++){const a=f[i],b=f[(i+1)%3],key=[Math.min(a,b),Math.max(a,b)].join(':');const e=edges.get(key)||[0,0];e[0]++;e[1]+=a<b?1:-1;edges.set(key,e);adj[a].push(b);adj[b].push(a);}}
 let components=0,seen=new Set();for(let i=0;i<adj.length;i++){if(seen.has(i)||!adj[i].length)continue;components++;const queue=[i];seen.add(i);for(let k=0;k<queue.length;k++)for(const j of adj[queue[k]])if(!seen.has(j)){seen.add(j);queue.push(j);}}
 return {components,degenerate,open:[...edges.values()].filter(e=>e[0]===1).length,nonManifold:[...edges.values()].filter(e=>e[0]>2).length,orientation:[...edges.values()].filter(e=>e[0]===2&&e[1]!==0).length,crossing:intersections(mesh,vertices,1),nested:nestedShells(mesh,vertices)};
}
// Distinct closed shells may be disjoint, but a shell completely inside another is not a
// valid independent solid. Use parity rays only after a cheap component/bounds filter.
function nestedShells(mesh,vertices=mesh.vertices){
 const parent=vertices.map((_,i)=>i),find=i=>{while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;};
 for(const [a,b,c] of mesh.faces){parent[find(b)]=find(a);parent[find(c)]=find(a);}
 const comps=new Map();for(const f of mesh.faces){const k=find(f[0]);if(!comps.has(k))comps.set(k,{faces:[],indices:new Set(),edges:new Map()});const c=comps.get(k);c.faces.push(f);for(let j=0;j<3;j++){const a=f[j],b=f[(j+1)%3],k=[Math.min(a,b),Math.max(a,b)].join(':');c.indices.add(a);c.edges.set(k,(c.edges.get(k)||0)+1);}}
 if(comps.size<2)return false;const groups=[...comps.values()].map(c=>({...c,box:boxOf([...c.indices].map(i=>vertices[i])),closed:[...c.edges.values()].every(n=>n===2)}));
 function inside(point,group){const dir=[1,.3713907,.713219],hits=[];for(const f of group.faces){const [a,b,c]=f.map(i=>vertices[i]),ab=sub(b,a),ac=sub(c,a),h=cross(dir,ac),det=dot(ab,h);if(Math.abs(det)<EPS)continue;const s=sub(point,a),u=dot(s,h)/det,q=cross(s,ab),v=dot(dir,q)/det,t=dot(ac,q)/det;if(u>=-EPS&&v>=-EPS&&u+v<=1+EPS&&t>EPS)hits.push(t);}hits.sort((a,b)=>a-b);return hits.filter((t,i)=>!i||t-hits[i-1]>EPS).length%2===1;}
 for(const a of groups)for(const b of groups){if(a===b||!a.closed||!b.closed||!a.box[0].every((v,i)=>v>b.box[0][i]+EPS&&a.box[1][i]<b.box[1][i]-EPS))continue;if(inside(vertices[a.indices.values().next().value],b))return true;}return false;
}
function validSurface(mesh,vertices=mesh.vertices){return mesh.faces.every(f=>{const [a,b,c]=f.map(i=>vertices[i]);return length(cross(sub(b,a),sub(c,a)))>=1e-10;})&&intersections(mesh,vertices,1).length===0&&!nestedShells(mesh,vertices);}
// Narrow phase for small closed convex meshes and box/ramp primitives.
// Separating axes include face normals and pairwise edge directions.
function convex(e){
 if(e.rig)return null;let m=e.mesh;if(!m){if(!['box','slab','ramp'].includes(e.shape))return null;m=(typeof module!=='undefined'?require('./geometry.js'):root.SGGeometry).build(e.shape);}
 if(m.vertices.length>128||m.faces.length>128)return null;
 const a=e.rotationY*Math.PI/180,c=Math.cos(a),s=Math.sin(a),v=m.vertices.map(q=>{const [x,y,z]=q.map((x,i)=>x*e.size[i]);return [e.position[0]+c*x+s*z,e.position[1]+y,e.position[2]-s*x+c*z];}),normals=[],directions=[],edges=new Map();
 const addAxis=(list,d)=>{const l=length(d);if(l<EPS)return;const u=d.map(x=>x/l);if(!list.some(x=>Math.abs(dot(x,u))>1-1e-8))list.push(u);};
 for(const f of m.faces){const [a,b,c]=f.map(i=>v[i]),n=cross(sub(b,a),sub(c,a)),l=length(n);if(l<EPS)return null;const u=n.map(x=>x/l),d=v.map(x=>dot(sub(x,a),u));if(d.some(x=>x>1e-7)&&d.some(x=>x<-1e-7))return null;addAxis(normals,n);for(let i=0;i<3;i++){const x=f[i],y=f[(i+1)%3],key=[Math.min(x,y),Math.max(x,y)].join(':');edges.set(key,(edges.get(key)||0)+1);addAxis(directions,sub(v[y],v[x]));}}
 if([...edges.values()].some(n=>n!==2))return null;return {v,normals,directions};
}
function convexSweep(a,b,delta=[0,0,0]){
 let enter=0,exit=1;const axes=[...a.normals,...b.normals];for(const x of a.directions)for(const y of b.directions){const n=cross(x,y),l=length(n);if(l>EPS)axes.push(n.map(v=>v/l));}
 for(const axis of axes){const A=a.v.map(p=>dot(p,axis)),B=b.v.map(p=>dot(p,axis)),low=Math.min(...B)-Math.max(...A)+EPS,high=Math.max(...B)-Math.min(...A)-EPS,v=dot(delta,axis);if(low>=high)return false;if(Math.abs(v)<EPS){if(!(low<0&&high>0))return false;}else{enter=Math.max(enter,Math.min(low/v,high/v));exit=Math.min(exit,Math.max(low/v,high/v));if(enter>=exit)return false;}}return enter<exit&&enter<1&&exit>0;
}
function pairVolume(a,b,ab=bounds(a),bb=bounds(b)){const broad=volume(ab,bb);if(!broad)return 0;const x=convex(a),y=convex(b);return x&&y&&!convexSweep(x,y)?0:broad;}
// Bounded swept rotation. A separating axis at an interval midpoint certifies the
// entire interval if its gap exceeds the maximum projected vertex displacement.
// Ambiguous intervals are conservatively rejected, never silently accepted.
function angularSweep(a,b,nextA,nextB=b,options={}){
 const da=(nextA.rotationY-a.rotationY)*Math.PI/180,db=(nextB.rotationY-b.rotationY)*Math.PI/180;
 const pa=options.pivotA||a.position,pb=options.pivotB||b.position,qa=options.nextPivotA||nextA.position,qb=options.nextPivotB||nextB.position,va=sub(qa,pa),vb=sub(qb,pb),relative=sub(va,vb);
 const same=(x,y)=>x===y||JSON.stringify(x)===JSON.stringify(y),unchanged=(x,y)=>x.shape===y.shape&&same(x.size,y.size)&&same(x.mesh,y.mesh)&&same(x.rig?.pose,y.rig?.pose)&&same(x.rig?.fit,y.rig?.fit)&&same(x.rig?.weights,y.rig?.weights);
 if(!unchanged(a,nextA)||!unchanged(b,nextB))return null;
 const A=options.boxA||bounds(a),B=options.boxB||bounds(b);
 const radius=(e,box)=>Math.hypot(Math.max(Math.abs(box[0][0]-e.position[0]),Math.abs(box[1][0]-e.position[0])),Math.max(Math.abs(box[0][2]-e.position[2]),Math.abs(box[1][2]-e.position[2])));
 const ra=radius({position:pa},A),rb=radius({position:pb},B);
 // Y intervals do not change under yaw; exact vertical separation avoids
 // falsely blocking rotation on a supporting floor.
 const ay=[A[0][1],A[1][1]],by=[B[0][1],B[1][1]];
 if(Math.max(ay[1],ay[1]+relative[1])<=by[0]+EPS||Math.min(ay[0],ay[0]+relative[1])>=by[1]-EPS)return false;
 const envelope=(e,box,v,r,angle)=>{if(Math.abs(angle)<EPS)return [box[0].map((x,i)=>Math.min(x,x+v[i])),box[1].map((x,i)=>Math.max(x,x+v[i]))];return [[Math.min(e.position[0],e.position[0]+v[0])-r,Math.min(box[0][1],box[0][1]+v[1]),Math.min(e.position[2],e.position[2]+v[2])-r],[Math.max(e.position[0],e.position[0]+v[0])+r,Math.max(box[1][1],box[1][1]+v[1]),Math.max(e.position[2],e.position[2]+v[2])+r]];};
 if(!overlap(envelope({position:pa},A,va,ra,da),envelope({position:pb},B,vb,rb,db)))return false;
 const ca=convex(a),cb=convex(b);
 if(Math.abs(da)<EPS&&Math.abs(db)<EPS){const initial=pairVolume(a,b,A,B);return ca&&cb&&!initial?convexSweep(ca,cb,relative):translationBlocked(A,B,relative);}
 // Existing penetration cannot be made safe by rotating through other solids.
 if(pairVolume(a,b,A,B)>0)return true;
 const proxy=(e,box)=>({v:Array.from({length:8},(_,i)=>[box[i&1?1:0][0],box[i&2?1:0][1],box[i&4?1:0][2]]),normals:[[1,0,0],[0,1,0],[0,0,1]],directions:[[1,0,0],[0,1,0],[0,0,1]]});
 const x=ca||proxy(a,A),y=cb||proxy(b,B);
 function at(poly,e,v,angle,t){const c=Math.cos(angle*t),s=Math.sin(angle*t),rot=q=>[c*q[0]+s*q[2],q[1],-s*q[0]+c*q[2]];return {v:poly.v.map(p=>rot(sub(p,e.position)).map((n,i)=>n+e.position[i]+v[i]*t)),normals:poly.normals.map(rot),directions:poly.directions.map(rot)};}
 function axes(x,y){const out=[...x.normals,...y.normals];for(const a of x.directions)for(const b of y.directions){const n=cross(a,b),l=length(n);if(l>EPS)out.push(n.map(v=>v/l));}return out;}
 function certified(x,y,half){for(const axis of axes(x,y)){const X=x.v.map(p=>dot(p,axis)),Y=y.v.map(p=>dot(p,axis)),gap=Math.max(Math.min(...Y)-Math.max(...X),Math.min(...X)-Math.max(...Y));const drift=half*(Math.abs(dot(relative,axis))+(ra*Math.abs(da)+rb*Math.abs(db))*Math.hypot(axis[0],axis[2]));if(gap+EPS>=drift)return true;}return false;}
 let budget=256;function interval(lo,hi,depth){if(--budget<0)return true;const t=(lo+hi)/2,X=at(x,{position:pa},va,da,t),Y=at(y,{position:pb},vb,db,t);if(certified(X,Y,(hi-lo)/2))return false;if(convexSweep(X,Y)||depth>=12)return true;return interval(lo,t,depth+1)||interval(t,hi,depth+1);}
 return interval(0,1,0);
}
// Place newly created objects (or rigid assemblies) in a free position rather
// than repeatedly spawning at the origin. Deterministic bounded search.
function place(p,parts,preferred=[0,0,0],gap=.08){
 if(!Array.isArray(parts)||!parts.length||!Array.isArray(preferred)||preferred.length!==3||!preferred.every(Number.isFinite)||!Number.isFinite(gap)||gap<0||gap>1)throw Error('Posicionamento inválido');
 const boxes=parts.map(bounds),es=p.entities.filter(solid),obstacles=es.map(bounds),half=p.area/2;
 const lo=[0,1,2].map(i=>Math.min(...boxes.map(b=>b[0][i]))),hi=[0,1,2].map(i=>Math.max(...boxes.map(b=>b[1][i])));
 if(hi[0]-lo[0]>p.area||hi[2]-lo[2]>p.area)throw Error('Peça maior que o território');
 const step=Math.max(.25,Math.min(2,Math.max(hi[0]-lo[0],hi[2]-lo[2])/2+gap));
 const center=preferred.slice();center[0]=Math.max(-half-lo[0],Math.min(half-hi[0],center[0]));center[2]=Math.max(-half-lo[2],Math.min(half-hi[2],center[2]));
 function tryAt(dx,dz){const delta=[center[0]+dx,center[1],center[2]+dz];if(lo[0]+delta[0]<-half-EPS||hi[0]+delta[0]>half+EPS||lo[2]+delta[2]<-half-EPS||hi[2]+delta[2]>half+EPS)return null;for(const b of boxes){const q=[b[0].map((v,i)=>v+delta[i]-gap/2),b[1].map((v,i)=>v+delta[i]+gap/2)];if(obstacles.some(o=>overlap(q,o)))return null;}return parts.map(e=>({...e,position:e.position.map((v,i)=>v+delta[i])}));}
 let result=tryAt(0,0);if(result)return result;
 for(let ring=1;ring<=Math.min(40,Math.ceil(p.area/step));ring++)for(let x=-ring;x<=ring;x++)for(const z of (Math.abs(x)===ring?Array.from({length:2*ring+1},(_,i)=>i-ring):[-ring,ring])){result=tryAt(x*step,z*step);if(result)return result;}
 throw Error('Nenhuma posição livre encontrada no limite de busca. Libere espaço na cena.');
}
// Scale and translation at fixed yaw: every vertex follows a linear path.
// Certify separation over an interval using its two endpoints on a fixed axis.
function resizeSweep(a,b,nextA,nextB=b){
 const same=(x,y)=>x===y||JSON.stringify(x)===JSON.stringify(y),compatible=(x,y)=>x.shape===y.shape&&same(x.mesh,y.mesh)&&same(x.rig,y.rig);
 if(!compatible(a,nextA)||!compatible(b,nextB))return null;
 const A=bounds(a),B=bounds(b),X=bounds(nextA),Y=bounds(nextB),rotating=a.rotationY!==nextA.rotationY||b.rotationY!==nextB.rotationY;
 if(rotating){
  // Combined yaw and scaling: conservative envelope about the moving centers.
  const envelope=(e,q,u,v)=>{const r=Math.max(...[ [e,u],[q,v] ].map(([o,box])=>Math.hypot(Math.max(Math.abs(box[0][0]-o.position[0]),Math.abs(box[1][0]-o.position[0])),Math.max(Math.abs(box[0][2]-o.position[2]),Math.abs(box[1][2]-o.position[2])))));return [[Math.min(e.position[0],q.position[0])-r,Math.min(u[0][1],v[0][1]),Math.min(e.position[2],q.position[2])-r],[Math.max(e.position[0],q.position[0])+r,Math.max(u[1][1],v[1][1]),Math.max(e.position[2],q.position[2])+r]];};
  return overlap(envelope(a,nextA,A,X),envelope(b,nextB,B,Y));
 }
 const initial=pairVolume(a,b,A,B),final=pairVolume(nextA,nextB,X,Y);
 const lerp=(x,y,t)=>x.map((v,i)=>v+(y[i]-v)*t),at=(e,q,t)=>({...e,position:lerp(e.position,q.position,t),size:lerp(e.size,q.size,t)});
 if(initial>EPS){
  // Legacy intersections may shrink monotonically, not deepen.
  // Permit only centered contractions or stationary geometry (no sideways transit).
  const contained=(old,now)=>now[0].every((v,i)=>v>=old[0][i]-EPS&&now[1][i]<=old[1][i]+EPS);
  return final>initial+EPS||!contained(A,X)||!contained(B,Y);
 }
 if(final>EPS)return true;
 const envelope=(u,v)=>[u[0].map((x,i)=>Math.min(x,v[0][i])),u[1].map((x,i)=>Math.max(x,v[1][i]))];
 if(!overlap(envelope(A,X),envelope(B,Y)))return false;
 const proxy=box=>({v:Array.from({length:8},(_,i)=>[box[i&1?1:0][0],box[i&2?1:0][1],box[i&4?1:0][2]]),normals:[[1,0,0],[0,1,0],[0,0,1]],directions:[[1,0,0],[0,1,0],[0,0,1]]});
 const ca=convex(a),cb=convex(b),cx=convex(nextA),cy=convex(nextB),u=ca&&cx?ca:proxy(A),v=ca&&cx?cx:proxy(X),w=cb&&cy?cb:proxy(B),z=cb&&cy?cy:proxy(Y);
 const verts=(x,y,t)=>x.v.map((p,i)=>lerp(p,y.v[i],t));
 let budget=256;
 function interval(lo,hi,depth){if(--budget<0)return true;const t=(lo+hi)/2,ea=at(a,nextA,t),eb=at(b,nextB,t),m=ca&&cx?convex(ea):proxy(bounds(ea)),n=cb&&cy?convex(eb):proxy(bounds(eb));if(!m||!n)return true;
  const axes=[...m.normals,...n.normals];for(const x of m.directions)for(const y of n.directions){const c=cross(x,y),l=length(c);if(l>EPS)axes.push(c.map(v=>v/l));}
  const left=verts(u,v,lo),right=verts(u,v,hi),bottom=verts(w,z,lo),top=verts(w,z,hi);
  for(const axis of axes){const gap=(x,y)=>Math.min(...y.map(p=>dot(p,axis)))-Math.max(...x.map(p=>dot(p,axis)));if((gap(left,bottom)>=-EPS&&gap(right,top)>=-EPS)||(gap(bottom,left)>=-EPS&&gap(top,right)>=-EPS))return false;}
  if(convexSweep(m,n)||depth>=12)return true;return interval(lo,t,depth+1)||interval(t,hi,depth+1);
 }
 return interval(0,1,0);
}
// Diagnose a closed solid including vertex links and signed volume per shell.
// A manifold edge count alone misses bow-tie vertices and inward shells.
function closedSolid(mesh,vertices=mesh.vertices){
 const info=inspect(mesh,vertices),links=vertices.map(()=>new Map()),facesAt=vertices.map(()=>[]);
 for(const [a,b,c] of mesh.faces)for(const [i,j,k] of [[a,b,c],[b,c,a],[c,a,b]]){const l=links[i];if(!l.has(j))l.set(j,[]);if(!l.has(k))l.set(k,[]);l.get(j).push(k);l.get(k).push(j);facesAt[i].push([a,b,c]);}
 let badVertices=0,unused=0;for(const l of links){if(!l.size){unused++;continue;}const start=l.keys().next().value,seen=new Set([start]),queue=[start];for(let i=0;i<queue.length;i++)for(const j of l.get(queue[i]))if(!seen.has(j)){seen.add(j);queue.push(j);}if(seen.size!==l.size||[...l.values()].some(v=>v.length!==2))badVertices++;}
 const visited=new Set(),volumes=[];for(let i=0;i<vertices.length;i++){if(visited.has(i)||!links[i].size)continue;let q=[i],sum=0;visited.add(i);const ref=vertices[i];for(let j=0;j<q.length;j++){const v=q[j];for(const f of facesAt[v])if(f[0]===v){const [a,b,c]=f.map(k=>sub(vertices[k],ref));sum+=dot(a,cross(b,c))/6;}for(const k of links[v].keys())if(!visited.has(k)){visited.add(k);q.push(k);}}volumes.push(sum);}
 return {...info,badVertices,unused,volumes,valid:!info.open&&!info.nonManifold&&!info.orientation&&!info.degenerate&&!info.crossing.length&&!info.nested&&!badVertices&&!unused&&volumes.length>0&&volumes.every(v=>v>1e-10)};
}
// Repair exact duplicate vertices, repeated faces, unused indices and winding.
// Do not invent missing surfaces or automatically merge intersecting shells.
function repairSolid(mesh){
 const vertices=[],ids=new Map(),map=mesh.vertices.map(v=>{const key=v.join(',');if(!ids.has(key)){ids.set(key,vertices.length);vertices.push(v.slice());}return ids.get(key);}),faces=[],seen=new Set();
 let removed=0;for(const f of mesh.faces){const q=f.map(i=>map[i]),key=q.slice().sort((a,b)=>a-b).join(':');if(new Set(q).size<3||seen.has(key)||length(cross(sub(vertices[q[1]],vertices[q[0]]),sub(vertices[q[2]],vertices[q[0]])))<1e-10){removed++;continue;}seen.add(key);faces.push(q);}
 const edges=new Map();for(let i=0;i<faces.length;i++)for(let j=0;j<3;j++){const a=faces[i][j],b=faces[i][(j+1)%3],k=[Math.min(a,b),Math.max(a,b)].join(':');if(!edges.has(k))edges.set(k,[]);edges.get(k).push([i,a<b?1:-1]);}
 if(!faces.length||[...edges.values()].some(v=>v.length!==2))throw Error('Malha aberta ou não-manifold: reparo exige reconstrução manual das superfícies');
 const adj=faces.map(()=>[]);for(const [[a,d],[b,e]] of edges.values()){adj[a].push([b,d===e]);adj[b].push([a,d===e]);}
 const flips=new Map();let reversed=0;for(let i=0;i<faces.length;i++){if(flips.has(i))continue;const q=[i];flips.set(i,false);for(let j=0;j<q.length;j++)for(const [n,same] of adj[q[j]]){const flip=flips.get(q[j])!==same;if(flips.has(n)){if(flips.get(n)!==flip)throw Error('Superfície não orientável');}else{flips.set(n,flip);q.push(n);}}
 for(const j of q)if(flips.get(j)){[faces[j][1],faces[j][2]]=[faces[j][2],faces[j][1]];reversed++;}
 const ref=vertices[faces[i][0]],volume=q.reduce((sum,j)=>{const [a,b,c]=faces[j].map(k=>sub(vertices[k],ref));return sum+dot(a,cross(b,c))/6;},0);if(volume<0)for(const j of q){[faces[j][1],faces[j][2]]=[faces[j][2],faces[j][1]];reversed++;}}
 const used=new Map(),clean=[];for(const f of faces)for(let j=0;j<3;j++){const i=f[j];if(!used.has(i)){used.set(i,clean.length);clean.push(vertices[i]);}f[j]=used.get(i);}
 const result={vertices:clean,faces},info=closedSolid(result);if(!info.valid)throw Error('Reparo insuficiente: cruzamentos, volume inválido ou vértices não-manifold');return {mesh:result,removedVertices:mesh.vertices.length-clean.length,removedFaces:removed,reversed,info};
}
function audit(p){const issues=[];const es=p.entities.filter(solid),boxes=es.map(bounds);for(let i=0;i<es.length;i++){const e=es[i];if(e.mesh){const H=typeof module!=='undefined'?require('./rig.js'):root.SGRig,info=closedSolid(e.mesh,e.rig?H.deform(e.mesh,e.rig,e.size):e.mesh.vertices);if(!info.valid||e.rig&&info.components!==1)issues.push({id:e.id,type:'mesh',...info});}for(let j=0;j<i;j++)if(pairVolume(e,es[j],boxes[i],boxes[j])>0)issues.push({id:e.id,other:es[j].id,type:'bounds'});}return issues;}
// Check edits atomically; legacy intersections are reported, not silently destroyed.
const geom=e=>JSON.stringify([e.position,e.size,e.rotationY,e.shape,e.mesh,e.rig?.pose,e.rig?.weights,e.rig?.fit,e.collision,e.role]);
class SolidEditError extends Error {
 constructor(code,message,ids){super(message);this.name='SolidEditError';this.code=code;this.ids=ids.slice();}
}
function validateEdit(before,after){
 const old=new Map(before.entities.map(e=>[e.id,e])),changed=new Set(after.entities.filter(e=>!old.has(e.id)||geom(e)!==geom(old.get(e.id))).map(e=>e.id));
 if(!changed.size)return after;const H=typeof module!=='undefined'?require('./rig.js'):root.SGRig;
 const es=after.entities.filter(solid),boxes=new Map(es.map(e=>[e.id,bounds(e)])),previous=new Map();
 function prior(e){if(!e||!solid(e))return null;if(!previous.has(e.id))previous.set(e.id,bounds(e));return previous.get(e.id);}
 for(const e of es){if(!changed.has(e.id))continue;const o=old.get(e.id);
 if(e.mesh&&(!o||!solid(o)||JSON.stringify([e.mesh,e.rig?.pose,e.rig?.weights,e.rig?.fit,e.size])!==JSON.stringify([o.mesh,o.rig?.pose,o.rig?.weights,o.rig?.fit,o.size]))){const v=e.rig?H.deform(e.mesh,e.rig,e.size):e.mesh.vertices;if(!validSurface(e.mesh,v)||e.rig&&!validSurface(e.mesh))throw new SolidEditError('SURFACE_INVALID','Superfícies se atravessam ou são degeneradas: '+e.name,[e.id]);const info=closedSolid(e.mesh,v);if(!info.valid)throw new SolidEditError('TOPOLOGY_INVALID','Malha sólida inválida (aberta, não-manifold, orientação ou volume): '+e.name,[e.id]);if(e.rig&&v.some(q=>q[1]<-1e-7))throw new SolidEditError('POSE_FLOOR','Pose atravessa a base local: '+e.name,[e.id]);}
 const a=boxes.get(e.id),a0=prior(o);
 for(const b of es){if(b===e)continue;const b1=boxes.get(b.id),ob=old.get(b.id),b0=prior(ob),prev=a0&&b0?pairVolume(o,ob,a0,b0):0,now=pairVolume(e,b,a,b1);
 if(now>prev+EPS)throw new SolidEditError('SOLID_OVERLAP','Colisão sólida: '+e.name+' × '+b.name+' (contato permitido; penetração bloqueada)',[e.id,b.id]);
 if(a0&&b0&&o&&ob&&(JSON.stringify(e.size)!==JSON.stringify(o.size)||JSON.stringify(b.size)!==JSON.stringify(ob.size))&&resizeSweep(o,ob,e,b))throw new SolidEditError('SCALE_SWEEP','Redimensionamento bloqueado: '+e.name+' × '+b.name,[e.id,b.id]);
 if(a0&&b0&&o&&ob&&(e.rotationY!==o.rotationY||b.rotationY!==ob.rotationY||e.position.some((v,i)=>Math.abs(v-o.position[i]-(b.position[i]-ob.position[i]))>EPS))&&angularSweep(o,ob,e,b,{boxA:a0,boxB:b0}))throw new SolidEditError('MOTION_SWEEP','Trajetória bloqueada: '+e.name+' × '+b.name,[e.id,b.id]);
 }}
 return after;
}
const api={solid,bounds,volume,overlap,swept,translationBlocked,crosses,intersections,sweepIntersections,nestedShells,inspect,validSurface,convex,convexSweep,pairVolume,angularSweep,resizeSweep,place,closedSolid,repairSolid,audit,validateEdit,SolidEditError};if(typeof module!=='undefined')module.exports=api;else root.SGSolid=api;
})(globalThis);
