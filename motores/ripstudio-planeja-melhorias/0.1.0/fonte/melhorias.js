"use strict";
/* Modo Melhorias — análise de código, sugestões de teste, auto-teste, estresse e aulas com pontos.
   Módulo puro com persistência por adaptador (io.read/io.write). */
function createMelhorias(io){
 const MAX_HIST=200;
 if(!io||typeof io.read!=="function"||typeof io.write!=="function")throw Error("Adaptador de persistência necessário (read/write)");
 const empty=()=>({schema:"rip-pontos/1",pontos:0,historico:[]});
 function restore(raw){
  if(!raw||raw.schema!=="rip-pontos/1"||!Number.isSafeInteger(raw.pontos)||raw.pontos<0||raw.pontos>1000000||!Array.isArray(raw.historico)||raw.historico.length>MAX_HIST)throw Error("Estado de pontos inválido");
  const historico=raw.historico.map(h=>{
   if(!h||typeof h.motivo!=="string"||!h.motivo.trim()||h.motivo.length>120||!Number.isSafeInteger(h.pontos)||h.pontos<=0||h.pontos>1000||!Number.isSafeInteger(h.at)||h.at<0)throw Error("Lançamento de pontos inválido");
   return {motivo:h.motivo.slice(0,120),pontos:h.pontos,at:h.at};
  });
  return {schema:"rip-pontos/1",pontos:raw.pontos,historico};
 }
 function load(){
  let raw=null;
  try{raw=io.read();}catch(e){raw=null;}
  if(raw===null||raw===undefined)return empty();
  try{return restore(raw);}catch(e){return empty();}
 }
 function nivel(p){return Math.floor(p/100)+1;}
 function addPoints(motivo,qtd,at){
  const m=typeof motivo==="string"?motivo.trim():"";
  if(!m||m.length>120)throw Error("Motivo inválido");
  if(!Number.isSafeInteger(qtd)||qtd<=0||qtd>1000)throw Error("Pontos inválidos (1–1000)");
  if(!Number.isSafeInteger(at)||at<0)throw Error("Data inválida");
  const st=load();
  st.pontos+=qtd;
  st.historico.push({motivo:m,pontos:qtd,at});
  while(st.historico.length>MAX_HIST)st.historico.shift();
  io.write(st);
  return {pontos:st.pontos,nivel:nivel(st.pontos)};
 }
 const AULAS=[
  {id:"guardas",titulo:"Cláusulas de guarda",pontos:50,passos:["troque ifs aninhados por return cedo","valide a entrada na primeira linha de cada função","rode o auto-teste depois de refatorar"]},
  {id:"limites",titulo:"Validação de limites",pontos:40,passos:["defina um MAX para cada coleção","rejeite acima do limite com erro claro","adicione um caso de teste exatamente no limite"]},
  {id:"estresse",titulo:"Teste de estresse",pontos:60,passos:["escolha a função mais executada do programa","rode milhares de repetições com orçamento de tempo","investigue qualquer degradação acima de 2x"]},
  {id:"duplicacao",titulo:"Remover duplicação",pontos:45,passos:["liste os trechos repetidos na análise","extraia uma função única e reutilize","rode a suíte completa para garantir que nada quebrou"]}
 ];
 function aulas(){return AULAS.map(a=>({id:a.id,titulo:a.titulo,pontos:a.pontos,passos:a.passos.slice()}));}
 function completarAula(id,at){
  const a=AULAS.find(x=>x.id===id);
  if(!a)throw Error("Aula não localizada");
  if(!Number.isSafeInteger(at)||at<0)throw Error("Data inválida");
  const st=load();
  if(st.historico.some(h=>h.motivo.startsWith("aula:"+a.id+" ")))throw Error("Aula já concluída");
  return addPoints("aula:"+a.id+" "+a.titulo,a.pontos,at);
 }
 function aulaConcluida(id){
  const a=AULAS.find(x=>x.id===id);
  if(!a)return false;
  return load().historico.some(h=>h.motivo.startsWith("aula:"+a.id+" "));
 }
 /* ---- análise estática ---- */
 function analyze(code){
  if(typeof code!=="string"||!code.trim())throw Error("Código necessário (texto)");
  if(code.length>1000000)throw Error("Código acima do limite (1 MB)");
  const lines=code.split("\n");
  const f=[];
  const push=(regra,severidade,msg,linha,sugestao)=>f.push({regra,severidade,msg,linha,sugestao});
  if(!/^["']use strict["']/.test(lines[0]||""))push("strict","info","arquivo sem \"use strict\" no topo",1,'adicione "use strict"; na primeira linha');
  lines.forEach((l,i)=>{
   const n=i+1;
   if(/\bvar\s+[A-Za-z_$]/.test(l))push("var","media","uso de var (escopo de função)",n,"troque por let ou const");
   if(/[^=!<>]==[^=]/.test(l))push("igual-frouxo","media","comparação frouxa ==",n,"use === ou !==");
   if(l.length>120)push("linha-longa","info","linha com "+l.length+" caracteres",n,"quebre a linha em partes menores");
   if(/(TODO|FIXME|XXX)\b/.test(l))push("pendente","info","marcação TODO/FIXME",n,"resolva ou registre como pergunta no grafo");
  });
  let inFn=false,prof=0,maxProf=0,fnStart=0,fnLen=0,fnName="";
  for(let i=0;i<lines.length;i++){
   const l=lines[i];
   if(!inFn&&/function\s+([A-Za-z_$][\w$]*)?\s*\(|=>\s*\{/.test(l)){
    inFn=true;prof=0;maxProf=0;fnStart=i+1;fnLen=0;
    const m=l.match(/function\s+([A-Za-z_$][\w$]*)?/);
    fnName=m&&m[1]?m[1]:"(anônima)";
   }
   if(inFn){
    fnLen++;
    for(const ch of l){
     if(ch==="{"){prof++;if(prof>maxProf)maxProf=prof;}
     else if(ch==="}")prof--;
    }
    if(prof<=0){
     if(fnLen>40)push("funcao-longa","alta","função "+fnName+" com "+fnLen+" linhas (linha "+fnStart+")",fnStart,"divida em funções menores, uma responsabilidade cada");
     if(maxProf>4)push("profundidade","alta","aninhamento de "+maxProf+" níveis em "+fnName,fnStart,"use cláusulas de guarda e return cedo");
     inFn=false;
    }
   }
  }
  const sig=new Map();
  for(const l of lines){const t=l.trim();if(t.length>12)sig.set(t,(sig.get(t)||0)+1);}
  for(const [t,c] of sig)if(c>=3)push("duplicacao","media","linha repetida "+c+"x: "+t.slice(0,60),0,"extraia em uma função reutilizável");
  return f;
 }
 function nota(code){
  const f=analyze(code);
  let n=100;
  for(const x of f){if(x.severidade==="alta")n-=8;else if(x.severidade==="media")n-=3;else n-=1;}
  return Math.max(0,n);
 }
 function suggestTests(code){
  if(typeof code!=="string"||!code.trim())throw Error("Código necessário (texto)");
  const names=new Set();
  const re1=/function\s+([A-Za-z_$][\w$]*)\s*\(/g;let m;
  while((m=re1.exec(code))&&names.size<20)names.add(m[1]);
  const re2=/(?:const|let)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>/g;
  while((m=re2.exec(code))&&names.size<20)names.add(m[1]);
  const casos=["caminho feliz: entrada válida devolve o resultado esperado","borda: entrada vazia/nula deve rejeitar com erro claro","limite: o maior valor aceito funciona e maior+1 rejeita","tipo errado: rejeita sem efeito colateral"];
  return [...names].map(fn=>({fn,casos:casos.slice()}));
 }
 /* ---- estresse e auto-teste ---- */
 function stress(fn,opts={}){
  if(typeof fn!=="function")throw Error("Função necessária para o estresse");
  if(opts===null||typeof opts!=="object"||Array.isArray(opts))throw Error("Opções inválidas");
  const runs=opts.repetitions===undefined?100:opts.repetitions;
  if(!Number.isSafeInteger(runs)||runs<1||runs>1000000)throw Error("Repetições inválidas (1–1000000)");
  const budget=opts.budgetMs;
  if(budget!==undefined&&(!Number.isSafeInteger(budget)||budget<=0))throw Error("Orçamento de tempo inválido");
  const t0=Date.now();
  const half=Math.ceil(runs/2);
  for(let i=0;i<half;i++){try{fn(i);}catch(e){return {ok:false,runs:i+1,totalMs:Date.now()-t0,erro:String(e.message)};}}
  const t1=Date.now();
  for(let i=half;i<runs;i++){try{fn(i);}catch(e){return {ok:false,runs:i+1,totalMs:Date.now()-t1,erro:String(e.message)};}}
  const t2=Date.now();
  const total=t2-t0,first=t1-t0,second=t2-t1;
  const degradacao=first<5||second<5?null:Math.round(second/Math.max(first,1)*100)/100;
  const ok=(budget===undefined||total<=budget)&&(degradacao===null||degradacao<=2);
  return {ok,runs,totalMs:total,avgMs:Math.round(total/Math.max(runs,1)*1000)/1000,degradacao,budgetMs:budget||null};
 }
 function selfTest(tests){
  if(!Array.isArray(tests)||!tests.length)throw Error("Lista de testes necessária");
  if(tests.length>1000)throw Error("Muitos testes (máx 1000)");
  let passou=0;const falhas=[];
  for(const t of tests){
   if(!t||typeof t.name!=="string"||!t.name.trim()||typeof t.fn!=="function")throw Error("Teste inválido (nome + função)");
   try{if(t.fn()===false)throw Error("resultado inesperado");passou++;}
   catch(e){falhas.push({name:t.name,error:String(e.message)});}
  }
  return {total:tests.length,passou,falhou:falhas.length,falhas,ok:falhas.length===0};
 }
 return {analyze,nota,suggestTests,stress,selfTest,addPoints,completarAula,aulaConcluida,aulas,nivel,load,restore,empty,MAX_HIST};
}
if(typeof module!=="undefined"&&module.exports)module.exports=createMelhorias;else globalThis.RIPMelhorias=createMelhorias;
