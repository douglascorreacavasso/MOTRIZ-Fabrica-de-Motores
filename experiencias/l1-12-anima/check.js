'use strict';
const fs=require('fs'),R=require('./rig.js');
const {bones,original,compressed,tests}=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
function evalClip(clip) {let c=R.validateClip(clip,bones);return tests.map(t=>R.forward(bones,R.sample(c,t)));}
const a=evalClip(original),b=evalClip(compressed);
let max=0,acc=0,n=0;
for(let i=0;i<a.length;i++)for(let k of Object.keys(a[i])){const e=R.norm(R.sub(a[i][k],b[i][k]));max=Math.max(max,e);acc+=e;n++;}
let reject=false;try{R.validateClip({...compressed,keys:[...compressed.keys,compressed.keys[0]]},bones)}catch{reject=true;}
console.log(JSON.stringify({max_m:max,mean_m:acc/n,checks:n,keyframe_rejected:reject,points_original:a.length,points_compressed:b.length}));
