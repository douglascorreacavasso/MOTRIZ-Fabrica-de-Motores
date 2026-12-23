const fs=require('fs'),crypto=require('crypto'),C=require('../L2-20-forja/rip-core.cjs');
const g={nodes:[{id:'a',kind:'constant',value:2},{id:'b',kind:'constant',value:3},{id:'m',kind:'multiply'},{id:'o',kind:'output'}],edges:[{from:'a',to:'m',port:'a'},{from:'b',to:'m',port:'b'},{from:'m',to:'o',port:'a'}]};
const malformed=structuredClone(g);malformed.edges.pop();let blocked=false;try{C.execute(malformed)}catch(e){blocked=true}
const saved=JSON.stringify(g),digest=crypto.createHash('sha256').update(saved).digest('hex'),out=C.execute(g);
const sup=JSON.parse(fs.readFileSync(__dirname+'/../L2-18-supervisor/receipt-l2-18.json'));const vig=JSON.parse(fs.readFileSync(__dirname+'/../L2-19-vigia/receipt-l2-19.json'));
const checks={valid_toy:out.outputs[0].value===6,malformed_reject:blocked,input_preserved:digest===crypto.createHash('sha256').update(JSON.stringify(g)).digest('hex'),supervisor_missing_pending:sup.negative.pending.length===2,vigia_only_review:vig.slow.alert_for_review&&!vig.clean.fully_approved};
const rec={id:'L4-10',checks,pass_fixture:Object.values(checks).every(Boolean),scope:'actual RIP scalar toy graph validation only, prior Supervisor/VIGIA evidence; no automatic repair, file edits or execution of arbitrary code, MRC/MRCF integration not proven'};
fs.writeFileSync(__dirname+'/receipt-l4-10-specific.json',JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
