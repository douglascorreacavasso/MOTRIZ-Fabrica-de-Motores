"use strict";
const fs=require("node:fs"),crypto=require("node:crypto"),path=require("node:path");
const pins={"xodo.cjs": "1d82b5414756e6179ea0ef3fb59b5fc3fd5ac1666ab9f8045c5e955c2d648f1f", "player.cjs": "a3676f3b8652b5ecbac24fee8261414aa5d6a5007c3ba3e12bb14172873daf8a", "engines/solid_guard.js": "1848c0e74121852f2ba0b6f91bf38a933d9c0bca704dcbff704a13017508225d", "engines/swept_surface.js": "8d137865c9b515086eeff18fe375d65527e0e4e2acdd1906239cba927ccb85e2", "templates.cjs": "aa6a61bc62d0ca3abf6b4a4c96573d85fd875f63fd17cbce1bc172b25dfdb107"};
function children(dir){
 if(!dir||!path.isAbsolute(dir))throw Error("absolute pinned child directory required");
 for(const [n,h] of Object.entries(pins)){
  const p=path.join(dir,n);if(crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex")!==h)throw Error("child hash mismatch: "+n);
 }
 return {X:require(path.join(dir,"xodo.cjs")),P:require(path.join(dir,"player.cjs")),S:require(path.join(dir,"templates.cjs"))};
}
const stages={
 tshort:{goal:274,extra:[]}, tlong:{goal:292,extra:[]}, tbarrier:{goal:355,extra:[{x:325,y:280,w:14,h:110}]}, tceiling:{goal:284,extra:[{x:180,y:302,w:185,h:10}]}, short:{goal:273,extra:[]},
 long:{goal:297,extra:[]},
 barrier:{goal:366,extra:[{x:338,y:278,w:12,h:113}]},
 ceiling:{goal:288,extra:[{x:176,y:295,w:209,h:10}]}
};
function stage(S,name){
 const d=stages[name];if(!d)throw Error("unknown synthetic fixture");
 const p=S.template("platform");
 p.layout={player:{x:205,y:315,w:20,h:20},solids:[{x:0,y:400,w:800,h:50},...d.extra],items:[{x:80,y:80,w:10,h:10}],goal:{x:d.goal,y:350,w:12,h:12}};
 S.validate(p);return S.layout(p);
}
function box3(b){return [b.x,b.y,-5,b.x+b.w,b.y+b.h,5];}
function review(payload,dir){
 if(!payload||payload.origin!=="synthetic"||payload.schema!=="gaia.virtual-sampled-path/1"||Object.keys(payload).sort().join(",")!=="frames,origin,schema,stage")throw Error("synthetic contract");
 if(!Array.isArray(payload.frames)||payload.frames.length!==31||payload.frames.some(f=>!Array.isArray(f)||f.length!==4||f.some(q=>!Array.isArray(q)||q.length!==2||q.some(x=>!Number.isFinite(x)||Math.abs(x)>10))))throw Error("bounded 31 virtual frames");
 const {X,P,S}=children(dir);const lay=stage(S,payload.stage);const cube=P.primitive("cube"),cubeLo=[0,1,2].map(i=>Math.min(...cube.v.map(v=>v[i]))),cubeHi=[0,1,2].map(i=>Math.max(...cube.v.map(v=>v[i])));
 const hits=[];let finalX;
 for(const [i,frame] of payload.frames.entries()){
  const xs=frame.map(v=>240+100*v[0]),ys=frame.map(v=>380-100*v[1]);
  const bb=[Math.min(...xs),Math.min(...ys),-5,Math.max(...xs),Math.max(...ys),5];
  if(!X.validBox(bb))return {state:"abstain_degenerate_envelope",homologated:false};
  const mesh={v:cube.v.map(v=>v.map((x,k)=>bb[k]+(x-cubeLo[k])/(cubeHi[k]-cubeLo[k])*(bb[k+3]-bb[k]))),f:cube.f.map(v=>v.slice())};
  P.assertSolid(mesh);const rect={x:bb[0],y:bb[1],w:bb[3]-bb[0],h:bb[4]-bb[1]};
  const xhit=lay.solids.some(o=>X.overlap(bb,box3(o)));const shit=lay.solids.some(o=>S.overlap(rect,o));if(xhit!==shit)throw Error("child overlap convention diverges");
  if(xhit)hits.push(i);
  finalX=xs.reduce((a,b)=>a+b,0)/4;
 }
 return {state:"measured_sampled",stage:payload.stage,sampled_frames:31,hit_samples:hits,finalX,goalX:lay.goal.x,completed_sampled:hits.length===0&&finalX>=lay.goal.x,homologated:false,scope:"synthetic sampled point bounds; no continuous collision or gameplay"};
}
module.exports={review};
if(require.main===module){
 try{const s=fs.readFileSync(0,"utf8");if(Buffer.byteLength(s)>20000)throw Error("input budget");console.log(JSON.stringify(review(JSON.parse(s),process.env.GAIA_CHILD_DIR)));}catch(e){console.log(JSON.stringify({state:"abstain",reason:e.message,homologated:false}));process.exitCode=2;}
}
