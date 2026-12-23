const fs=require('fs'),crypto=require('crypto'),core=require('./rip-core.cjs');
const g={nodes:[{id:'a',kind:'constant',value:8},{id:'b',kind:'constant',value:3},{id:'m',kind:'multiply'},{id:'o',kind:'output'}],edges:[{from:'a',to:'m',port:'a'},{from:'b',to:'m',port:'b'},{from:'m',to:'o',port:'a'}]};
function rejects(g){try{core.execute(g);return false}catch(e){return true}}
const ok=core.execute(g);const draft=core.project({schema:'rip-project/1',graph:g,cells:[],code:''});
const rerun=core.execute(JSON.parse(JSON.stringify(draft)).graph);
const cycle=structuredClone(g);cycle.edges[0].from='o';
const zero=structuredClone(g);zero.nodes[1].value=0;zero.nodes[2].kind='divide';
const missing=structuredClone(g);missing.edges.pop();
const duplicate=structuredClone(g);duplicate.edges.push({from:'a',to:'m',port:'b'});
const html=core.exportHtml([{x:0,y:0,w:25,h:25,text:'<example>',color:'#abcdef'}]);
const checks={numeric:ok.outputs[0].value===24,trace_complete:ok.trace.length===4,version_roundtrip:JSON.stringify(ok)===JSON.stringify(rerun),cycle_reject:rejects(cycle),zero_reject:rejects(zero),missing_reject:rejects(missing),duplicate_port_reject:rejects(duplicate),escaped_static_text:html.includes('&lt;example&gt;')&&!html.includes('<example>')};
const rec={checks,pass_fixture:Object.values(checks).every(Boolean),source_sha:crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/rip-core.cjs')).digest('hex'),trace:ok.trace,scope:'RIP actual scalar graph core and static HTML escaped text; synthetic recipe only, no shell/installation/updater/browser/automation, no MOTRIZ native integration'};
fs.writeFileSync(__dirname+'/receipt-l2-20.json',JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
