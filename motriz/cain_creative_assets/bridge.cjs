const fs=require('node:fs'),crypto=require('node:crypto');
const R=require('./cain/R19/engine/contract.js');
const canon=x=>x===null||typeof x!=='object'?x:Array.isArray(x)?x.map(canon):Object.fromEntries(Object.keys(x).sort().map(k=>[k,canon(x[k])]));
const sha=x=>crypto.createHash('sha256').update(JSON.stringify(x)).digest('hex');
function ev(a,r){if(a.op==='var')return(r>>a.i)&1;if(a.op==='const')return a.v;if(a.op==='nand')return 1-(ev(a.a,r)&ev(a.b,r));throw Error('opcode')}
try {
 const input=JSON.parse(fs.readFileSync(0,'utf8'));
 if(!['prepare','learn'].includes(input.action)||typeof input.id!=='string'||input.id.length>100||![128,136,192,204].includes(input.mask))throw Error('typed contract');
 const c=R.create(input.memory||{}),examples=Array.from({length:8},(_,row)=>({row,value:(input.mask>>row)&1}));
 const q={version:2,id:input.id,goal:'metacriar',context:{n:3,examples},constraints:{budget:100000,maxNodes:31}},out=c.request(q);
 const alt=(out.alternatives||[]).find(a=>a.ast&&examples.every(e=>ev(a.ast,e.row)===e.value));
 if(!alt)throw Error('CAIN abstained: no verified complete gate');
 const evidence={domain:'finite_boolean',rows:examples},receipt=sha({id:input.id,evidence,ast:alt.ast,fixture_receipt:input.fixture_receipt||null});
 let learned=false;let memory;
 if(input.action==='learn'){
  if(typeof input.fixture_receipt!=='string'||!/^[a-f0-9]{64}$/.test(input.fixture_receipt)||JSON.stringify(canon(input.ast))!==JSON.stringify(canon(alt.ast)))throw Error('independent receipt required');
  memory=c.feedback(out.ticket,[{id:alt.id,ok:true,receipt,proof:evidence}]);learned=true
 }
 console.log(JSON.stringify({ok:true,ast:alt.ast,method:out.method,strategy:out.strategy,used:out.used,method_program:out.method_program,examples,receipt,learned,memory}));
}catch(e){console.log(JSON.stringify({ok:false,error:String(e.message).slice(0,200)}));process.exitCode=1}
