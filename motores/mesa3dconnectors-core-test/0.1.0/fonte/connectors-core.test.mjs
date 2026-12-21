// Node: node --test PROGRAMA/web/connectors-core.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {generateConnectors as generate,auditConnectorMesh,connectExistingParts,connectorSectionOutline} from './connectors-core.mjs';
const src=readFileSync(new URL('./malha.js',import.meta.url),'utf8');
// Exercise the production clipping routine. The connector engine discards old planar caps,
// so the cap triangulator is deliberately stubbed; browser/Three.js integration is not tested here.
const cut=new Function('function tampar(){return [];}\n'+src.slice(src.indexOf('export function cortarZ'),src.indexOf('\nfunction tampar')).replace('export function','function')+'\nreturn cortarZ;')();
function prism(z0=0,z1=40,split=false){
 const p=split?[[-20,-20],[0,-20],[20,-20],[20,0],[20,20],[0,20],[-20,20],[-20,0]]:[[-20,-20],[20,-20],[20,20],[-20,20]],a=p.map(v=>[...v,z0]),b=p.map(v=>[...v,z1]),t=[];
 for(let i=0;i<p.length;i++){const j=(i+1)%p.length;t.push([a[i],a[j],b[j]],[a[i],b[j],b[i]],[[0,0,z0],a[j],a[i]],[[0,0,z1],b[i],b[j]]);}
 return new Float32Array(t.flat(2));
}
function triangles(flat){return Array.from({length:flat.length/9},(_,i)=>[0,3,6].map(j=>Array.from(flat.slice(i*9+j,i*9+j+3))));}
for(const type of ['round','square','hex','taper']){
 for(const gap of [.15,.25,.4])for(const split of [false,true])test(type+' / folga '+gap+' / subdivisão '+split,()=>{
  const l=prism(-15,0,split),h=prism(0,15,split),r=generate(l,h,0,{type,gap});
  assert.equal(r.gap,gap);assert.ok(auditConnectorMesh(triangles(r.baixo))>24000);assert.ok(auditConnectorMesh(triangles(r.cima))<24000);
 });
 for(const z of [10,20,30])test(type+' / cortarZ '+z,()=>{
  const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type});
  assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);
  assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
 });
}
for(const opts of [{radius:30},{depth:30},{gap:0},{type:'unknown'}])test('rejeita '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,opts)));

for(const type of ['snap_release','snap_retained']){
 for(const z of [10,20,30])for(const gap of [.15,.25,.4])for(const interference of [.05,.1,.15])test(type+' cut '+z+' gap '+gap+' interference '+interference,()=>{
 const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type,gap,interference,depth:7});
 assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
 assert.ok(r.snap.throat<r.radius&&r.snap.nominalExpansion>0&&r.snap.nominalExpansion<=.03);
 assert.ok(r.maleProfile.every((p,i,a)=>i===0||p[0]>a[i-1][0]));assert.ok(r.femaleProfile.every((p,i,a)=>i===0||p[0]>a[i-1][0]));
 });
 for(const opts of [{interference:0},{interference:.6},{interference:.5},{depth:4},{radius:2},{depth:40}])test(type+' rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,{type,...opts})));
}
test('reinforced shoulder steeper than removable',()=>{const a=generate(prism(-15,0),prism(0,15),0,{type:'snap_release'}),b=generate(prism(-15,0),prism(0,15),0,{type:'snap_retained'});assert.ok(b.snap.releaseShoulder>a.snap.releaseShoulder);});

for(const type of ['dovetail_slide','t_slot_slide']){
 for(const axis of ['x','y'])for(const z of [10,20,30])for(const gap of [.15,.25,.4])test(type+' axis '+axis+' z '+z+' gap '+gap,()=>{
  const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type,axis,gap,depth:5});
  assert.equal(r.slide.axis,axis);assert.equal(r.slide.length,40);
  assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
  assert.ok(r.slide.retention>0&&r.protectionRadius>20&&r.slide.wide>r.radius);
  const j=axis==='x'?0:1;for(const buf of [r.baixo,r.cima]){const coords=Array.from(buf).filter((_,i)=>i%3===j);assert.ok(coords.every(x=>x===-20||x===20));}
  assert.ok(r.slide.femaleProfile[0][1]>r.slide.maleProfile[0][1]);
 });
 for(const opts of [{axis:'z'},{gap:0},{depth:50},{radius:30},{radius:1}])test(type+' rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,{type,...opts})));
 test(type+' rejects tapered source',()=>{const input=prism();for(let i=0;i<input.length;i+=3)if(input[i+2]===40)input[i]*=.9;const raw=cut(input,20);assert.throws(()=>generate(raw.baixo,raw.cima,20,{type}));});
 test(type+' rejects missing side',()=>{const input=prism(-15,0).slice(9);assert.throws(()=>generate(input,prism(0,15),0,{type}));});
 test(type+' accepts subdivided faces',()=>{const r=generate(prism(-15,0,true),prism(0,15,true),0,{type});assert.ok(r.volumes.every(x=>x>0));});
 test(type+' non-square prism axes',()=>{const input=prism();for(let i=0;i<input.length;i+=3)input[i]*=.75;const raw=cut(input,20);assert.equal(generate(raw.baixo,raw.cima,20,{type,axis:'x'}).slide.length,30);assert.equal(generate(raw.baixo,raw.cima,20,{type,axis:'y'}).slide.length,40);});
}

for(const z of [10,20,30])for(const pitch of [2,3,4])for(const gap of [.15,.25,.35])test('thread z '+z+' pitch '+pitch+' gap '+gap,()=>{
 const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type:'thread',pitch,gap,depth:7});
 assert.equal(r.thread.pitch,pitch);assert.equal(r.thread.hand,'right');assert.ok(r.thread.turns>=1.5&&r.thread.radialAllowance>gap);
 assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
 assert.ok(r.protectionRadius>r.radius);
});
for(const opts of [{pitch:1},{pitch:7},{pitch:NaN},{pitch:4,depth:5},{pitch:1.5,gap:.5},{depth:40},{radius:1},{radius:30}])test('thread rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,{type:'thread',...opts})));
test('thread default pitch',()=>{const r=generate(prism(-15,0),prism(0,15),0,{type:'thread'});assert.ok(r.thread.pitch>=2&&r.thread.pitch<=4);});
test('thread helical crest changes phase over half pitch',()=>{
 const raw=cut(prism(),20),r=generate(raw.baixo,raw.cima,20,{type:'thread',pitch:2,depth:8,gap:.25});
 function maxRadiusAt(h){let best=-1,point=null;const a=r.baixo;for(let i=0;i<a.length;i+=3){if(Math.abs(a[i+2]-(20+h))>1e-5)continue;const x=a[i]-r.center[0],y=a[i+1]-r.center[1],v=Math.hypot(x,y);if(v>best){best=v;point=[x,y];}}return point;}
 const a=maxRadiusAt(2),b=maxRadiusAt(3);assert.ok(a&&b&&a[0]*b[0]+a[1]*b[1]<0);
});

for(const z of [10,20,30])for(const depth of [6,7,8])for(const gap of [.15,.25,.35])test('bayonet z '+z+' depth '+depth+' gap '+gap,()=>{
 const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type:'bayonet',depth,gap});
 assert.equal(r.bayonet.lugs,2);assert.equal(r.bayonet.turnDegrees,90);assert.equal(r.bayonet.stop,false);
 assert.ok(r.bayonet.retention>=.6&&r.bayonet.lip>=r.wall&&r.bayonet.ramp<r.bayonet.lugStart);
 assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
});
for(const opts of [{depth:5},{depth:40},{radius:1},{radius:30},{radius:3,gap:1},{wall:3,depth:6},{gap:0},{gap:2}])test('bayonet rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,{type:'bayonet',...opts})));
test('bayonet actual mesh: opposed lugs, slots offset, chamber circular',()=>{
 const r=generate(prism(-15,0),prism(0,15),0,{type:'bayonet',depth:8,gap:.25});
 const v=r.bayonet;
 const at=(buf,h,i)=>{const angle=i*Math.PI/32,ux=Math.cos(angle),uy=Math.sin(angle);let radii=[];for(let k=0;k<buf.length;k+=3){if(Math.abs(buf[k+2]-h)>1e-5)continue;const x=buf[k]-r.center[0],y=buf[k+1]-r.center[1],rad=Math.hypot(x,y);if(rad>1&&Math.abs(x*uy-y*ux)<1e-4&&x*ux+y*uy>0&&rad<r.radius+v.radialAllowance+.01)radii.push(rad);}assert.ok(radii.length);return Math.max(...radii);};
 const maleH=v.lugEnd,slotH=v.lip,chamberH=r.depth+r.gap;
 for(const i of [0,32]){assert.ok(at(r.baixo,maleH,i)>at(r.cima,slotH,i)+.59);assert.ok(at(r.cima,slotH,i+16)>at(r.baixo,maleH,i));}
 for(let i=0;i<64;i++){assert.ok(Math.abs(at(r.cima,chamberH,i)-(r.radius+v.radialAllowance))<1e-4);assert.ok(at(r.cima,slotH,(i+16)%64)>at(r.baixo,maleH,i));}
});

for(const z of [10,20,30])for(const gap of [.15,.25,.35])for(const interference of [.05,.1,.15])test('oneway z '+z+' gap '+gap+' interference '+interference,()=>{
 const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type:'snap_oneway',depth:7,gap,interference});
 assert.ok(r.snap.oneWay&&r.snap.retention>0&&r.snap.nominalExpansion<=.03);assert.equal(r.snap.releaseShoulder,90);
 assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
});
for(const opts of [{depth:5},{depth:40},{radius:1},{radius:30},{interference:0},{interference:.6},{interference:.5},{gap:0},{gap:2},{wall:5,depth:6}])test('oneway rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,{type:'snap_oneway',...opts})));
test('oneway has actual perpendicular retaining shoulder and matching lip',()=>{
 const r=generate(prism(-15,0),prism(0,15),0,{type:'snap_oneway',depth:8,gap:.25,interference:.15});
 const [h,neck]=r.maleProfile[1],[h2,outer]=r.maleProfile[2],lip=r.femaleProfile[1],lipOuter=r.femaleProfile[2];
 assert.equal(h,h2);assert.equal(lip[0],lipOuter[0]);assert.ok(lip[0]<h&&neck<lip[1]&&lip[1]<outer&&outer<lipOuter[1]);
 for(const [buf,height] of [[r.baixo,h],[r.cima,lip[0]]])assert.ok(triangles(buf).filter(t=>t.every(p=>Math.abs(p[2]-height)<1e-5)).length>=96);
});

for(const type of ['round','square','hex','taper'])for(const count of [2,4])for(const z of [10,20,30])for(const gap of [.15,.25,.35])test('multi '+type+' count '+count+' z '+z+' gap '+gap,()=>{
 const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type,count,gap});
 assert.equal(r.connectors.length,count);assert.equal(r.count,count);
 assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
 for(const [i,c] of r.connectors.entries()){
  assert.equal(c.radius,r.radius);assert.equal(c.depth,r.depth);
  for(const d of r.connectors.slice(i+1))assert.ok(Math.hypot(c.center[0]-d.center[0],c.center[1]-d.center[1])>2*(r.radius+r.gap+r.wall));
 }
});
for(const count of [2,4])for(const type of ['round','square','hex','taper'])test('multi subdivided '+count+' '+type,()=>{
 const r=generate(prism(-15,0,true),prism(0,15,true),0,{type,count});assert.equal(r.connectors.length,count);auditConnectorMesh(triangles(r.baixo));auditConnectorMesh(triangles(r.cima));
});
for(const opts of [{count:0},{count:3},{count:5},{count:2,type:'thread'},{count:4,type:'bayonet'},{count:2,type:'dovetail_slide'},{count:4,type:'snap_oneway'},{count:4,radius:15},{count:2,depth:30},{count:4,wall:30}])test('multi rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,opts)));
test('multi explicit single preserves old mesh',()=>{
 const a=generate(prism(-15,0),prism(0,15),0,{type:'hex'}),b=generate(prism(-15,0),prism(0,15),0,{type:'hex',count:1});assert.deepEqual(Array.from(a.baixo),Array.from(b.baixo));assert.deepEqual(Array.from(a.cima),Array.from(b.cima));
});

for(const type of ['round','square','hex','taper','snap_release','snap_retained','snap_oneway','dovetail_slide','t_slot_slide','thread','bayonet'])for(const delta of [[0,0,0],[30,-18,8],[-42,60,-10]])test('existing '+type+' '+delta,()=>{
 const a=prism(-15,0),b=prism(0,15);for(let i=0;i<b.length;i++)b[i]+=delta[i%3];
 const before=Array.from(b),r=connectExistingParts(a,b,{type,depth:7});
 assert.ok(r.existing);assert.equal(r.plane,0);assert.ok(r.shift.every((x,i)=>Math.abs(x+delta[i])<1e-6));assert.deepEqual(Array.from(b),before);
 assert.ok(auditConnectorMesh(triangles(r.baixo))>24000);assert.ok(auditConnectorMesh(triangles(r.cima))<24000);
});
for(const type of ['round','square','hex','taper'])for(const count of [2,4])test('existing multi '+type+' '+count,()=>{
 const a=prism(-15,0,true),b=prism(0,15,true);for(let i=0;i<b.length;i++)b[i]+=[57,23,12][i%3];
 const r=connectExistingParts(a,b,{type,count});assert.equal(r.connectors.length,count);auditConnectorMesh(triangles(r.baixo));auditConnectorMesh(triangles(r.cima));
});
test('existing rejects unequal faces',()=>{const a=prism(-15,0),b=prism(0,15);for(let i=0;i<b.length;i+=3)b[i]*=.8;assert.throws(()=>connectExistingParts(a,b));});
test('existing rejects mismatched subdivision',()=>assert.throws(()=>connectExistingParts(prism(-15,0),prism(0,15,true))));
test('existing rejects open mesh',()=>assert.throws(()=>connectExistingParts(prism(-15,0).slice(9),prism(0,15))));
test('existing rejects invalid coordinates',()=>{const b=prism(0,15);b[0]=NaN;assert.throws(()=>connectExistingParts(prism(-15,0),b));});
test('existing rejects angled face',()=>{const b=prism(0,15);for(let i=0;i<b.length;i+=3)b[i+2]+=b[i]*.1;assert.throws(()=>connectExistingParts(prism(-15,0),b));});
test('existing rejects reversed winding',()=>{const b=prism(0,15);for(let i=0;i<b.length;i+=9)for(let k=0;k<3;k++){const x=b[i+3+k];b[i+3+k]=b[i+6+k];b[i+6+k]=x;}assert.throws(()=>connectExistingParts(prism(-15,0),b));});
test('existing rejects unsupported multiple thread',()=>assert.throws(()=>connectExistingParts(prism(-15,0),prism(0,15),{type:'thread',count:2})));

for(const type of ['round','square','hex','taper'])for(const offsets of [[[3,-4]],[[-10,0],[10,0]],[[-10,-10],[10,-10],[10,10],[-10,10]]])for(const z of [10,20,30])test('manual '+type+' '+offsets.length+' z '+z,()=>{
 const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type,count:offsets.length,offsets,radius:2,depth:4});
 assert.ok(r.manual);assert.deepEqual(r.origin,[0,0]);const cs=r.connectors??[r];assert.equal(cs.length,offsets.length);
 for(const [i,c] of cs.entries())assert.ok(c.center.slice(0,2).every((v,j)=>Math.abs(v-offsets[i][j])<1e-6));
 auditConnectorMesh(triangles(r.baixo));auditConnectorMesh(triangles(r.cima));
});
for(const type of ['snap_release','snap_retained','snap_oneway','thread','bayonet'])test('manual single '+type,()=>{
 const r=generate(prism(-15,0),prism(0,15),0,{type,offsets:[[3,-4]],radius:6,depth:8});
 assert.deepEqual(r.center,[3,-4,0]);auditConnectorMesh(triangles(r.baixo));auditConnectorMesh(triangles(r.cima));
});
test('manual translated existing pair',()=>{
 const a=prism(-15,0),b=prism(0,15);
 for(let i=0;i<a.length;i++){a[i]+=[50,70,0][i%3];b[i]+=[10,20,5][i%3];}
 const r=connectExistingParts(a,b,{offsets:[[3,-4]],radius:3,depth:4});
 assert.deepEqual(r.origin,[50,70]);assert.deepEqual(r.center,[53,66,0]);assert.deepEqual(r.shift,[40,50,-5]);
});
for(const opts of [{offsets:[[NaN,0]]},{offsets:[[0]]},{offsets:[[0,0],[1,1]]},{offsets:[[100,0]]},{offsets:[[19,0]],radius:3},{count:2,offsets:[[0,0],[0,0]]},{count:2,offsets:[[0,0],[.1,.1]],radius:2},{type:'dovetail_slide',offsets:[[0,0]]},{type:'t_slot_slide',offsets:[[0,0]]},{count:4,offsets:[[-10,-10],[10,-10],[10,10],[-10,10]],radius:15}])test('manual rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,opts)));
test('manual reuses automatic centers in identical mesh',()=>{
 const a=prism(-15,0,true),b=prism(0,15,true),r=generate(a,b,0,{count:4});
 const q=generate(a,b,0,{count:4,offsets:r.connectors.map(c=>c.center.slice(0,2)),radius:r.radius,depth:r.depth});
 assert.deepEqual(q.connectors.map(c=>c.center),r.connectors.map(c=>c.center));
});

for(const count of [2,4])for(const z of [10,20,30])for(const manual of [false,true])for(const gap of [.15,.25,.35])test('mixed '+count+' '+z+' '+manual+' '+gap,()=>{
 const profiles=['round','square','hex','taper'].slice(0,count).map((type,i)=>({type,radius:1.5+i*.1,depth:2+i*.5}));
 const offsets=manual?(count===2?[[-10,0],[10,0]]:[[-10,-10],[10,-10],[10,10],[-10,10]]):undefined;
 const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type:'mixed',count,profiles,offsets,gap});
 assert.ok(r.mixed);assert.deepEqual(r.connectors.map(({type,radius,depth})=>({type,radius,depth})),profiles);
 assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
 for(const [i,c] of r.connectors.entries()){if(manual)assert.deepEqual(c.center.slice(0,2),offsets[i]);for(const d of r.connectors.slice(i+1))assert.ok(Math.hypot(c.center[0]-d.center[0],c.center[1]-d.center[1])>c.radius+d.radius);}
});
for(const count of [2,4])test('mixed automatic dimensions '+count,()=>{
 const profiles=['round','square','hex','taper'].slice(0,count).map(type=>({type})),r=generate(prism(-15,0,true),prism(0,15,true),0,{type:'mixed',count,profiles});
 assert.ok(r.connectors.every(c=>c.radius>=1&&c.depth>=1));assert.deepEqual(r.connectors.map(c=>c.type),profiles.map(p=>p.type));
 auditConnectorMesh(triangles(r.baixo));auditConnectorMesh(triangles(r.cima));
});
test('mixed existing translated pair',()=>{
 const a=prism(-15,0),b=prism(0,15);for(let i=0;i<b.length;i++)b[i]+=[31,-14,6][i%3];
 const profiles=[{type:'square',radius:3,depth:4},{type:'taper',radius:2,depth:5}],r=connectExistingParts(a,b,{type:'mixed',count:2,profiles});
 assert.deepEqual(r.shift,[-31,14,-6]);assert.deepEqual(r.connectors.map(({type,radius,depth})=>({type,radius,depth})),profiles);
});
for(const opts of [{count:1,profiles:[{type:'round'}]},{count:2},{count:2,profiles:[{type:'round'}]},{count:2,profiles:[{type:'thread'},{type:'round'}]},{count:2,profiles:[{type:'snap_oneway'},{type:'round'}]},{count:2,profiles:[{type:'round',radius:-1},{type:'round'}]},{count:2,profiles:[{type:'round',depth:NaN},{type:'round'}]},{count:2,profiles:[{type:'square',radius:30},{type:'round'}]},{count:2,profiles:[{type:'round',depth:50},{type:'round'}]},{count:2,profiles:[{type:'round'},{type:'square'}],offsets:[[0,0],[0,0]]},{type:'round',count:2,profiles:[{type:'round'},{type:'round'}]}])test('mixed rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,{type:'mixed',...opts})));

const L=[[-30,-30],[30,-30],[30,-5],[-5,-5],[-5,30],[-30,30]];
function lPrism(z0,z1){
 const a=L.map(v=>[...v,z0]),b=L.map(v=>[...v,z1]),t=[];
 for(let i=0;i<L.length;i++){const j=(i+1)%L.length;t.push([a[i],a[j],b[j]],[a[i],b[j],b[i]]);}
 for(const [i,j,k] of [[0,1,3],[1,2,3],[0,3,5],[3,4,5]])t.push([a[k],a[j],a[i]],[b[i],b[j],b[k]]);
 return new Float32Array(t.flat(2));
}
for(const type of ['round','square','hex','taper'])for(const z of [10,20,30])for(const offsets of [undefined,[[-18,12]],[[12,-18]]])test('concave L '+type+' '+z+' '+JSON.stringify(offsets),()=>{
 const raw=cut(lPrism(0,40),z),r=generate(raw.baixo,raw.cima,z,{type,radius:2,depth:4,offsets});
 assert.ok(r.concave&&r.regions>=2);if(offsets)assert.deepEqual(r.center.slice(0,2),offsets[0]);
 assert.ok(auditConnectorMesh(triangles(r.baixo))>2375*z);assert.ok(auditConnectorMesh(triangles(r.cima))<2375*(40-z));
 for(const v of [r.baixo,r.cima])for(const p of triangles(v).flat())assert.ok(p[0]<=-5+1e-4||p[1]<=-5+1e-4);
});
for(const type of ['snap_release','snap_retained','snap_oneway','thread','bayonet'])test('concave advanced '+type,()=>{
 const r=generate(lPrism(-15,0),lPrism(0,15),0,{type,radius:4,depth:7,gap:.15,interference:.08});
 assert.ok(r.concave);auditConnectorMesh(triangles(r.baixo));auditConnectorMesh(triangles(r.cima));
});
test('concave existing translated L',()=>{
 const a=lPrism(-15,0),b=lPrism(0,15);for(let i=0;i<b.length;i++)b[i]+=[40,-12,8][i%3];
 const r=connectExistingParts(a,b,{radius:2,depth:4,offsets:[[-18,12]]});
 assert.ok(r.concave);assert.deepEqual(r.shift,[-40,12,-8]);assert.deepEqual(r.center.slice(0,2),[-18,12]);
});
for(const opts of [{count:2,offsets:[[0,0],[0,0]]},{type:'mixed',count:2,profiles:[{type:'round',radius:100},{type:'square'}]},{type:'dovetail_slide'},{type:'t_slot_slide'},{offsets:[[15,15]]},{radius:30},{depth:40}])test('concave rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(lPrism(-15,0),lPrism(0,15),0,opts)));

function hollowPrism(z0,z1,n=4,holeRadius=10,offset=[0,0]){
 const ring=(r,z,shift)=>Array.from({length:n},(_,i)=>[shift[0]+r*Math.cos((i+.5)*2*Math.PI/n),shift[1]+r*Math.sin((i+.5)*2*Math.PI/n),z]);
 const a=ring(40,z0,[0,0]),b=ring(40,z1,[0,0]),c=ring(holeRadius,z0,offset),d=ring(holeRadius,z1,offset),t=[];
 for(let i=0;i<n;i++){const j=(i+1)%n;t.push([a[i],a[j],b[j]],[a[i],b[j],b[i]],[c[i],d[j],c[j]],[c[i],d[i],d[j]],[b[i],b[j],d[j]],[b[i],d[j],d[i]],[a[i],c[j],a[j]],[a[i],c[i],c[j]]);}
 return new Float32Array(t.flat(2));
}
function assertVoid(buf,n,r,offset=[0,0]){
 const hole=Array.from({length:n},(_,i)=>[offset[0]+r*Math.cos((i+.5)*2*Math.PI/n),offset[1]+r*Math.sin((i+.5)*2*Math.PI/n)]);
 const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]),area=p=>Math.abs(p.reduce((sum,v,i)=>sum+v[0]*p[(i+1)%p.length][1]-v[1]*p[(i+1)%p.length][0],0))/2;
 // Clip every horizontal face against the original hole; positive area means the opening was filled.
 for(const t of triangles(buf))if(t.every(p=>Math.abs(p[2]-t[0][2])<1e-5)){
  let p=t.map(v=>v.slice(0,2));
  for(let i=0;i<n&&p.length;i++){const A=hole[i],B=hole[(i+1)%n],next=[];for(let j=0;j<p.length;j++){const u=p[j],v=p[(j+1)%p.length],x=cross(A,B,u),y=cross(A,B,v);if(x>=0)next.push(u);if((x>=0)!==(y>=0))next.push(u.map((w,k)=>w+(v[k]-w)*x/(x-y)));}p=next;}
  if(p.length>=3)assert.ok(area(p)<1e-3);
 }
}
for(const n of [4,16])for(const type of ['round','square','hex','taper'])for(const z of [10,20,30])test('hollow '+n+' '+type+' '+z,()=>{
 const raw=cut(hollowPrism(0,40,n),z),r=generate(raw.baixo,raw.cima,z,{type,radius:2,depth:4});
 const baseline=n*Math.sin(2*Math.PI/n)*(40**2-10**2)/2;
 assert.equal(r.holes,1);assert.ok(r.regions>=2);
 assert.ok(auditConnectorMesh(triangles(r.baixo))>baseline*z);assert.ok(auditConnectorMesh(triangles(r.cima))<baseline*(40-z));
 assertVoid(r.baixo,n,10);assertVoid(r.cima,n,10);
});
for(const type of ['snap_release','snap_retained','snap_oneway','thread','bayonet'])test('hollow advanced '+type,()=>{
 const r=generate(hollowPrism(-15,0),hollowPrism(0,15),0,{type,radius:4,depth:7,gap:.15,interference:.08});
 assert.equal(r.holes,1);assertVoid(r.baixo,4,10);assertVoid(r.cima,4,10);
});
test('hollow manual ring position',()=>{
 const r=generate(hollowPrism(-15,0),hollowPrism(0,15),0,{radius:2,depth:4,offsets:[[0,-18]]});assert.deepEqual(r.center.slice(0,2),[0,-18]);assertVoid(r.baixo,4,10);assertVoid(r.cima,4,10);
});
test('hollow offset hole',()=>{const a=hollowPrism(-15,0,4,8,[5,3]),b=hollowPrism(0,15,4,8,[5,3]);const r=generate(a,b,0,{radius:2,depth:4});assert.equal(r.holes,1);assertVoid(r.baixo,4,8,[5,3]);assertVoid(r.cima,4,8,[5,3]);});
test('hollow existing translated',()=>{const a=hollowPrism(-15,0),b=hollowPrism(0,15);for(let i=0;i<b.length;i++)b[i]+=[40,20,8][i%3];const r=connectExistingParts(a,b,{radius:2,depth:4});assert.equal(r.holes,1);assert.deepEqual(r.shift,[-40,-20,-8]);assertVoid(r.baixo,4,10);assertVoid(r.cima,4,10);});
for(const opts of [{count:2,offsets:[[0,0],[0,0]]},{type:'mixed',count:2,profiles:[{type:'round',radius:100},{type:'square'}]},{type:'dovetail_slide'},{type:'t_slot_slide'},{offsets:[[0,0]]},{radius:50},{depth:40}])test('hollow rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(hollowPrism(-15,0),hollowPrism(0,15),0,opts)));
test('hollow mismatched hole',()=>assert.throws(()=>generate(hollowPrism(-15,0),hollowPrism(0,15,4,11),0)));
test('hollow missing hole',()=>assert.throws(()=>generate(hollowPrism(-15,0),prism(0,15),0)));
test('hollow rejects external hole',()=>assert.throws(()=>generate(hollowPrism(-15,0,4,10,[60,0]),hollowPrism(0,15,4,10,[60,0]),0)));
test('hollow outline preserves inner contour',()=>{const o=connectorSectionOutline(hollowPrism(-15,0),0);assert.equal(o.holes.length,1);assert.equal(o.holes[0].length,4);assert.ok(o.holes[0].every(p=>Math.abs(Math.hypot(...p)-10)<1e-5));});

const gridXs=[-45,-30,-20,-5,5,20,30,45],gridYs=[-45,-30,-20,20,30,45];
const gridMissing=[[1,1],[5,1],[1,3],[5,3],[3,2]];
function perforatedGrid(z0,z1,count=2){
 const xs=gridXs,ys=gridYs,missing=gridMissing.slice(0,count),has=(i,j)=>i>=0&&i<xs.length-1&&j>=0&&j<ys.length-1&&!missing.some(([x,y])=>x===i&&y===j),t=[];
 for(let i=0;i<xs.length-1;i++)for(let j=0;j<ys.length-1;j++){
  if(!has(i,j))continue;
  const p=[[xs[i],ys[j]],[xs[i+1],ys[j]],[xs[i+1],ys[j+1]],[xs[i],ys[j+1]]],a=p.map(v=>[...v,z0]),b=p.map(v=>[...v,z1]);
  t.push([a[0],a[2],a[1]],[a[0],a[3],a[2]],[b[0],b[1],b[2]],[b[0],b[2],b[3]]);
  const ns=[[i,j-1],[i+1,j],[i,j+1],[i-1,j]];for(let k=0;k<4;k++)if(!has(...ns[k])){const l=(k+1)%4;t.push([a[k],a[l],b[l]],[a[k],b[l],b[k]]);}
 }
 return new Float32Array(t.flat(2));
}
function verifyGridVoids(buf,count){
 for(const [i,j] of gridMissing.slice(0,count))assertVoid(buf,4,Math.SQRT2*5,[(gridXs[i]+gridXs[i+1])/2,(gridYs[j]+gridYs[j+1])/2]);
}
for(const count of [2,3,4])for(const type of ['round','square','hex','taper'])for(const z of [10,20,30])test('multi-hole '+count+' '+type+' '+z,()=>{
 const raw=cut(perforatedGrid(0,40,count),z),r=generate(raw.baixo,raw.cima,z,{type,radius:2,depth:4});
 const baseline=8100-100*count;
 assert.equal(r.holes,count);assert.ok(auditConnectorMesh(triangles(r.baixo))>baseline*z);assert.ok(auditConnectorMesh(triangles(r.cima))<baseline*(40-z));
 verifyGridVoids(r.baixo,count);verifyGridVoids(r.cima,count);
});
for(const type of ['snap_release','snap_retained','snap_oneway','thread','bayonet'])test('multi-hole advanced '+type,()=>{
 const r=generate(perforatedGrid(-15,0,4),perforatedGrid(0,15,4),0,{type,radius:4,depth:7,gap:.15,interference:.08});
 assert.equal(r.holes,4);auditConnectorMesh(triangles(r.baixo));auditConnectorMesh(triangles(r.cima));verifyGridVoids(r.baixo,4);verifyGridVoids(r.cima,4);
});
test('multi-hole manual center',()=>{const r=generate(perforatedGrid(-15,0,4),perforatedGrid(0,15,4),0,{radius:2,depth:4,offsets:[[0,0]]});assert.deepEqual(r.center,[0,0,0]);verifyGridVoids(r.baixo,4);verifyGridVoids(r.cima,4);});
test('multi-hole existing translated',()=>{const a=perforatedGrid(-15,0,4),b=perforatedGrid(0,15,4);for(let i=0;i<b.length;i++)b[i]+=[34,-20,8][i%3];const r=connectExistingParts(a,b,{radius:2,depth:4});assert.equal(r.holes,4);assert.deepEqual(r.shift,[-34,20,-8]);verifyGridVoids(r.baixo,4);verifyGridVoids(r.cima,4);});
test('multi-hole outline',()=>{const o=connectorSectionOutline(perforatedGrid(-15,0,4),0);assert.equal(o.holes.length,4);assert.ok(o.holes.every(h=>h.length===4));});
for(const opts of [{count:2,offsets:[[0,0],[0,0]]},{type:'mixed',count:2,profiles:[{type:'round',radius:100},{type:'square'}]},{type:'dovetail_slide'},{offsets:[[-25,-25]]},{radius:60},{depth:40}])test('multi-hole rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(perforatedGrid(-15,0,4),perforatedGrid(0,15,4),0,opts)));
test('multi-hole mismatched count',()=>assert.throws(()=>generate(perforatedGrid(-15,0,2),perforatedGrid(0,15,3),0)));
test('multi-hole rejects five',()=>assert.throws(()=>generate(perforatedGrid(-15,0,5),perforatedGrid(0,15,5),0)));

const complexCases=[['L',lPrism,[2],2375],['tube',hollowPrism,[2,4],3000],['grid',(a,b)=>perforatedGrid(a,b,4),[2,4],7700]];
for(const [name,shape,counts,base] of complexCases)for(const count of counts)for(const type of ['round','square','hex','taper','mixed'])for(const z of [10,20,30])test('complex multi '+name+' '+count+' '+type+' '+z,()=>{
 const raw=cut(shape(0,40),z),profiles=type==='mixed'?['round','square','hex','taper'].slice(0,count).map((type,i)=>({type,radius:2+i*.1,depth:4+i*.2})):undefined;
 const r=generate(raw.baixo,raw.cima,z,{type,count,profiles,radius:2,depth:4});
 assert.equal(r.connectors.length,count);assert.ok(auditConnectorMesh(triangles(r.baixo))>base*z);assert.ok(auditConnectorMesh(triangles(r.cima))<base*(40-z));
 if(profiles)assert.deepEqual(r.connectors.map(({type,radius,depth})=>({type,radius,depth})),profiles);
 for(const [i,c] of r.connectors.entries())for(const d of r.connectors.slice(i+1))assert.ok(Math.hypot(c.center[0]-d.center[0],c.center[1]-d.center[1])>c.radius+d.radius);
 for(const buf of [r.baixo,r.cima]){
  if(name==='L')for(const v of triangles(buf).flat())assert.ok(v[0]<=-5+1e-4||v[1]<=-5+1e-4);
  if(name==='tube')assertVoid(buf,4,10);
  if(name==='grid')verifyGridVoids(buf,4);
 }
});
for(const [name,shape,counts] of complexCases)for(const count of counts)test('complex auto sizing '+name+' '+count,()=>{
 const r=generate(shape(-15,0),shape(0,15),0,{count});
 assert.equal(r.connectors.length,count);assert.ok(r.connectors.every(c=>c.radius>=1&&c.depth>=1&&c.radius===r.radius&&c.depth===r.depth));auditConnectorMesh(triangles(r.baixo));auditConnectorMesh(triangles(r.cima));
});
for(const [name,shape,counts] of complexCases)for(const count of counts)test('complex manual reuse '+name+' '+count,()=>{
 const a=shape(-15,0),b=shape(0,15),r=generate(a,b,0,{count,radius:2,depth:4});
 const offsets=r.connectors.map(c=>c.center.slice(0,2).map((v,j)=>v-r.origin[j]));
 const q=generate(a,b,0,{count,radius:2,depth:4,offsets});assert.deepEqual(q.connectors.map(c=>c.center),r.connectors.map(c=>c.center));
});
test('complex multiple existing pieces translated',()=>{
 const a=perforatedGrid(-15,0,4),b=perforatedGrid(0,15,4);
 for(let i=0;i<b.length;i++)b[i]+=[34,-20,8][i%3];const profiles=[{type:'square',radius:3,depth:4},{type:'taper',radius:2,depth:5}];
 const r=connectExistingParts(a,b,{type:'mixed',count:2,profiles});
 assert.deepEqual(r.shift,[-34,20,-8]);assert.deepEqual(r.connectors.map(({type,radius,depth})=>({type,radius,depth})),profiles);verifyGridVoids(r.baixo,4);verifyGridVoids(r.cima,4);
});
for(const opts of [{count:4,radius:60},{count:4,depth:40},{count:4,offsets:[[0,0],[0,0],[0,0],[0,0]]},{count:2,offsets:[[-25,-25],[0,0]]},{count:2,type:'thread'},{count:2,type:'mixed',profiles:[{type:'bayonet'},{type:'round'}]}])test('complex multi rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(perforatedGrid(-15,0,4),perforatedGrid(0,15,4),0,opts)));

import {connectorFrame,extremePlane} from './connector-plane.mjs';

for(const [tilt,az] of [[15,0],[30,45],[45,90],[60,30],[90,0],[90,90],[120,30],[180,0]])for(const type of ['round','square','hex','taper'])test('inclined '+tilt+' '+az+' '+type,()=>{
 const f=connectorFrame([0,0,20],tilt,az),raw=cut(f.localMesh(prism()),0),r=generate(raw.baixo,raw.cima,0,{type,radius:2,depth:4,offsets:[[0,0]]}),w=f.worldResult(r);
 assert.ok(Math.abs(f.signedDistance(w.center))<1e-6);
 assert.ok(auditConnectorMesh(triangles(w.baixo))>0);assert.ok(auditConnectorMesh(triangles(w.cima))>0);
 for(const [i,buf] of [w.baixo,w.cima].entries())for(const p of triangles(buf).flat())assert.ok(i===0?f.signedDistance(p)<=4+1e-4:f.signedDistance(p)>=-1e-4);
});
for(const [tilt,az] of [[0,0],[30,45],[90,0],[90,90],[180,0]])test('frame roundtrip '+tilt+' '+az,()=>{
 const f=connectorFrame([15,-18,30],tilt,az),p=[24,7,12],q=f.toWorld(f.toLocal(p));assert.ok(q.every((v,i)=>Math.abs(v-p[i])<1e-9));
});
for(const [tilt,az] of [[30,45],[90,0],[120,30]])test('inclined existing translated '+tilt+' '+az,()=>{
 const f=connectorFrame([15,-18,30],tilt,az),a=prism(-15,0),b=prism(0,15);
 for(let i=0;i<b.length;i++)b[i]+=[40,20,8][i%3];
 const r=connectExistingParts(a,b,{radius:2,depth:4}),w=f.worldResult(r),expect=f.vectorToWorld([-40,-20,-8]);
 assert.ok(w.shift.every((v,i)=>Math.abs(v-expect[i])<1e-8));auditConnectorMesh(triangles(w.baixo));auditConnectorMesh(triangles(w.cima));
});
test('inclined rejects excessive depth',()=>{const f=connectorFrame([0,0,20],30,45),r=cut(f.localMesh(prism()),0);assert.throws(()=>generate(r.baixo,r.cima,0,{radius:2,depth:100}));});
test('invalid tilt',()=>assert.throws(()=>connectorFrame([0,0,0],181,0)));
test('invalid origin',()=>assert.throws(()=>connectorFrame([0,NaN,0],0,0)));
test('extreme plane',()=>{assert.equal(extremePlane(prism()),40);assert.equal(extremePlane(prism(),false),0);});

import {suggestConnectorFaces} from './connector-plane.mjs';
import {matchConnectorFaces} from './connectors-core.mjs';

for(const [tilt,az] of [[0,0],[15,0],[30,45],[45,90],[60,30],[90,0],[90,90],[120,30],[180,0]])for(const [name,shape] of [['solid',prism],['hollow',hollowPrism],['L',lPrism],['4holes',(a,b)=>perforatedGrid(a,b,4)]])test('auto face '+name+' '+tilt+' '+az,()=>{
 const f=connectorFrame([0,0,0],tilt,az),a=shape(-15,0),b=shape(0,15);
 for(let i=0;i<b.length;i++)b[i]+=[34,-20,8][i%3];
 const A=f.worldMesh(a),B=f.worldMesh(b),oldA=Array.from(A),oldB=Array.from(B);
 const suggestions=suggestConnectorFaces(A,B,matchConnectorFaces),s=suggestions.find(s=>s.normal.reduce((sum,v,i)=>sum+v*f.n[i],0)>1-1e-8);
 assert.ok(s);const expected=f.vectorToWorld([-34,20,-8]);assert.ok(s.shift.every((v,i)=>Math.abs(v-expected[i])<1e-3));
 assert.deepEqual(Array.from(A),oldA);assert.deepEqual(Array.from(B),oldB);
});
test('auto face symmetric cube has alternatives',()=>assert.ok(suggestConnectorFaces(prism(0,40),prism(0,40),matchConnectorFaces).length>1));
test('auto face rejects mismatched sizes',()=>{const a=prism(),b=prism();for(let i=0;i<b.length;i++)b[i]*=2;assert.equal(suggestConnectorFaces(a,b,matchConnectorFaces).length,0);});
test('auto face invalid input',()=>assert.throws(()=>suggestConnectorFaces([],prism(),matchConnectorFaces)));
test('auto face invalid limit',()=>assert.throws(()=>suggestConnectorFaces(prism(),prism(),matchConnectorFaces,{limit:0})));

import {connectorMotion} from './connector-motion.mjs';

const motionProfiles=['round','square','hex','taper','snap_release','snap_retained','snap_oneway','dovetail_slide','t_slot_slide','thread','bayonet'];
for(const type of motionProfiles)test('motion generated '+type,()=>{
 const r=generate(prism(-20,0),prism(0,20),0,{type,radius:5,depth:8,gap:.15,interference:.08});
 const before=Array.from(r.baixo),end=connectorMotion(r,1),start=connectorMotion(r,0);
 assert.deepEqual(end.translation,[0,0,0]);assert.equal(end.angle,0);assert.ok(Math.hypot(...start.offset)>r.depth||type.endsWith('_slide'));
 for(let i=0;i<=100;i++){const p=connectorMotion(r,i/100);assert.ok([...p.translation,...p.offset,p.angle].every(Number.isFinite));}
 assert.deepEqual(Array.from(r.baixo),before);assert.ok(start.warning.length>0);
});
for(const type of ['dovetail_slide','t_slot_slide'])for(const axis of ['x','y'])test('motion rail '+type+' '+axis,()=>{
 const r=generate(prism(-20,0),prism(0,20),0,{type,axis,radius:5,depth:8,gap:.15});
 const q=connectorMotion(r,.5),j=axis==='x'?0:1;assert.equal(q.offset[j],-(r.slide.length+5)/2);assert.equal(q.offset[1-j],0);assert.equal(q.offset[2],0);assert.equal(q.angle,0);
});
for(const pitch of [2,3,4])test('motion screw pitch '+pitch,()=>{
 const r=generate(prism(-20,0),prism(0,20),0,{type:'thread',radius:5,depth:8,gap:.15,pitch,offsets:[[3,-4]]});
 const q=connectorMotion(r,.6);assert.ok(Math.abs(q.angle-2*Math.PI*q.offset[2]/pitch)<1e-8);
 const [x,y]=r.center,co=Math.cos(q.angle),si=Math.sin(q.angle);assert.ok(Math.abs(co*x-si*y+q.translation[0]-x)<1e-8);assert.ok(Math.abs(si*x+co*y+q.translation[1]-y)<1e-8);
});
test('motion bayonet stages',()=>{
 const r=generate(prism(-20,0),prism(0,20),0,{type:'bayonet',radius:5,depth:8,gap:.15});
 const a=connectorMotion(r,0),b=connectorMotion(r,.7),c=connectorMotion(r,.85);
 assert.equal(a.angle,Math.PI/2);assert.equal(b.angle,Math.PI/2);assert.equal(b.offset[2],0);assert.ok(Math.abs(c.angle-Math.PI/4)<1e-8);assert.equal(c.offset[2],0);
});
for(const count of [2,4])test('motion mixed axial '+count,()=>{
 const r=generate(prism(-20,0,true),prism(0,20,true),0,{type:'mixed',count,profiles:['round','square','hex','taper'].slice(0,count).map((type,i)=>({type,radius:2,depth:3+i}))});
 const q=connectorMotion(r,0);assert.equal(q.offset[2],-(r.depth+5));assert.equal(q.angle,0);
});
for(const progress of [-1,1.1,NaN,Infinity])test('motion rejects progress '+progress,()=>assert.throws(()=>connectorMotion({type:'round',center:[0,0,0],depth:4,gap:.25},progress)));
for(const change of [{type:'bad'},{depth:0},{gap:0},{center:[0,0]},{type:'thread'},{type:'bayonet'},{type:'t_slot_slide'}])test('motion rejects data '+JSON.stringify(change),()=>assert.throws(()=>connectorMotion({type:'round',center:[0,0,0],depth:4,gap:.25,...change},.5)));

// Recognition must prefer matching small end faces over larger nonmatching side faces.
for(const [tilt,az] of [[0,0],[22,35],[45,90],[90,0],[90,90],[135,-30],[180,0]])test('small common face with limited search '+tilt+' '+az,()=>{
 const f=connectorFrame([5,-8,12],tilt,az),A=f.worldMesh(prism(-100,0)),B=f.worldMesh(prism(0,15));
 const suggestions=suggestConnectorFaces(A,B,matchConnectorFaces,{limit:2});
 const s=suggestions.find(s=>s.normal.reduce((sum,v,i)=>sum+v*f.n[i],0)>1-1e-8);
 assert.ok(s);const chosen=connectorFrame(Array.from(A.slice(0,3)),s.tilt,s.azimuth);
 for(const type of ['round','square','hex','taper']){
  const result=connectExistingParts(chosen.localMesh(A),chosen.localMesh(B),{type,radius:2,depth:4});
  const world=chosen.worldResult(result);
  assert.ok(auditConnectorMesh(triangles(world.baixo))>0);
  assert.ok(auditConnectorMesh(triangles(world.cima))>0);
  assert.ok(world.shift.every((v,i)=>Math.abs(v-s.shift[i])<1e-4));
 }
});
