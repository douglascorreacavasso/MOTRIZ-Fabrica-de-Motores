const fs=require('fs'),R=require('../L2-08-manequim/rig.js'),B=require('../L3-06-musa-parcial/brain.js'),S=require('../L3-18-gaia-parcial/templates.cjs');
const bones=[{id:'base',parent:null,offset:[0,0,0]},{id:'end',parent:'base',offset:[1,0,0]}];
const clip={schema:'anima.clip/1',name:'fixture geometric',duration:1,keys:[{bone:'base',t:0,rotation:[0,0,0]},{bone:'base',t:1,rotation:[0,0,60]}]};
let c=R.validateClip(clip,bones),point=R.forward(bones,R.sample(c,.5)).end;
const r1={id:'L4-18',checks:{virtual_pose:Math.abs(point[0]-Math.cos(Math.PI/6))<1e-9,unit_bone:Math.abs(R.norm(point)-1)<1e-9},scope:'actual ANIMA single virtual bone interpolation, COMPASSO/manequim prior partial, no EMOTION inference/person/rig integration or runtime'};
r1.pass_fixture=Object.values(r1.checks).every(Boolean);fs.writeFileSync(__dirname+'/receipt-l4-18-specific.json',JSON.stringify(r1,null,2));console.log(JSON.stringify(r1));
const p=S.template(S.catalog[0].id),q=S.validate(JSON.parse(JSON.stringify(p))),novel=B.structuralNovelty(['ring:0:0:0:#ffffff'],[{signatures:['sphere:1:2:3:#ffffff']}]);
const r2={id:'L4-19',checks:{static_template_roundtrip:JSON.stringify(p)===JSON.stringify(q),abstract_novelty:novel===1},scope:'actual synthetic game template schema and CAIN novelty, no narrative generation, no game edits or gameplay, GÊNESIS rejection preserved'};
r2.pass_fixture=Object.values(r2.checks).every(Boolean);fs.writeFileSync(__dirname+'/receipt-l4-19-specific.json',JSON.stringify(r2,null,2));console.log(JSON.stringify(r2));
