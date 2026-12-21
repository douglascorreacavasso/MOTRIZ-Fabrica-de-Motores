(()=>{'use strict';
function inspect(kind,doc,X){
 const object=v=>v&&typeof v==="object"&&!Array.isArray(v),graph=v=>object(v)&&Array.isArray(v.nodes)&&Array.isArray(v.edges),text=v=>typeof v==="string"&&v.length>0&&v.length<=500, fail=m=>{throw Error(m)}, rows=[],edges=[],warnings=[],deps=new Set();let version=null,shape="",nested=null;
 function node(id,type,label,dependency,group=""){if(!text(id)||!text(type))fail("Nó sem identificador ou tipo reconhecível.");if(rows.length>=1000)fail("Limite de 1.000 nós.");rows.push({id,type,label:String(label||type).slice(0,150),group,dependency:dependency||null});if(dependency)deps.add(dependency)}
 function edge(source,target,label=""){if(!text(source)||!text(target))fail("Conexão inválida.");if(edges.length>=10000)fail("Limite de conexões.");edges.push({source,target,label:String(label).slice(0,150)})}
 let g;
 if(kind==="activepieces"){
 if(!object(doc))fail("Esperado objeto Activepieces.");
 let flows;if(Array.isArray(doc.flows)){flows=doc.flows;shape="template-flows"}else if(object(doc.template)&&object(doc.template.trigger)){flows=[doc.template];shape="template"}else if(object(doc.trigger)){flows=[doc];shape="flow"}else if(object(doc.version)&&object(doc.version.trigger)){flows=[doc.version];shape="flow-version"}else fail("Estrutura Activepieces não reconhecida.");
 if(!flows.length||flows.length>50)fail("Quantidade de fluxos inválida.");
 for(const [i,f] of flows.entries()){if(!object(f?.trigger)||!["PIECE_TRIGGER","EMPTY"].includes(f.trigger.type))fail("Gatilho Activepieces não reconhecido.");const group="fluxo_"+(i+1),prefix=group+":",ids=new Set();version=version||f.schemaVersion||null;
 function step(s,prev=null,port="",depth=0){if(s===null||s===undefined)return;if(!object(s)||depth>40||!text(s.name)||!text(s.type))fail("Ação Activepieces inválida.");const id=prefix+s.name;if(ids.has(id))fail("Ação duplicada: "+id);ids.add(id);const d=object(s.settings)?s.settings:{};node(id,s.type,s.displayName,typeof d.pieceName==="string"?d.pieceName+(d.pieceVersion?" @ "+String(d.pieceVersion):""):null,group);if(prev)edge(prev,id,port);
 if(s.nextAction)step(s.nextAction,id,"next",depth+1);
 for(const k of ["firstLoopAction","onSuccessAction","onFailureAction"]){if(s[k])step(s[k],id,k,depth+1)}
 if(s.children!==undefined){if(!Array.isArray(s.children))fail("Ramificações inválidas.");s.children.forEach((b,j)=>step(b,id,"branch "+(j+1),depth+1))}
 if(s.branches!==undefined){if(!Array.isArray(s.branches))fail("Ramificações inválidas.");s.branches.forEach((b,j)=>{if(!object(b))fail("Ramo inválido.");if(b.type&&b.name)step(b,id,"branch "+(j+1),depth+1);else if(b.firstAction)step(b.firstAction,id,"branch "+(j+1),depth+1);else if(b.nextAction)step(b.nextAction,id,"branch "+(j+1),depth+1);else warnings.push("Ramo sem ação reconhecida: "+id)})}
 }
 step(f.trigger);}
 warnings.push("Árvore de ações: expressões, ramificações não reconhecidas, tabelas e conexões precisam de revisão no Activepieces.");
 if(Array.isArray(doc.pieces))for(const d of doc.pieces)if(typeof d==="string")deps.add(d);
 }else{
 if(kind==="dify"){if(doc?.kind!=="app"||!object(doc.app)||!graph(doc.workflow?.graph))fail("Esperado DSL Dify app com workflow.graph.");g=doc.workflow.graph;shape="app.workflow.graph";version=doc.version??null;if(Array.isArray(doc.dependencies))warnings.push("Dependências Dify declaradas: "+doc.dependencies.length+"; verificar plugins e versões no destino.");}
 else if(kind==="langflow"){if(!graph(doc?.data))fail("Esperado Langflow JSON com data.nodes/data.edges.");g=doc.data;shape="data";version=doc.last_tested_version||doc.data.last_tested_version||null;}
 else if(kind==="flowise"){if(graph(doc)){g=doc;shape="nodes/edges"}else if(typeof doc?.flowData==="string"){nested=X.parse(doc.flowData);if(!graph(nested))fail("flowData inválido.");g=nested;shape="flowData"}else fail("Esperado Flowise chatflow/agentflow JSON.");version=doc.version??null;}
 else fail("Plataforma não suportada.");
 if(g.nodes.length<1||g.nodes.length>1000||g.edges.length>10000)fail("Quantidade de nós/conexões fora dos limites.");
 for(const n of g.nodes){if(!object(n)||!object(n.data))fail("Nó sem data.");const d=n.data,id=n.id||d.id;let t,dep;if(kind==="dify"){t=d.type;dep=typeof d.provider_id==="string"?d.provider_id:typeof d.model?.provider==="string"?d.model.provider:null;}else if(kind==="langflow"){t=d.type||d.node?.name;dep=typeof d.node?.name==="string"?d.node.name:null;}else{t=d.name||d.type;dep=typeof d.name==="string"?d.name:null;}node(id,t,d.title||d.display_name||d.label||d.node?.display_name,dep);}
 for(const e of g.edges){if(!object(e))fail("Conexão inválida.");edge(e.source||e.data?.sourceHandle?.id,e.target||e.data?.targetHandle?.id,e.sourceHandle||"")}
 }
 const ids=new Set(rows.map(r=>r.id));if(ids.size!==rows.length)warnings.push("IDs de nós repetidos.");
 for(const e of edges)if(!ids.has(e.source)||!ids.has(e.target))warnings.push("Conexão com referência ausente: "+e.source+" → "+e.target);
 const secret=[...X.audit(doc),...(nested?X.audit(nested):[])];
 function scan(v,path="$"){if(!v||typeof v!=="object")return;for(const [k,z] of Object.entries(v)){if(z!==null&&z!==""&&z!==false&&!(typeof z==="object"&&Object.keys(z).length===0)&&(/^(?:apiKey|api_key|credentialId|credential_id|connectionId|connection_id|encryptedData|accessToken|refreshToken|clientSecret|sampleData|executionData)$/i.test(k)||((/^(?:api[_ -]?key|token|password|secret|credential)$/i.test(String(v.name||"")))&&k==="value")))secret.push(path+"."+k+" — possível credencial/dados de execução");if(typeof z==="object")scan(z,path+"."+k)}}
 scan(doc);if(nested)scan(nested,"$.flowData");
 const risky=rows.filter(n=>/agent|llm|model|code|script|function|http|webhook|tool|mcp|knowledge|retriev|database|sql|exec/i.test(n.type)).map(n=>n.id);
 const isolated=rows.filter(n=>!edges.some(e=>e.source===n.id||e.target===n.id)).map(n=>n.id);
 return {kind,shape,version,rows,edges,warnings:[...new Set(warnings)].slice(0,300),dependencies:[...deps].sort(),secrets:[...new Set(secret)].slice(0,100),risky,isolated,conversion:{automatic:false,reason:"Não há mapeamento semântico validado para este formato. Preserve nós e conexões na origem.",unmapped:rows.map(n=>n.id)}}
}

function revision(kind,doc,X,edits={}){
 const r=inspect(kind,doc,X);if(r.secrets.length)throw Error("Remova referências de credenciais, segredos e dados de execução na origem.");
 const y=JSON.parse(JSON.stringify(doc));const title=String(edits.title||"").trim();if(title.length>150||/[\u0000-\u001f]/.test(title))throw Error("Título inválido.");
 if(title){if(kind==="dify")y.app.name=title;else if(kind==="activepieces"){if(r.shape==="template-flows")y.name=title;else if(r.shape==="template")y.template.displayName=title;else if(r.shape==="flow-version")y.version.displayName=title;else y.displayName=title;}else if(kind==="langflow"||r.shape==="flowData")y.name=title;else throw Error("Este formato Flowise não tem título nativo confirmado.");}
 if(edits.node!==undefined&&edits.node!==""){
 if(kind==="activepieces")throw Error("Posição não editável nesta estrutura Activepieces.");
 const x=Number(edits.x),z=Number(edits.y);if(!Number.isFinite(x)||!Number.isFinite(z)||Math.abs(x)>100000||Math.abs(z)>100000)throw Error("Coordenadas inválidas.");
 const g=kind==="dify"?y.workflow.graph:kind==="langflow"?y.data:r.shape==="flowData"?X.parse(y.flowData):y;
 const matches=g.nodes.filter(n=>(n.id||n.data?.id)===edits.node);if(matches.length!==1||!matches[0].position||typeof matches[0].position!=="object")throw Error("Nó sem posição única editável.");
 matches[0].position={...matches[0].position,x,y:z};if(r.shape==="flowData")y.flowData=JSON.stringify(g);
 }
 const final=inspect(kind,y,X);if(final.secrets.length)throw Error("Possíveis segredos na revisão.");return y
}

function compare(kind,a,b,X){
 const l=inspect(kind,a,X),r=inspect(kind,b,X),left=new Map(l.rows.map(n=>[n.id,n])),right=new Map(r.rows.map(n=>[n.id,n]));if(left.size!==l.rows.length||right.size!==r.rows.length)throw Error("IDs duplicados impedem comparação.");
 const ek=e=>JSON.stringify([e.source,e.target,e.label]),le=new Set(l.edges.map(ek)),re=new Set(r.edges.map(ek));return {added:r.rows.filter(n=>!left.has(n.id)).map(n=>n.id),removed:l.rows.filter(n=>!right.has(n.id)).map(n=>n.id),inventoryChanged:r.rows.filter(n=>left.has(n.id)&&JSON.stringify(n)!==JSON.stringify(left.get(n.id))).map(n=>n.id),connectionsAdded:[...re].filter(e=>!le.has(e)).map(JSON.parse),connectionsRemoved:[...le].filter(e=>!re.has(e)).map(JSON.parse),dependencyAdded:r.dependencies.filter(x=>!l.dependencies.includes(x)),dependencyRemoved:l.dependencies.filter(x=>!r.dependencies.includes(x)),note:"Compara inventário e conexões; não certifica equivalência de parâmetros, código ou comportamento."}
}

function sample(kind){
 const e={source:"start",target:"end",id:"e1"},p={x:0,y:0};
 if(kind==="activepieces")return {name:"Exemplo fictício",flows:[{displayName:"Exemplo",schemaVersion:"demo",trigger:{name:"trigger",type:"PIECE_TRIGGER",displayName:"Entrada",settings:{pieceName:"@activepieces/piece-webhook",pieceVersion:"0.0.0"},nextAction:{name:"step_1",type:"CODE",displayName:"Processar",settings:{},nextAction:null}}}],pieces:["@activepieces/piece-webhook"]};
 if(kind==="dify")return {kind:"app",version:"demo",app:{name:"Exemplo",mode:"workflow"},workflow:{graph:{nodes:[{id:"start",position:p,data:{type:"start",title:"Entrada"}},{id:"end",position:{x:300,y:0},data:{type:"end",title:"Saída"}}],edges:[e]}}};
 if(kind==="langflow")return {name:"Exemplo",data:{nodes:[{id:"start",position:p,data:{type:"ChatInput",node:{display_name:"Entrada"}}},{id:"end",position:{x:300,y:0},data:{type:"ChatOutput",node:{display_name:"Saída"}}}],edges:[e]}};
 if(kind==="flowise")return {nodes:[{id:"start",position:p,data:{name:"startAgentflow",label:"Entrada"}},{id:"end",position:{x:300,y:0},data:{name:"directReplyAgentflow",label:"Saída"}}],edges:[e]};
 throw Error("Plataforma inválida.");
}
const api={inspect,revision,compare,sample};if(typeof module!=='undefined')module.exports=api;else window.CCSImportadores=api;})();
