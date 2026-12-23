const fs=require('fs'),crypto=require('crypto'),D=require('./dialogue.cjs');
const base={format:'ccs.dialogue',version:1,id:'fixture',title:'Synthetic library menu',entry:'start',nodes:[{id:'start',kind:'menu',text:'Choose a section',choices:[{label:'Index',aliases:['index'],target:'end'}]},{id:'end',kind:'end',text:'Section list'}]};
function accepts(f){try{D.validate(f);return true}catch(e){return false}}
const invalid=structuredClone(base);invalid.nodes[0].choices[0].target='missing';
const dup=structuredClone(base);dup.nodes.push(dup.nodes[1]);
const changed=structuredClone(base);changed.nodes[1].text='Different list';
const compare=D.compare(base,changed);
const checks={valid_fixture:accepts(base),dangling_reject:!accepts(invalid),duplicate_reject:!accepts(dup),structural_diff:compare.changed.includes('end')&&compare.changed.length===1};
const rec={checks,pass_fixture:Object.values(checks).every(Boolean),compare,source_sha:crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/dialogue.cjs')).digest('hex'),scope:'CCS actual static dialogue schema and structural diff only, neutral synthetic menu. Fabrica graph L3-03 prior partial; PERSUAS rejected no execution or targeting, no conversation generation, persuasion, human data or publish'};
fs.writeFileSync(__dirname+'/receipt-l3-15.json',JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
