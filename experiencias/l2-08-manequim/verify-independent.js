'use strict';const fs=require('fs'),path=require('path'),R=require('./rig.js');
const d=JSON.parse(fs.readFileSync(path.join(__dirname,'clip-fixture.json'),'utf8')),b=[{id:'base',parent:null,offset:[0,0,0]},{id:'tip',parent:'base',offset:[1,0,0]}];
const c=R.validateClip(d.clip,b);let max=0;
for(let i=0;i<12;i++){const angle=(15+3*i)*Math.PI/180,known=[Math.cos(angle),Math.sin(angle),0],p=R.forward(b,R.sample(c,i*.1)).tip;max=Math.max(max,R.norm(R.sub(p,known)))}
const rec={frames:12,known_formula:'cos/sin(15 + 3*i degrees)',max_independent_error:max,gate:max<.001};fs.writeFileSync(path.join(__dirname,'receipt-l2-08-independent.json'),JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
