const fs=require('fs'),vm=require('vm'),crypto=require('crypto'),src=fs.readFileSync(__dirname+'/suggest-source.js','utf8');
const edges=[{acao:'exercise-a',acertos:4,erros:0},{acao:'exercise-b',acertos:1,erros:3}];
const ctx=vm.createContext({grafoUso:()=>({arestas:()=>edges}),JOGOS:{'exercise-a':{nome:'A'},'exercise-b':{nome:'B'}}});
vm.runInContext(src,ctx,{timeout:100});const out=vm.runInContext('grafoSugerir()',ctx,{timeout:100});
const result={checks:{worst_first:out[0].jogo==='exercise-b',counts:out[0].bem===1&&out[0].vezes===4},suggestion:out[0].jogo,source_sha:crypto.createHash('sha256').update(src).digest('hex')};
fs.writeFileSync(__dirname+'/suggestion.json',JSON.stringify(result));console.log(JSON.stringify(result));
