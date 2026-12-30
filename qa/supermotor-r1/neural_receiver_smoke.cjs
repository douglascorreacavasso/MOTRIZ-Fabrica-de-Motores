"use strict";
const {ReceiverNeural,digest}=require(require("node:path").resolve(process.argv[3]||"./receiver-neural.cjs"));
const lab=require(require('node:path').resolve(process.argv[2]));
const features=["authorized","unprotected","hash-consensus","runtime-proof","factory-completeness","non-regression","needs-action","independent-cases"];
const ledger=new Map(),training=[],holdout=[];
const oracle=x=>x[0]===1&&x[1]===1&&x[2]===1&&x[3]===1&&x[4]===1&&x[5]===1&&x[6]===1&&x[7]>0?1:0;
function caseFor(i,offset){
 const valid=(i%2)===0;let x=[1,1,1,1,1,1,1,((i*17+offset)%97+1)/100];
 if(!valid){const k=(i*13+offset)%7;x[k]=0;if(i%5===0)x[(k+2)%7]=0;}
 const y=oracle(x);return {x,y};
}
for(let i=0;i<100;i++){
 const {x,y}=caseFor(i,7),row={cycle:Math.floor(i/10),x,y,receipt:digest({kind:"synthetic-independent-oracle",i,x,y})};ledger.set(row.receipt,row);training.push(row);
}
for(let i=0;i<40;i++)holdout.push(caseFor(i+100,53));
const verify=e=>{const q=ledger.get(e.receipt);return !!q&&q.cycle===e.cycle&&q.y===e.y&&JSON.stringify(q.x)===JSON.stringify(e.x);};
const model=new ReceiverNeural(lab,{receiver:"motriz",project:"inventory-routing-r1",features,verify,seed:17});
training.forEach(e=>model.observe({...e,receiver:model.receiver,project:model.project,schema:model.schema}));
const before=model.export();let report=model.train(),saved=model.export();
const restored=new ReceiverNeural(lab,{receiver:"motriz",project:"inventory-routing-r1",features,verify,seed:17,saved});
if(restored.export().sha!==saved.sha)throw Error("restore drift");
let rejection=false;try{model.observe({...training[0],receipt:"f".repeat(64),receiver:model.receiver,project:model.project,schema:model.schema})}catch(e){rejection=true}
if(!rejection)throw Error("forged receipt accepted");
let evaluated=0,correct=0,fp=0,fn=0;
for(const e of holdout){const s=restored.score(e.x);if(s.status==="consultative"){evaluated++;const y=s.probability>=.5?1:0;correct+=Number(y===e.y);fp+=Number(y===1&&e.y===0);fn+=Number(y===0&&e.y===1)}}
const baseline=holdout.length;
console.log(JSON.stringify({source:"CAIN original laboratory MLP + MOTRIZ ReceiverNeural candidate",training_fixtures:training.length,cycles:10,holdout_independent:holdout.length,internal_training:report,snapshot_integrity_replay:true,forged_receipt_refused:rejection,external:{evaluated,correct,false_positive:fp,false_negative:fn,baseline_rule_correct:baseline},adopted:false,reason:"Synthetic receipts only; deterministic safety gate optimal on fixture. Model never writes live weights or replaces gate.",saved_sha:saved.sha,initial_sha:before.initial_sha}));
