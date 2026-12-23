const fs=require('fs');require('./lexer.cjs');const L=globalThis.SQLLex;
const tokens=L.significativos(L.tokenizar('SELECT a FROM fixture WHERE a = 2'));
function save(i,c,scope){const r={id:'L5-'+i,checks:c,pass_fixture:Object.values(c).every(Boolean),scope,consumer_modified:false};fs.writeFileSync(__dirname+'/receipt-l5-'+i+'-specific.json',JSON.stringify(r,null,2));console.log(JSON.stringify(r))}
save('20',{select:tokens.some(t=>String(t.v).toUpperCase()==='SELECT'),fixture:tokens.some(t=>t.v==='fixture')},'actual NexSQL lexical tokens only, no query execution or DB access, consumer unchanged');
const W=require('./split.cjs'),fold=W.plan(60);let bad=false;try{W.plan(12)}catch(e){bad=true}
save('26',{chronological:fold.every(x=>x.train_end===x.test_start&&x.test_start<x.test_end),short_reject:bad},'pure chronological index plan from Pregao, no records/instruments/prices/trades or advice');
const B=require('../L3-06-musa-parcial/brain.js');save('32',{novelty_same:B.structuralNovelty(['sphere:1:2:3:#000000'],[{signatures:['sphere:1:2:3:#ffffff']}])===0},'CAIN pure novelty synthetic shape, no autonomous creation or model; GÊNESIS/MORFOGÊNESE blockers remain');
