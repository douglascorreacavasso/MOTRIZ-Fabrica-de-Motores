const fs=require('fs'),path=require('path'),crypto=require('crypto');
const Grafo=require('../L3-06-musa-parcial/grafo_aprendizado.cjs');
const source=path.resolve(__dirname,'../L2-25-contador-tentativas/receipt-l2-25.json');
const bytes=fs.readFileSync(source),r=JSON.parse(bytes),g=new Grafo('esfinge-fixture',{armazenamento:null});
for(const a of r.attempts){g.registrar(a.family,'fit','result',Boolean(a.candidate_pass),1,{synthetic:true},'attempt-'+a.id,'2026-01-01T00:00:00Z')}
for(const a of r.attempts){g.registrar(a.family,'fit','result',Boolean(a.candidate_pass),1,{},'attempt-'+a.id,'2026-01-01T00:00:00Z')}
const edges=Object.values(g.dados.arestas),wins=edges.reduce((s,e)=>s+e.acertos,0),losses=edges.reduce((s,e)=>s+e.erros,0);
const checks={actual_40_attempts:r.attempts.length===40,all_success_and_failure:wins===20&&losses===20,duplicate_replay_no_inflation:g.exportarMnemos().length===40,retrospective:r.audit.status_cientifico==='retrospectivo',two_families:edges.length===2};
const rec={checks,pass_fixture:Object.values(checks).every(Boolean),success:wins,failure:losses,event_count:g.exportarMnemos().length,source_receipt_sha:crypto.createHash('sha256').update(bytes).digest('hex'),scope:'CAIN Autotelic actual graph ledger over 40 prior real synthetic HEUREKA fallback attempts; no new training, no autonomous scientific inference, retrospective MRC preserved, no promotion'};
fs.writeFileSync(__dirname+'/receipt-l3-08.json',JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
