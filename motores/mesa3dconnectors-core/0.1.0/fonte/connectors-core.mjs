// Mesa 3D — experimental planar connector geometry. No printer commands.
function connectorCore(){
 const E=1e-5,key=p=>p.map(x=>Math.round(x*1e4)).join(','),cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]),area=p=>p.reduce((s,a,i)=>s+a[0]*p[(i+1)%p.length][1]-a[1]*p[(i+1)%p.length][0],0)/2,fail=m=>{throw Error(m)};
 function sides(input,z){
  if(input.length%9||input.length>1800000)fail('Malha inválida ou acima de 200 mil faces.');
  const ts=[],edges=new Map(),points=new Map();
  for(let i=0;i<input.length;i+=9){const t=[0,3,6].map(j=>Array.from(input.slice(i+j,i+j+3)));if(t.flat().some(x=>!Number.isFinite(x)))fail('Coordenada inválida.');
   const on=t.map(p=>Math.abs(p[2]-z)<E);if(on.every(Boolean))continue;
   for(let j=0;j<3;j++)if(on[j]&&on[(j+1)%3]){const a=t[j],b=t[(j+1)%3];a[2]=b[2]=z;const u=key(a),v=key(b);if(u===v)continue;points.set(u,a);points.set(v,b);const k=[u,v].sort().join('|');if(edges.has(k))edges.delete(k);else edges.set(k,[u,v]);}
   if(new Set(t.map(key)).size===3)ts.push(t);
  }
  const adj=new Map();for(const [a,b] of edges.values())for(const [u,v] of [[a,b],[b,a]]){if(!adj.has(u))adj.set(u,[]);adj.get(u).push(v);}
  if(adj.size<3||adj.size>4096||[...adj.values()].some(a=>a.length!==2))fail('Contorno de corte não fechado ou complexo; tente outra altura.');
  const visited=new Set(),loops=[];
  for(const first of adj.keys()){
   if(visited.has(first))continue;
   let prev=null,k=first,loop=[];
   do{if(visited.has(k))fail('Contorno inválido.');visited.add(k);loop.push(points.get(k));const n=adj.get(k).find(x=>x!==prev);prev=k;k=n;}while(k!==first);
   if(loop.length<3||Math.abs(area(loop))<=E)fail('Contorno sem área.');
   if(area(loop)<0)loop.reverse();loops.push(loop);
  }
  loops.sort((a,b)=>area(b)-area(a));
  if(loops.length>5)fail('Limite experimental de quatro furos internos.');
  const loop=loops[0],holes=loops.slice(1);
  if(holes.length){
   if(adj.size>512)fail('Seção com furo acima de 512 vértices.');
   const strictlyConvex=p=>p.every((v,i)=>{const w=p[(i+1)%p.length],tol=4*E*Math.max(1,Math.hypot(w[0]-v[0],w[1]-v[1]));return p.every(q=>cross(v,w,q)>=-tol);});
   if(holes.length>1&&adj.size>128)fail('Múltiplos furos: limite de 128 vértices nas bordas.');
   if(!strictlyConvex(loop)||!holes.every(strictlyConvex))fail('Furos experimentais exigem contornos externo e internos convexos.');
   if(!holes.every(h=>h.every(q=>loop.every((v,i)=>cross(v,loop[(i+1)%loop.length],q)>E))))fail('Contorno interno deve estar inteiramente dentro do externo, sem tocar a borda.');
   // Convex separating-axis test: touching, overlap and nesting are rejected.
   for(let i=0;i<holes.length;i++)for(let j=i+1;j<holes.length;j++){
    const A=holes[i],B=holes[j],separated=(p,q)=>p.some((v,k)=>q.every(w=>cross(v,p[(k+1)%p.length],w)<-E));
    if(!separated(A,B)&&!separated(B,A))fail('Furos internos sobrepostos, aninhados ou em contato.');
   }
  }
  const convex=!loop.some((p,i)=>{const q=loop[(i+1)%loop.length],v=loop[(i+2)%loop.length];return cross(p,q,v)<-E*Math.max(1,Math.hypot(q[0]-p[0],q[1]-p[1])+Math.hypot(v[0]-q[0],v[1]-q[1]));});
  if(area(loop)<=E)fail('Seção sem área positiva.');
  if(!convex){
   if(loop.length>512)fail('Seção côncava acima de 512 vértices.');
   const on=(p,q,v)=>Math.abs(cross(p,q,v))<=E&&[0,1].every(j=>v[j]>=Math.min(p[j],q[j])-E&&v[j]<=Math.max(p[j],q[j])+E);
   for(let i=0;i<loop.length;i++)for(let j=i+2;j<loop.length;j++){
    if(i===0&&j===loop.length-1)continue;
    const [a,b,c,d]=[loop[i],loop[(i+1)%loop.length],loop[j],loop[(j+1)%loop.length]];
    if(cross(a,b,c)*cross(a,b,d)<0&&cross(c,d,a)*cross(c,d,b)<0||on(a,b,c)||on(a,b,d)||on(c,d,a)||on(c,d,b))fail('Contorno autointersectante.');
   }
  }
  return {ts,loop,convex,holes};
 }
 function audit(ts){
  const ed=new Map();let vol=0;
  for(const t of ts){const [a,b,c]=t,u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]);if(Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])<1e-8)fail('Triângulo degenerado.');
   vol+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6;
   for(let i=0;i<3;i++){const u=key(t[i]),v=key(t[(i+1)%3]);if(u===v)fail('Aresta degenerada.');const k=[u,v].sort().join('|'),r=ed.get(k)||[0,0];r[0]++;r[1]+=u<v?1:-1;ed.set(k,r);}
  }
  if([...ed.values()].some(([n,d])=>n!==2||d!==0)||!(vol>0))fail('Malha resultante não fechada/orientada; nenhuma alteração aplicada.');
  return vol;
 }
 function slide(low,high,z,opts){
  const type=opts.type,axis=opts.axis??'y',gap=Number(opts.gap??.25),wall=Number(opts.wall??1.6);
  if(!['x','y'].includes(axis)||![z,gap,wall].every(Number.isFinite)||gap<.05||gap>1||wall<1)fail('Parâmetros do trilho inválidos.');
  // Rotate around Z so all rails can be built along local Y, preserving orientation.
  const rotate=(v,back=false)=>axis==='y'?v:back?[v[1],-v[0],v[2]]:[-v[1],v[0],v[2]];
  const transform=input=>{if(input.length%9||input.length>1800000)fail('Malha inválida.');const out=new Float64Array(input.length);for(let i=0;i<input.length;i+=3)out.set(rotate([input[i],input[i+1],input[i+2]]),i);return out;};
  const a=sides(transform(low),z),b=sides(transform(high),z),tol=1e-4;
  if(!a.convex||!b.convex||a.holes.length||b.holes.length)fail('Trilho exige seção retangular sólida sem furos.');
  // Refuse anything other than a verified solid rectangular prism. Never replace arbitrary shapes by their bounding box.
  function box(part,lower){
   const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
   for(const t of part.ts)for(const v of t)for(let j=0;j<3;j++){min[j]=Math.min(min[j],v[j]);max[j]=Math.max(max[j],v[j]);}
   const size=max.map((v,j)=>v-min[j]);if(size.some(v=>v<=tol)||Math.abs((lower?max[2]:min[2])-z)>tol)fail('Trilho exige dois prismas retangulares sólidos.');
   const cutface=lower?5:4,areas=Array(6).fill(0);
   for(const t of part.ts){
    let face=-1;for(let j=0;j<3;j++)for(let k=0;k<2;k++)if(t.every(v=>Math.abs(v[j]-(k?max:min)[j])<tol)){if(face!==-1)fail('Face degenerada no prisma.');face=2*j+k;}
    if(face<0||face===cutface)fail('Trilho aceita somente prismas retangulares sem detalhes, furos ou inclinação.');
    const [p,q,r]=t,u=q.map((x,i)=>x-p[i]),v=r.map((x,i)=>x-p[i]),n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],j=face>>1;
    if(n[j]*(face%2?1:-1)<=0)fail('Face invertida ou degenerada no prisma.');areas[face]+=Math.abs(n[j])/2;
   }
   for(let f=0;f<6;f++){if(f===cutface)continue;const j=f>>1,target=size[(j+1)%3]*size[(j+2)%3];if(Math.abs(areas[f]-target)>Math.max(tol,target*1e-5))fail('Superfície do prisma incompleta ou sobreposta.');}
   const mid=[(min[0]+max[0])/2,(min[1]+max[1])/2,z],loop=part.loop;
   if(Math.abs(area(loop)-size[0]*size[1])>Math.max(tol,size[0]*size[1]*1e-5))fail('Seção não retangular.');
   const cap=loop.map((p,i)=>lower?[mid,p,loop[(i+1)%loop.length]]:[mid,loop[(i+1)%loop.length],p]);
   const vol=audit([...part.ts,...cap]),expected=size.reduce((x,y)=>x*y,1);
   if(Math.abs(vol-expected)>Math.max(tol,expected*1e-5))fail('Volume do prisma inconsistente.');
   return {min,max,size};
  }
  const A=box(a,true),B=box(b,false);
  if([0,1].some(j=>Math.abs(A.min[j]-B.min[j])>tol||Math.abs(A.max[j]-B.max[j])>tol))fail('As faces dos prismas não coincidem.');
  const [x0,y0,z0]=A.min,[x1,y1]=A.max,z1=B.max[2],cx=(x0+x1)/2;
  const r=Number(opts.radius||Math.min(8,(A.size[0]/2-wall-gap*2)*.65)),depth=Number(opts.depth||Math.min(6,r*.85,B.size[2]-wall-gap-.01));
  if(![r,depth].every(Number.isFinite)||r<2||depth<2||A.size[2]<wall||depth+gap+wall>=B.size[2]||A.size[1]<2*wall)fail('Dimensões ou espessura insuficientes para o trilho.');
  const neck=r*.65,shoulder=depth*.48,delta=gap*Math.hypot(1,(r-neck)/depth);
  const mp=type==='dovetail_slide'?[[0,neck],[depth,r]]:[[0,neck],[shoulder,neck],[shoulder,r],[depth,r]];
  const fp=type==='dovetail_slide'?[[0,neck+delta],[depth,r+delta],[depth+gap,r+delta]]:[[0,neck+gap],[shoulder-gap,neck+gap],[shoulder-gap,r+gap],[depth+gap,r+gap]];
  const wide=Math.max(...fp.map(p=>p[1])),mouth=fp[0][1];
  if(wide+wall>=A.size[0]/2||neck<wall/2||r-mouth<.2||type==='t_slot_slide'&&shoulder-gap<wall/2)fail('Parede, garganta ou retenção insuficiente; reduza a folga ou ajuste as dimensões.');
  const profile=(p,sign)=>p.map(([h,w])=>[cx+sign*w,z+h]);
  const lower=[[x0,z0],[x1,z0],[x1,z],...profile(mp,1),...profile(mp,-1).reverse(),[x0,z]];
  const upper=[[x0,z],...profile(fp,-1),...profile(fp,1).reverse(),[x1,z],[x1,z1],[x0,z1]];
  function extrude(poly){
   if(area(poly)<=0)fail('Perfil de trilho invertido.');
   const ids=poly.map((_,i)=>i),tri=[],inside=(p,a,b,c)=>cross(a,b,p)>=-1e-9&&cross(b,c,p)>=-1e-9&&cross(c,a,p)>=-1e-9;
   while(ids.length>3){let found=false;for(let i=0;i<ids.length;i++){const u=ids[(i+ids.length-1)%ids.length],v=ids[i],w=ids[(i+1)%ids.length];if(cross(poly[u],poly[v],poly[w])<=1e-8||ids.some(j=>j!==u&&j!==v&&j!==w&&inside(poly[j],poly[u],poly[v],poly[w])))continue;tri.push([u,v,w]);ids.splice(i,1);found=true;break;}if(!found)fail('Triangulação do trilho inviável.');}
   tri.push(ids);
   const front=poly.map(([x,h])=>[x,y0,h]),back=poly.map(([x,h])=>[x,y1,h]),ts=[];
   for(const [i,j,k] of tri)ts.push([front[i],front[j],front[k]],[back[i],back[k],back[j]]);
   for(let i=0;i<poly.length;i++){const j=(i+1)%poly.length;ts.push([front[i],back[i],back[j]],[front[i],back[j],front[j]]);}
   const out=ts.map(t=>t.map(v=>rotate(v,true)));
   const vol=audit(out),expect=area(poly)*(y1-y0);if(Math.abs(vol-expect)>Math.max(tol,expect*1e-5))fail('Volume extrudado inconsistente.');
   return {out,vol};
  }
  const l=extrude(lower),h=extrude(upper),length=y1-y0;
  return {baixo:new Float32Array(l.out.flat(2)),cima:new Float32Array(h.out.flat(2)),radius:r,depth,gap,wall,volumes:[l.vol,h.vol],center:rotate([cx,(y0+y1)/2,z],true),type,snap:null,slide:{axis,length,mouth,wide,retention:r-mouth,maleProfile:mp,femaleProfile:fp},protectionRadius:Math.hypot(length/2,wide+wall,depth+gap+wall)};
 }
 function generate(low,high,z,opts={}){
  const count=Number(opts.count??1),type=opts.type||'round';
  if(![1,2,4].includes(count))fail('Quantidade suportada: 1, 2 ou 4 conectores.');
  const axial=['round','square','hex','taper'],mixed=type==='mixed';
  if(mixed){
   if(count===1||!Array.isArray(opts.profiles)||opts.profiles.length!==count||opts.profiles.some(p=>!p||!axial.includes(p.type)||![p.radius??0,p.depth??0].every(v=>Number.isFinite(v)&&v>=0&&v<=1000)))fail('Configuração mista exige dois ou quatro pinos axiais, com dimensões válidas.');
  }else if(opts.profiles!=null)fail('Perfis individuais exigem o modo misto.');
  if(count>1&&!mixed&&!axial.includes(type))fail('Múltiplos conectores: escolha pino circular, quadrado, hexagonal ou cônico.');
  const manual=opts.offsets!=null;
  if(manual&&(!Array.isArray(opts.offsets)||opts.offsets.length!==count||opts.offsets.some(p=>!Array.isArray(p)||p.length!==2||p.some(x=>!Number.isFinite(x)||Math.abs(x)>1e5))))fail('Informe um deslocamento X/Y finito para cada conector.');
  if(['dovetail_slide','t_slot_slide'].includes(type)){if(manual)fail('O trilho ocupa toda a seção; não aceita deslocamento manual.');return slide(low,high,z,opts);}
  const a=sides(low,z),b=sides(high,z);
  const edgeKeys=p=>new Set(p.map((v,i)=>[key(v),key(p[(i+1)%p.length])].sort().join('|')));
  const matches=(p,q)=>{const k=edgeKeys(p);return q.length===p.length&&[...edgeKeys(q)].every(e=>k.has(e));};
  if(!matches(a.loop,b.loop)||a.holes.length!==b.holes.length||a.holes.some(p=>!b.holes.some(q=>matches(p,q))))fail('Faces de corte não correspondem.');
  const origin=[0,1].map(j=>(Math.min(...a.loop.map(p=>p[j]))+Math.max(...a.loop.map(p=>p[j])))/2);
  const manualCenters=manual?opts.offsets.map(p=>p.map((v,j)=>v+origin[j])):null;
  if(a.holes.length){
   const result=concaveSingle(a,b,z,opts,manualCenters?.[0]??null,count,manualCenters);
   return {...result,origin,manual,holes:a.holes.length};
  }
  if(!a.convex||!b.convex){
   const result=concaveSingle(a,b,z,opts,manualCenters?.[0]??null,count,manualCenters);
   return {...result,origin,manual,concave:true};
  }
  if(count===1){const result=build(a,b,z,opts,manualCenters?.[0]??null);return {...result,origin,manual};}
  const loop=a.loop,m=loop.length,mean=poly=>[0,1].map(j=>poly.reduce((sum,p)=>sum+p[j],0)/poly.length);
  // Partition the original planar cap along existing perimeter vertices. No
  // boundary vertices are added, so the original lateral mesh stays intact.
  const centroid=poly=>{let x=0,y=0,A=0;for(let i=0;i<poly.length;i++){const p=poly[i],q=poly[(i+1)%poly.length],w=p[0]*q[1]-q[0]*p[1];A+=w;x+=(p[0]+q[0])*w;y+=(p[1]+q[1])*w;}return Math.abs(A)>1e-9?[x/(3*A),y/(3*A)]:mean(poly);};
  const center=centroid(loop),mid=[...center,z],angle=p=>Math.atan2(p[1]-center[1],p[0]-center[0]),diff=(x,y)=>Math.abs(Math.atan2(Math.sin(x-y),Math.cos(x-y)));
  const chain=(i,j)=>{const p=[loop[i]];while(i!==j){i=(i+1)%m;p.push(loop[i]);}return p;};
  function space(poly,c=centroid(poly)){return {c,avail:Math.min(...poly.map((p,i)=>{const q=poly[(i+1)%poly.length];return cross(p,q,c)/Math.hypot(q[0]-p[0],q[1]-p[1]);}))};}
  let best=null;
  const gap=Number(opts.gap??.25),wall=Number(opts.wall??1.6);
  if(!Number.isFinite(gap)||!Number.isFinite(wall)||gap<.05||gap>1||wall<1)fail('Folga ou parede inválida.');
  // Reserve the circumscribed female radius, including polygon clearance.
  const requirement=p=>{const n=({round:32,square:4,hex:6,taper:32})[p.type];return Math.max(1,p.radius||1)+gap/Math.cos(Math.PI/n)+wall;};
  for(let step=0;step<16;step++){
   const indices=Array.from({length:count},(_,j)=>{const target=step*Math.PI/16+j*2*Math.PI/count;let k=0;for(let i=1;i<m;i++)if(diff(angle(loop[i]),target)<diff(angle(loop[k]),target))k=i;return k;});
   if(new Set(indices).size!==count)continue;
   indices.sort((x,y)=>x-y);
   const cells=indices.map((i,j)=>{const p=chain(i,indices[(j+1)%count]);return count===4?[...p,mid]:p;});
   if(cells.some(p=>p.length<3||area(p)<=1e-6||p.some((v,i)=>cross(v,p[(i+1)%p.length],p[(i+2)%p.length])<-E)))continue;
   if(Math.abs(cells.reduce((sum,p)=>sum+area(p),0)-area(loop))>1e-5*Math.max(1,area(loop)))continue;
   if(manual||mixed){
    // Match requested profiles to distinct regions; at most 4! assignments.
    const assign=(used,order,spaces)=>{if(order.length===count){const score=Math.min(...spaces.map((x,i)=>x.avail-(mixed?requirement(opts.profiles[i]):0)));if(!best||score>best.score)best={cells:order.map(j=>cells[j]),spaces,score};return;}for(let j=0;j<count;j++)if(!used.has(j)){const p=space(cells[j],manual?manualCenters[order.length]:undefined);if(p.avail<=0||mixed&&p.avail<=requirement(opts.profiles[order.length]))continue;assign(new Set([...used,j]),[...order,j],[...spaces,p]);}};
    assign(new Set(),[],[]);
   }else{const spaces=cells.map(p=>space(p)),score=Math.min(...spaces.map(x=>x.avail));if(!best||score>best.score)best={cells,spaces,score};}
  }
  if(!best)fail(manual?'Posições manuais não cabem em regiões distintas; afaste os pontos ou use distribuição automática.':'Não foi possível dividir esta seção em regiões convexas para os conectores.');
  const radius=mixed?0:Number(opts.radius||Math.min(8,(best.score-wall-gap)*.65)),depth=mixed?0:Number(opts.depth||Math.min(8,radius*1.2));
  const l=[...a.ts],h=[...b.ts],connectors=[];
  for(let i=0;i<count;i++){
   const cell=best.cells[i],c=best.spaces[i].c;
   const individual=mixed?opts.profiles[i]:{type,radius,depth};
   const result=build({...a,loop:cell},{...b,loop:cell},z,{...opts,...individual,radius:individual.radius??0,depth:individual.depth??0},c,true);
   l.push(...result.lowerSurface);h.push(...result.upperSurface);connectors.push({center:result.center,radius:result.radius,depth:result.depth,gap,wall,type:individual.type});
  }
  // Audit the complete solids, including shared cap seams, not disconnected submeshes.
  const volumes=[audit(l),audit(h)];
  return {baixo:new Float32Array(l.flat(2)),cima:new Float32Array(h.flat(2)),radius:mixed?Math.max(...connectors.map(c=>c.radius)):radius,depth:mixed?Math.max(...connectors.map(c=>c.depth)):depth,gap,wall,volumes,center:[...center,z],type,connectors,count,origin,manual,mixed};
 }
 // Bounded planar straight-line graph triangulation for several convex holes.
 // Only original vertices are used; constraints are never split or crossed.
 function multiHoleCells(outer,holes,order){
  const loops=[outer,...holes],vertices=loops.flat(),N=vertices.length,edges=[],neighbors=Array.from({length:N},()=>[]),boundary=new Set();
  const edgeKey=(i,j)=>i<j?i+':'+j:j+':'+i;
  function add(i,j){edges.push([i,j]);neighbors[i].push(j);neighbors[j].push(i);}
  let offset=0;for(const p of loops){for(let i=0;i<p.length;i++){const u=offset+i,v=offset+(i+1)%p.length;add(u,v);boundary.add(edgeKey(u,v));}offset+=p.length;}
  const on=(a,b,p)=>Math.abs(cross(a,b,p))<=E&&[0,1].every(k=>p[k]>=Math.min(a[k],b[k])-E&&p[k]<=Math.max(a[k],b[k])+E);
  const inside=(p,q)=>q.every((v,i)=>cross(v,q[(i+1)%q.length],p)>=-E);
  const intersects=(a,b,c,d)=>cross(a,b,c)*cross(a,b,d)<0&&cross(c,d,a)*cross(c,d,b)<0||on(a,b,c)||on(a,b,d)||on(c,d,a)||on(c,d,b);
  const candidates=[];
  for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){
   if(boundary.has(edgeKey(i,j)))continue;
   const a=vertices[i],b=vertices[j],mid=[(a[0]+b[0])/2,(a[1]+b[1])/2];
   if(!inside(mid,outer)||holes.some(h=>inside(mid,h)))continue;
   if(vertices.some((p,k)=>k!==i&&k!==j&&on(a,b,p)))continue;
   if(edges.some(([u,v])=>u!==i&&u!==j&&v!==i&&v!==j&&intersects(a,b,vertices[u],vertices[v])))continue;
   const dx=b[0]-a[0],dy=b[1]-a[1];candidates.push({i,j,score:dx*dx+dy*dy+(order%2?Math.abs(dx*dy)*.5:0)});
  }
  candidates.sort((a,b)=>a.score-b.score||((order%2)?b.i-a.i:a.i-b.i)||a.j-b.j);
  for(const {i,j} of candidates){if(edges.some(([u,v])=>u!==i&&u!==j&&v!==i&&v!==j&&intersects(vertices[i],vertices[j],vertices[u],vertices[v])))continue;add(i,j);}
  for(let i=0;i<N;i++){const p=vertices[i];neighbors[i].sort((a,b)=>Math.atan2(vertices[a][1]-p[1],vertices[a][0]-p[0])-Math.atan2(vertices[b][1]-p[1],vertices[b][0]-p[0]));}
  const visited=new Set(),cells=[];
  for(const [a,b] of edges)for(const [i,j] of [[a,b],[b,a]]){
   if(visited.has(i+':'+j))continue;
   let u=i,v=j,face=[];
   do{const k=u+':'+v;if(visited.has(k)||face.length>2*N)fail('Grafo planar inválido.');visited.add(k);face.push(vertices[u]);const ns=neighbors[v],next=ns[(ns.indexOf(u)+ns.length-1)%ns.length];u=v;v=next;}while(u!==i||v!==j);
   if(area(face)<=E)continue;
   // The untouched hole interior is a face of the graph, not material.
   const holeFace=holes.some(h=>face.length===h.length&&face.every(p=>h.some(q=>key(p)===key(q))));
   if(holeFace)continue;
   if(face.length!==3||cross(...face)<=E)fail('Triangulação de múltiplos furos incompleta.');
   cells.push(face);
  }
  // Verify boundary incidence and all internal seams before merging cells.
  const counts=new Map();
  for(const t of cells)for(let i=0;i<3;i++){const u=vertices.indexOf(t[i]),v=vertices.indexOf(t[(i+1)%3]),k=edgeKey(u,v),r=counts.get(k)||[0,0];r[0]++;r[1]+=u<v?1:-1;counts.set(k,r);}
  if([...boundary].some(k=>counts.get(k)?.[0]!==1)||[...counts].some(([k,[n,d]])=>boundary.has(k)?n!==1:n!==2||d!==0))fail('Costuras da triangulação de furos inválidas.');
  return cells;
 }
 function concaveSingle(a,b,z,opts,manualCenter,count=1,manualCenters=null){
  const poly=a.loop,mean=p=>[0,1].map(j=>p.reduce((sum,v)=>sum+v[j],0)/p.length);
  function partition(start){
   const ids=poly.map((_,i)=>(i+start)%poly.length),cells=[];
   if(a.holes.length>1){cells.push(...multiHoleCells(poly,a.holes,start));}
   else if(a.holes.length){
    // Triangulate the annulus without introducing or dropping boundary vertices.
    const A=ids.map(i=>poly[i]),H=a.holes[0],c=mean(H),theta=p=>Math.atan2(p[1]-c[1],p[0]-c[0]),delta=(x,y)=>Math.abs(Math.atan2(Math.sin(x-y),Math.cos(x-y)));
    const m=A.length,N=H.length,w=N+1,P=new Uint8Array((m+1)*w);
    let startHole=0;for(let k=1;k<N;k++)if(delta(theta(H[k]),theta(A[0]))<delta(theta(H[startHole]),theta(A[0])))startHole=k;
    const B=H.slice(startHole).concat(H.slice(0,startHole));P[0]=3;
    for(let i=0;i<=m;i++)for(let j=0;j<=N;j++){if(!P[i*w+j])continue;const o=A[i%m],h=B[j%N];
     if(i<m&&cross(o,A[(i+1)%m],h)>1e-8&&!P[(i+1)*w+j])P[(i+1)*w+j]=1;
     if(j<N&&cross(o,B[(j+1)%N],h)>1e-8&&!P[i*w+j+1])P[i*w+j+1]=2;
    }
    if(!P[m*w+N])fail('Triangulação anular inviável.');
    let i=m,j=N;while(i||j){const k=P[i*w+j];if(k===1){cells.push([A[(i-1)%m],A[i%m],B[j%N]]);i--;}else if(k===2){cells.push([A[i%m],B[j%N],B[(j-1)%N]]);j--;}else fail('Triangulação anular incompleta.');}
   }else{
   while(ids.length>3){
    let found=false;
    for(let i=0;i<ids.length;i++){
     const ia=ids[(i+ids.length-1)%ids.length],ib=ids[i],ic=ids[(i+1)%ids.length],A=poly[ia],B=poly[ib],C=poly[ic];
     if(cross(A,B,C)<=E||ids.some(j=>j!==ia&&j!==ib&&j!==ic&&cross(A,B,poly[j])>=-E&&cross(B,C,poly[j])>=-E&&cross(C,A,poly[j])>=-E))continue;
     cells.push([A,B,C]);ids.splice(i,1);found=true;break;
    }
    if(!found)fail('Triangulação côncava inviável.');
   }
   const last=ids.map(i=>poly[i]);if(cross(...last)<=E)fail('Triângulo final degenerado.');cells.push(last);
   }
   const target=area(poly)-a.holes.reduce((sum,h)=>sum+area(h),0);
   if(Math.abs(cells.reduce((sum,t)=>sum+area(t),0)-target)>1e-5*Math.max(1,target))fail('Área da triangulação incompatível.');
   function merge(A,B){
    for(let i=0;i<A.length;i++)for(let j=0;j<B.length;j++){
     if(key(A[i])!==key(B[(j+1)%B.length])||key(A[(i+1)%A.length])!==key(B[j]))continue;
     const p=Array.from({length:A.length},(_,k)=>A[(i+1+k)%A.length]).concat(Array.from({length:B.length-2},(_,k)=>B[(j+2+k)%B.length]));
     if(new Set(p.map(key)).size!==p.length||p.some((v,k)=>cross(v,p[(k+1)%p.length],p[(k+2)%p.length])<-E))continue;
     if(Math.abs(area(p)-area(A)-area(B))<=1e-5*Math.max(1,area(p)))return p;
    }return null;
   }
   if(cells.length<=128){let changed=true;while(changed){changed=false;outer:for(let i=0;i<cells.length;i++)for(let j=i+1;j<cells.length;j++){const p=merge(cells[i],cells[j]);if(p){cells[i]=p;cells.splice(j,1);changed=true;break outer;}}}}
   return cells;
  }
  const candidates=[],tries=a.holes.length>1?2:poly.length+a.holes.reduce((n,h)=>n+h.length,0)<=130?Math.min(8,poly.length):1;
  // Distinct convex cells guarantee disjoint lateral envelopes for each connector.
  // A bounded matching search avoids unbounded backtracking on dense sections.
  if(count>1){
   const mixed=opts.type==='mixed',gap=Number(opts.gap??.25),wall=Number(opts.wall??1.6);
   if(!Number.isFinite(gap)||!Number.isFinite(wall)||gap<.05||gap>1||wall<1)fail('Folga ou parede inválida.');
   const profiles=mixed?opts.profiles:Array.from({length:count},()=>({type:opts.type||'round',radius:opts.radius??0,depth:opts.depth??0}));
   const required=(p,r)=>r+gap/Math.cos(Math.PI/({round:32,square:4,hex:6,taper:32})[p.type])+wall;
   const margin=(cell,c)=>Math.min(...cell.map((p,k)=>{const q=cell[(k+1)%cell.length];return cross(p,q,c)/Math.hypot(q[0]-p[0],q[1]-p[1]);}));
   const choices=[];
   for(let t=0;t<tries;t++){
    let cells;try{cells=partition(a.holes.length>1?t:Math.floor(t*poly.length/tries));}catch(e){continue;}
    if(cells.length<count)continue;
    const lists=profiles.map((p,i)=>cells.flatMap((cell,j)=>{
     const c=manualCenters?manualCenters[i]:mean(cell),avail=margin(cell,c),r=p.radius||Math.min(8,(avail-wall-gap)*.65);
     return r>=1&&avail>required(p,r)?[{j,c,avail,r}]:[];
    }).sort((x,y)=>y.avail-required(p,y.r)-(x.avail-required(p,x.r))).slice(0,32));
    if(lists.some(l=>!l.length))continue;
    // Uniform automatic dimensions use the minimum selected radius, as in the convex mode.
    const order=lists.map((_,i)=>i).sort((i,j)=>lists[i].length-lists[j].length),selected=Array(count),used=new Set();let budget=4096,solutions=0;
    function search(k){
     if(--budget<0||solutions>=32)return;
     if(k===count){const score=Math.min(...selected.map((v,i)=>v.avail-required(profiles[i],v.r)));choices.push({cells,selected:selected.slice(),score});solutions++;return;}
     const i=order[k];for(const v of lists[i]){if(used.has(v.j))continue;used.add(v.j);selected[i]=v;search(k+1);used.delete(v.j);if(budget<0||solutions>=32)break;}
    }
    search(0);
   }
   choices.sort((x,y)=>y.score-x.score);
   let lastError=null;
   for(const choice of choices.slice(0,64)){
    try{
     const radius=Math.min(...choice.selected.map(v=>v.r)),depth=Number(opts.depth||Math.min(8,radius*1.2)),l=[...a.ts],h=[...b.ts],connectors=[],used=new Set();
     for(const [i,v] of choice.selected.entries()){
      const p=profiles[i],cell=choice.cells[v.j],r=mixed?v.r:radius,d=mixed?(p.depth||Math.min(8,r*1.2)):depth;
      const result=build({...a,loop:cell},{...b,loop:cell},z,{...opts,type:p.type,radius:r,depth:d},v.c,true);
      l.push(...result.lowerSurface);h.push(...result.upperSurface);used.add(v.j);
      connectors.push({center:result.center,radius:result.radius,depth:result.depth,gap,wall,type:p.type});
     }
     for(const [i,cell] of choice.cells.entries())if(!used.has(i)){const p=[...mean(cell),z];for(let k=0;k<cell.length;k++){const A=cell[k],B=cell[(k+1)%cell.length];l.push([p,A,B]);h.push([p,B,A]);}}
     const volumes=[audit(l),audit(h)];
     return {baixo:new Float32Array(l.flat(2)),cima:new Float32Array(h.flat(2)),radius:Math.max(...connectors.map(c=>c.radius)),depth:Math.max(...connectors.map(c=>c.depth)),gap,wall,volumes,center:[...mean(poly),z],type:opts.type||'round',connectors,count,mixed,regions:choice.cells.length};
    }catch(e){lastError=e;}
   }
   fail('Seção complexa: não foi encontrada uma distribuição segura para todos os conectores. '+(lastError?.message??'Afaste os pontos ou reduza a quantidade/dimensões.'));
  }
  for(let t=0;t<tries;t++){
   let cells;try{cells=partition(a.holes.length>1?t:Math.floor(t*poly.length/tries));}catch(e){if(t===tries-1&&!candidates.length)throw e;continue;}
   for(const [i,cell] of cells.entries()){
    const points=manualCenter?[manualCenter]:[mean(cell)];
    if(!manualCenter&&cell.length===3){const w=cell.map((_,k)=>Math.hypot(...cell[(k+1)%3].slice(0,2).map((v,j)=>v-cell[(k+2)%3][j]))),sum=w.reduce((a,b)=>a+b,0);points.push([0,1].map(j=>cell.reduce((a,p,k)=>a+p[j]*w[k],0)/sum));}
    for(const c of points){const avail=Math.min(...cell.map((p,k)=>{const q=cell[(k+1)%cell.length];return cross(p,q,c)/Math.hypot(q[0]-p[0],q[1]-p[1]);}));if(avail>0)candidates.push({cells,i,c,avail});}
   }
  }
  candidates.sort((a,b)=>b.avail-a.avail);
  let chosen=null,lastError=null;
  for(const cand of candidates.slice(0,32)){try{const cell=cand.cells[cand.i],result=build({...a,loop:cell},{...b,loop:cell},z,opts,cand.c,true);chosen={...cand,result};break;}catch(e){lastError=e;}}
  if(!chosen)fail('Seção complexa: nenhuma região segura. '+(lastError?.message??'Mova o ponto ou reduza as dimensões.'));
  const l=[...a.ts,...chosen.result.lowerSurface],h=[...b.ts,...chosen.result.upperSurface];
  for(const [i,cell] of chosen.cells.entries())if(i!==chosen.i){const p=[...mean(cell),z];for(let k=0;k<cell.length;k++){const A=cell[k],B=cell[(k+1)%cell.length];l.push([p,A,B]);h.push([p,B,A]);}}
  const volumes=[audit(l),audit(h)],{lowerSurface,upperSurface,...result}=chosen.result;
  return {...result,baixo:new Float32Array(l.flat(2)),cima:new Float32Array(h.flat(2)),volumes,regions:chosen.cells.length};
 }
 function build(a,b,z,opts,cellCenter=null,surfacesOnly=false){
  const c=cellCenter||[0,1].map(j=>a.loop.reduce((s,p)=>s+p[j],0)/a.loop.length);
  const avail=Math.min(...a.loop.map((p,i)=>{const q=a.loop[(i+1)%a.loop.length];return cross(p,q,c)/Math.hypot(q[0]-p[0],q[1]-p[1]);}));
  const gap=+(opts.gap??.25),wall=+(opts.wall??1.6),r=+(opts.radius||Math.min(8,(avail-wall-gap)*.65)),depth=+(opts.depth||Math.min(8,r*1.2));
  if(![gap,wall,r,depth,z].every(Number.isFinite)||gap<.05||gap>1||wall<1||r<1||depth<1||r+gap+wall>=avail)fail('Dimensão ou folga incompatível; reduza o conector ou escolha outro corte.');
  const type=opts.type||'round',snap=type==='snap_release'||type==='snap_retained',thread=type==='thread',bayonet=type==='bayonet',barb=type==='snap_oneway';
  const n=({round:32,square:4,hex:6,taper:32,snap_release:48,snap_retained:48,thread:64,bayonet:64,snap_oneway:48})[type];if(!n)fail('Modelo não suportado.');
  const femaleR=r+gap/Math.cos(Math.PI/n);if(femaleR+wall>=avail)fail('Parede lateral insuficiente.');
  function guard(side,lo,hi,R){
   const min=[c[0]-R,c[1]-R,lo],max=[c[0]+R,c[1]+R,hi];
   // Clip each candidate triangle against the six expanded box planes.
   // AABB overlap alone is not an intersection, especially after rotating the mesh.
   for(const t of side.ts){
    if(![0,1,2].every(j=>Math.min(...t.map(p=>p[j]))<=max[j]+E&&Math.max(...t.map(p=>p[j]))>=min[j]-E))continue;
    let poly=t;
    for(let j=0;j<3&&poly.length;j++)for(const sign of [1,-1]){
     const bound=sign===1?min[j]-E:max[j]+E,next=[];
     for(let i=0;i<poly.length;i++){
      const a=poly[i],b=poly[(i+1)%poly.length],x=sign*(a[j]-bound),y=sign*(b[j]-bound);
      if(x>=0)next.push(a);
      if((x>=0)!==(y>=0))next.push(a.map((v,k)=>v+(b[k]-v)*x/(x-y)));
     }poly=next;
    }
    if(poly.length)fail('Espessura insuficiente ou geometria próxima; reduza tamanho/profundidade.');
   }
  }
  guard(a,z-wall,z,r+wall);guard(b,z,z+depth+gap+wall,femaleR+wall);
  const ring=(rad,h)=>Array.from({length:n},(_,i)=>{let t=2*Math.PI*i/n;return[c[0]+rad*Math.cos(t),c[1]+rad*Math.sin(t),h]});
  // Annular snap prototypes: intentional insertion interference, clearance when seated.
  // The nominal expansion screen is NOT a material-specific strain limit or simulation.
  const clearance=gap/Math.cos(Math.PI/n);
  let mp=[[0,r],[depth,type==='taper'?r*.8:r]],fp=[[0,femaleR],[depth+gap,type==='taper'?r*.8+clearance:femaleR]],snapInfo=null;
  if(snap){
   const interference=+(opts.interference??.1),axial=Math.min(gap,depth*.05),neck=r-interference-clearance,throat=r-interference;
   if(!Number.isFinite(interference)||interference<.05||interference>.5||depth<5||neck<1.5||interference/throat>.03)fail('Clique: interferência ou dimensões fora do limite geométrico experimental (3% de expansão radial nominal).');
   const shoulder=depth*(type==='snap_retained'?.46:.30),crest=depth*.50,crestEnd=depth*.62,leadEnd=depth*.88;
   mp=[[0,neck],[shoulder,neck],[crest,r],[crestEnd,r],[leadEnd,neck],[depth,neck*.9]];
   fp=[[0,throat],[shoulder-axial,throat],[crest-axial,femaleR],[crestEnd+axial,femaleR],[leadEnd+axial,throat],[depth+gap,throat]];
   snapInfo={interference,neck,throat,axial,nominalExpansion:interference/throat,releaseShoulder:Math.atan2(r-neck,crest-shoulder)*180/Math.PI};
   const interp=(p,h)=>{let i=1;while(i<p.length-1&&p[i][0]<h)i++;const [a,b]=[p[i-1],p[i]];return a[1]+(b[1]-a[1])*(h-a[0])/(b[0]-a[0]);};
   for(const h of [...mp,...fp].map(p=>p[0]).filter(h=>h<=depth))if(interp(fp,h)-interp(mp,h)<clearance-1e-7)fail('Clique: folga interna inconsistente.');
  }
  if(barb){
   // One-way annular barb: a perpendicular extraction shoulder, tapered insertion tip.
   // No release ramp; material flexibility and destructive removal are not certified.
   const interference=Number(opts.interference??.15),throat=r-interference,neck=throat-clearance;
   const shoulder=depth*.48,crestEnd=depth*.64,axial=gap,tip=neck*.85;
   if(!Number.isFinite(interference)||interference<.05||interference>.5||depth<6||neck<1.8||interference/throat>.03||shoulder-axial<wall||r-neck<.15)fail('Trava unidirecional: geometria, interferência ou espessura incompatível.');
   mp=[[0,neck],[shoulder,neck],[shoulder,r],[crestEnd,r],[depth,tip]];
   fp=[[0,throat],[shoulder-axial,throat],[shoulder-axial,femaleR],[depth+gap,femaleR]];
   // The seated male shoulder lies strictly beyond the female retaining lip.
   if(throat-neck<clearance-1e-8||femaleR-r<clearance-1e-8||shoulder-axial>=shoulder)fail('Trava unidirecional: folga interna inconsistente.');
   snapInfo={interference,neck,throat,axial,nominalExpansion:interference/throat,releaseShoulder:90,oneWay:true,retention:r-throat};
  }
  let maleRings=mp.map(([h,rad])=>ring(rad,z+h)),femaleRings=fp.map(([h,rad])=>ring(rad,z+h)),threadInfo=null,bayonetInfo=null;
  if(thread){
   // One-start right-hand coarse helical profile. Both solids use the same phase.
   // Clearance is a conservative radial allowance, not an ISO thread tolerance.
   const pitch=Number(opts.pitch??Math.max(2,Math.min(4,r*.5))),tooth=Math.min(pitch*.22,r*.20);
   if(!Number.isFinite(pitch)||pitch<1.5||pitch>6||depth<pitch*1.5||r-tooth<1.5||gap>=tooth*.85)fail('Rosca: ajuste passo, diâmetro, folga e profundidade (mínimo 1,5 voltas úteis de comprimento).');
   const steps=Math.ceil(depth/pitch*32);if(steps>1024)fail('Rosca acima do limite de tesselação.');
   const angularError=tooth*4/n,axialError=tooth*4*(depth/steps)/pitch,allow=gap+angularError+axialError;
   if(r+allow+wall>=avail)fail('Rosca: parede lateral insuficiente com compensação de tesselação.');
   guard(b,z,z+depth+gap+wall,r+allow+wall);
   const wave=(h,i)=>{const phase=((h/pitch-i/n)%1+1)%1;return 1-Math.abs(2*phase-1);};
   const rr=(h,i,female)=>{
    const full=r-tooth+tooth*wave(h,i);
    if(female)return full+allow;
    // Chamfer the entering tip; do not increase the radius above the conjugate profile.
    const fade=Math.max(0,Math.min(1,(depth-h)/(pitch*.45)));
    return r-tooth+tooth*wave(h,i)*fade;
   };
   const rows=female=>Array.from({length:steps+1},(_,j)=>{const h=depth*j/steps;return Array.from({length:n},(_,i)=>{const t=2*Math.PI*i/n,rad=rr(h,i,female);return[c[0]+rad*Math.cos(t),c[1]+rad*Math.sin(t),z+h];});});
   maleRings=rows(false);femaleRings=rows(true);
   femaleRings.push(femaleRings.at(-1).map(p=>[p[0],p[1],z+depth+gap]));
   threadInfo={pitch,tooth,turns:depth/pitch,radialAllowance:allow,hand:'right',steps};
  }
  if(bayonet){
   // Two opposing lugs; two entrance slots offset by a quarter turn from seated orientation.
   // Continuous annular chamber allows rotation but does not provide a stop or detent.
   const neck=r*.68,allow=gap+2*r*(1-Math.cos(Math.PI/n)),lip=depth*.27,ramp=depth*.38,lugStart=depth*.50,lugEnd=depth*.80,tip=depth*.92;
   if(depth<6||neck<1.8||lip<wall||r-neck-allow<.6||r+allow+wall>=avail)fail('Baioneta: diâmetro, profundidade, garganta ou parede insuficiente.');
   guard(b,z,z+depth+gap+wall,r+allow+wall);
   const dist=(i,phase)=>{const k=((i-phase)%(n/2)+n/2)%(n/2);return Math.min(k,n/2-k);};
   const shape=(i,phase,flat,fade)=>Math.max(0,Math.min(1,(flat+fade-dist(i,phase))/fade));
   const male=(h,f)=>Array.from({length:n},(_,i)=>{const t=2*Math.PI*i/n,rad=neck+(r-neck)*f*shape(i,0,3,2);return[c[0]+rad*Math.cos(t),c[1]+rad*Math.sin(t),z+h];});
   const female=(h,f)=>Array.from({length:n},(_,i)=>{const t=2*Math.PI*i/n,slot=shape(i,n/4,5,2),rad=neck+allow+(r-neck)*Math.max(slot,f);return[c[0]+rad*Math.cos(t),c[1]+rad*Math.sin(t),z+h];});
   const mrows=[[0,0],[lugStart,0],[lugStart+depth*.07,1],[lugEnd,1],[tip,0],[depth,0]],frows=[[0,0],[lip,0],[ramp,1],[depth+gap,1]];
   maleRings=mrows.map(([h,f])=>male(h,f));femaleRings=frows.map(([h,f])=>female(h,f));
   // Radial sample checks: slot alignment, seated chamber, and transverse retention.
   // These do not certify whole-solid collision along the assembly path.
   for(let i=0;i<n;i++){
    if(shape(i,0,3,2)>shape(i+n/4,n/4,5,2)+1e-9)fail('Baioneta: janela de inserção insuficiente.');
   }
   bayonetInfo={turnDegrees:90,lugs:2,neck,radialAllowance:allow,lip,ramp,lugStart,lugEnd,retention:r-neck-allow,maleRows:mrows,femaleRows:frows,stop:false};
  }
  function annulus(outer,inner,reverse){
   // Find an oriented triangulation of the annulus via a bounded dynamic program.
   const A=outer,m=A.length,N=inner.length,theta=p=>Math.atan2(p[1]-c[1],p[0]-c[0]),delta=(x,y)=>Math.abs(Math.atan2(Math.sin(x-y),Math.cos(x-y)));
   let start=0;for(let k=1;k<N;k++)if(delta(theta(inner[k]),theta(A[0]))<delta(theta(inner[start]),theta(A[0])))start=k;
   const B=inner.slice(start).concat(inner.slice(0,start)),w=N+1,P=new Uint8Array((m+1)*w);P[0]=3;
   for(let i=0;i<=m;i++)for(let j=0;j<=N;j++){if(!P[i*w+j])continue;const o=A[i%m],h=B[j%N];
    if(i<m&&cross(o,A[(i+1)%m],h)>1e-8&&!P[(i+1)*w+j])P[(i+1)*w+j]=1;
    if(j<N&&cross(o,B[(j+1)%N],h)>1e-8&&!P[i*w+j+1])P[i*w+j+1]=2;
   }
   if(!P[m*w+N])fail('Triangulação do encaixe inviável nesta seção.');
   let i=m,j=N,out=[];while(i||j){const k=P[i*w+j];let t;if(k===1){t=[A[(i-1)%m],A[i%m],B[j%N]];i--;}else if(k===2){t=[A[i%m],B[j%N],B[(j-1)%N]];j--;}else fail('Triangulação incompleta.');out.push(reverse?[t[0],t[2],t[1]]:t);}
   const sum=out.reduce((s,t)=>s+cross(...t)/2*(reverse?-1:1),0);if(Math.abs(sum-(area(outer)-area(inner)))>1e-5*Math.max(1,area(outer)))fail('Área da tampa inconsistente.');return out;
  }
  function loft(p,q,rev){const ts=[];for(let i=0;i<n;i++){const j=(i+1)%n;for(const t of [[p[i],p[j],q[j]],[p[i],q[j],q[i]]])ts.push(rev?[t[0],t[2],t[1]]:t);}return ts;}
  function cap(p,rev){const mid=[...c,p[0][2]];return p.map((v,i)=>rev?[mid,p[(i+1)%n],v]:[mid,v,p[(i+1)%n]]);}
  const shell=(rings,reverse)=>rings.slice(1).flatMap((q,i)=>loft(rings[i],q,reverse));
  const lowerSurface=[...annulus(a.loop,maleRings[0],false),...shell(maleRings,false),...cap(maleRings.at(-1),false)],upperSurface=[...annulus(b.loop,femaleRings[0],true),...shell(femaleRings,true),...cap(femaleRings.at(-1),true)];
  if(surfacesOnly)return {lowerSurface,upperSurface,center:[...c,z],radius:r,depth,gap,wall,type,snap:snapInfo,thread:threadInfo,bayonet:bayonetInfo,maleProfile:thread||bayonet?null:mp,femaleProfile:thread||bayonet?null:fp,...(thread||bayonet?{protectionRadius:Math.hypot(r+(threadInfo||bayonetInfo).radialAllowance+wall,depth+gap+wall)}:{})};
  const l=[...a.ts,...lowerSurface],h=[...b.ts,...upperSurface];
  const volumes=[audit(l),audit(h)];
  return {baixo:new Float32Array(l.flat(2)),cima:new Float32Array(h.flat(2)),radius:r,depth,gap,wall,volumes,center:[...c,z],type,snap:snapInfo,thread:threadInfo,bayonet:bayonetInfo,maleProfile:thread||bayonet?null:mp,femaleProfile:thread||bayonet?null:fp,...(thread||bayonet?{protectionRadius:Math.hypot(r+(threadInfo||bayonetInfo).radialAllowance+wall,depth+gap+wall)}:{})};
 }
 // Pair two independent closed meshes at their horizontal extreme faces.
 // Return geometry in a shared reference frame, without changing the originals.
 function existingPair(low,high,opts={}){
  function inspect(buf,top){
   if(!buf.length||buf.length%9||buf.length>1800000)fail('Peça inválida ou acima de 200 mil faces.');
   let min=Infinity,max=-Infinity;const ts=[];
   for(let i=0;i<buf.length;i+=9){
    const t=[0,3,6].map(j=>Array.from(buf.slice(i+j,i+j+3)));
    for(const p of t){if(p.some(v=>!Number.isFinite(v)))fail('Coordenada inválida.');min=Math.min(min,p[2]);max=Math.max(max,p[2]);}
    ts.push(t);
   }
   if(max-min<.1)fail('Peça sem espessura suficiente.');
   audit(ts);
   const z=top?max:min,part=sides(buf,z);
   let faceArea=0;
   for(const t of ts)if(t.every(p=>Math.abs(p[2]-z)<E)){
    const a=cross(...t)/2;if(top?a<=0:a>=0)fail('Face de encontro invertida ou degenerada.');faceArea+=Math.abs(a);
   }
   const expected=area(part.loop)-part.holes.reduce((sum,h)=>sum+area(h),0);
   if(Math.abs(faceArea-expected)>1e-5*Math.max(1,expected))fail('Face de encontro deve ser plana e corresponder aos contornos.');
   const center=[0,1].map(j=>(Math.min(...part.loop.map(p=>p[j]))+Math.max(...part.loop.map(p=>p[j])))/2);
   return {z,center};
  }
  const a=inspect(low,true),b=inspect(high,false);
  const shift=[a.center[0]-b.center[0],a.center[1]-b.center[1],a.z-b.z];
  const aligned=new Float64Array(high.length);for(let i=0;i<high.length;i++)aligned[i]=high[i]+shift[i%3];
  const result=generate(low,aligned,a.z,opts);
  return {...result,shift,plane:a.z,existing:true};
 }
 // Inspect corresponding extreme faces without generating or changing connector geometry.
 function matchFaces(low,high){
  let za=-Infinity,zb=Infinity;for(let i=2;i<low.length;i+=3)za=Math.max(za,low[i]);for(let i=2;i<high.length;i+=3)zb=Math.min(zb,high[i]);
  const a=sides(low,za),b=sides(high,zb);
  const center=p=>[0,1].map(j=>(Math.min(...p.map(v=>v[j]))+Math.max(...p.map(v=>v[j])))/2);
  const ca=center(a.loop),cb=center(b.loop),shift=[ca[0]-cb[0],ca[1]-cb[1],za-zb];
  const edges=(p,d)=>new Set(p.map((v,i)=>[key(v.map((x,j)=>x+d[j])),key(p[(i+1)%p.length].map((x,j)=>x+d[j]))].sort().join('|')));
  const same=(p,q)=>{const A=edges(p,[0,0,0]),B=edges(q,shift);return A.size===B.size&&[...A].every(k=>B.has(k));};
  if(!same(a.loop,b.loop)||a.holes.length!==b.holes.length||a.holes.some(p=>!b.holes.some(q=>same(p,q))))fail('Faces extremas não correspondem.');
  const surfaceArea=part=>area(part.loop)-part.holes.reduce((s,h)=>s+area(h),0);
  const check=(buf,z,sign,part)=>{let sum=0;for(let i=0;i<buf.length;i+=9){const t=[0,3,6].map(j=>Array.from(buf.slice(i+j,i+j+3)));if(t.every(p=>Math.abs(p[2]-z)<E)){const ar=cross(...t)/2*sign;if(ar<=0)fail('Face invertida.');sum+=ar;}}const target=surfaceArea(part);if(Math.abs(sum-target)>1e-5*Math.max(1,target))fail('Face extrema incompleta.');return target;};
  const ar=check(low,za,1,a);check(high,zb,-1,b);
  return {area:ar,holes:a.holes.length,shift};
 }
 function sectionOutline(input,z){
  const {loop,convex,holes}=sides(input,z);
  const origin=[0,1].map(j=>(Math.min(...loop.map(p=>p[j]))+Math.max(...loop.map(p=>p[j])))/2);
  const relative=p=>p.map(v=>v.slice(0,2).map((x,j)=>x-origin[j]));
  return {origin,convex,points:relative(loop),holes:holes.map(relative)};
 }
 return {generate,audit,existingPair,sectionOutline,matchFaces};
}
export const {generate:generateConnectors,audit:auditConnectorMesh,existingPair:connectExistingParts,sectionOutline:connectorSectionOutline,matchFaces:matchConnectorFaces}=connectorCore();
