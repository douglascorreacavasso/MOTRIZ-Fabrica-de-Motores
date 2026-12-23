const fs=require('fs'),crypto=require('crypto'),R=require('../L2-08-manequim/rig.js');
const src=__dirname+'/../L3-14-aedo/receipt-l3-14.json',bytes=fs.readFileSync(src),audio=JSON.parse(bytes);
const [a,b]=audio.audio_burst[0],mid=(a+b)/2;
const bones=[{id:'base',parent:null,offset:[0,0,0]},{id:'tip',parent:'base',offset:[1,0,0]}];
const clip={schema:'anima.clip/1',name:'synthetic pulse linkage',duration:1,keys:[{bone:'base',t:0,rotation:[0,0,0]},{bone:'base',t:a,rotation:[0,0,0]},{bone:'base',t:mid,rotation:[0,0,30]},{bone:'base',t:b,rotation:[0,0,0]},{bone:'base',t:1,rotation:[0,0,0]}]};
const c=R.validateClip(clip,bones),point=t=>R.forward(bones,R.sample(c,t)).tip;
const q=point(mid),expected=[Math.cos(Math.PI/6),Math.sin(Math.PI/6),0];
let bad=false;try{R.validateClip({...clip,keys:[...clip.keys,clip.keys[2]]},bones)}catch(e){bad=true}
const checks={pulse_duration_positive:b>a,midpoint_formula:R.norm(R.sub(q,expected))<1e-9,outside_rest:R.norm(R.sub(point(.9),[1,0,0]))<1e-9,duplicate_key_reject:bad};
const rec={checks,pass_fixture:Object.values(checks).every(Boolean),pulse:[a,b],midpoint:q,audio_receipt_sha:crypto.createHash('sha256').update(bytes).digest('hex'),scope:'prior ORFEU/HEM non-speech synthetic pulse timing used as declared ÂNIMA virtual 2-bone clip keys; no human motion, voice, automatic lip-sync, runtime animation or promotion'};
fs.writeFileSync(__dirname+'/receipt-l3-19.json',JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
