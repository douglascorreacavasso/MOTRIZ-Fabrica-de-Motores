const fs=require('fs'),B=require('../L3-06-musa-parcial/brain.js'),R=require('../L2-08-manequim/rig.js');
const prior=['sphere:1:2:3:#ffffff'];
const candidate=['ring:0:0:0:#ffffff'];
const novelty=B.structuralNovelty(candidate,[{signatures:prior}]);
const bones=[{id:'base',parent:null,offset:[0,0,0]},{id:'end',parent:'base',offset:[1,0,0]}];
const clip={schema:'anima.clip/1',name:'fixture',duration:1,keys:[{bone:'base',t:0,rotation:[0,0,0]},{bone:'base',t:1,rotation:[0,0,45]}]};
function review(n,c,approved){if(!approved)return {state:'abstain',exec:false};try{let r=R.validateClip(c,bones);return {state:n>0?'candidate_review':'same_structure',exec:false,tip:R.forward(bones,R.sample(r,1)).end}}catch(e){return {state:'reject_invalid_clip',exec:false}}}
const p=review(novelty,clip,true),no=review(novelty,clip,false),same=review(0,clip,true),bad=review(novelty,{...clip,duration:-1},true);
const checks={novelty:novelty===1,review_virtual:p.state==='candidate_review'&&Math.abs(p.tip[0]-Math.SQRT1_2)<1e-9,rule_gate_abstains:no.state==='abstain',same_not_novel:same.state==='same_structure',invalid_clip:bad.state==='reject_invalid_clip',no_execution:[p,no,same,bad].every(r=>!r.exec)};
const rec={checks,pass_fixture:Object.values(checks).every(Boolean),novelty,p,no,same,bad,scope:'CAIN Lab novelty and ÂNIMA virtual clip direct; own declarative rule flag fixture (Fabrica graph L3-03 prior partial), no generated animation from learning, no autonomous execution, no runtime integration'};
fs.writeFileSync(__dirname+'/receipt-l3-20.json',JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
