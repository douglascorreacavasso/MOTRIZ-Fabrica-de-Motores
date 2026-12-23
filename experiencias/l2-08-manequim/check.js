'use strict';const fs=require('fs'),path=require('path'),R=require('./rig.js');
const d=JSON.parse(fs.readFileSync(path.join(__dirname,'clip-fixture.json'),'utf8')),b=[{id:'base',parent:null,offset:[0,0,0]},{id:'tip',parent:'base',offset:[1,0,0]}];
const c=R.validateClip(d.clip,b);let max=0;
for(let i=0;i<c.keys.length;i++){const p=R.forward(b,R.sample(c,c.keys[i].t)).tip;max=Math.max(max,R.norm(R.sub(p,d.expected_normalized[i])))}
const rec={frames:c.keys.length,max_endpoint_error:max,gate:max<.001};
fs.writeFileSync(path.join(__dirname,'receipt-l2-08-node.json'),JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));

