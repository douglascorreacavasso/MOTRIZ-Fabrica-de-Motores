(()=>{
'use strict';
const catalog=[
  {
    "id": "n8n",
    "name": "n8n",
    "mode": "JSON nativo candidato",
    "url": "https://docs.n8n.io/hosting/installation/docker/",
    "steps": "Importe o JSON, associe credenciais, teste e publique após revisão."
  },
  {
    "id": "nodered",
    "name": "Node-RED",
    "mode": "JSON nativo candidato (FAQ)",
    "url": "https://nodered.org/docs/user-guide/editor/workspace/import-export",
    "steps": "Importe em nova aba, habilite, teste Inject/Debug; proteja HTTP e editor."
  },
  {
    "id": "activepieces",
    "name": "Activepieces",
    "mode": "Guia de montagem",
    "url": "https://www.activepieces.com/docs/flows/building-flows",
    "steps": "Crie trigger Webhook/Telegram, HTTP, Code, Router e resposta; configure conexões."
  },
  {
    "id": "make",
    "name": "Make",
    "mode": "Guia de montagem",
    "url": "https://help.make.com/blueprints",
    "steps": "Crie Scenario, Webhooks/Telegram, HTTP, filtros, Router e envio; exporte blueprint no Make."
  },
  {
    "id": "zapier",
    "name": "Zapier",
    "mode": "Guia de montagem",
    "url": "https://help.zapier.com/hc/en-us/articles/8496308481933-Import-and-export-Classic-Zaps-in-your-Team-or-Enterprise-account",
    "steps": "Crie Zap, Formatter, Webhooks, Filter/Paths e resposta; exportação depende do plano."
  },
  {
    "id": "pipedream",
    "name": "Pipedream",
    "mode": "Guia de montagem",
    "url": "https://pipedream.com/docs/workflows/",
    "steps": "Crie trigger HTTP, passos HTTP/Node.js, validação e resposta; configure contas e Deploy."
  },
  {
    "id": "powerautomate",
    "name": "Power Automate",
    "mode": "Guia de montagem",
    "url": "https://learn.microsoft.com/pt-br/power-automate/export-flow-solution",
    "steps": "Crie fluxo em solução Dataverse, conectores, condição e resposta; exporte pela plataforma."
  },
  {
    "id": "botpress",
    "name": "Botpress",
    "mode": "Guia / destino CCS existente",
    "url": "https://botpress.com/docs",
    "steps": "Use referência de montagem CCS e recrie blocos no editor."
  },
  {
    "id": "typebot",
    "name": "Typebot",
    "mode": "Guia / destino CCS existente",
    "url": "https://docs.typebot.io/",
    "steps": "Use CCB como referência; monte entrada, HTTP, condições e mensagens."
  },
  {
    "id": "chatwoot",
    "name": "Chatwoot",
    "mode": "Guia / destino CCS existente",
    "url": "https://www.chatwoot.com/docs/",
    "steps": "Configure inbox, webhook oficial, servidor protegido e transferência humana."
  }
];
function norm(s){return String(s??"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim().replace(/\s+/g," ")}

function normalizeCity(s,chatId){const queue=norm(s).replace(/\s*,\s*/g,",");const [city="",uf0="",country,...rest]=queue.split(",");const uf=uf0.toUpperCase(),valid=queue.length<=150&&city.length<=100&&/^[a-z][a-z .’'-]*$/.test(city)&&/[a-z]$/.test(city)&&"AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" ").includes(uf)&&rest.length===0&&(country===undefined||country==="br");return {chatId:String(chatId??""),queue:valid?`${city},${uf},BR`:queue,city,uf,geoQuery:valid?`${city},BR`:"",valid,message:queue==="/start"||queue==="/help"?"Olá! Envie Cidade,UF,BR (ex.: Curitiba,PR,BR).":"❌ Cidade não encontrada. Use o formato Cidade,UF,BR (ex.: São Paulo,SP,BR)."}}

function locate(input,res){const states={AC:"acre",AL:"alagoas",AP:"amapa",AM:"amazonas",BA:"bahia",CE:"ceara",DF:"distrito federal|federal district",ES:"espirito santo",GO:"goias",MA:"maranhao",MT:"mato grosso",MS:"mato grosso do sul",MG:"minas gerais",PA:"para",PB:"paraiba",PR:"parana",PE:"pernambuco",PI:"piaui",RJ:"rio de janeiro",RN:"rio grande do norte",RS:"rio grande do sul",RO:"rondonia",RR:"roraima",SC:"santa catarina",SP:"sao paulo",SE:"sergipe",TO:"tocantins"};const aliases=[String(input.uf).toLowerCase(),...(states[input.uf]||"").split("|")];const status=Number(res?.statusCode),body=res?.body;const rows=input.valid&&status===200&&Array.isArray(body)?body.filter(c=>c?.country==="BR"&&aliases.includes(norm(c.state).replace(/^state of |^estado d[aeo] /,""))&&[c.name,c.local_names?.pt,c.local_names?.pt_br].some(n=>norm(n)===input.city)&&Number.isFinite(c.lat)&&Math.abs(c.lat)<=90&&Number.isFinite(c.lon)&&Math.abs(c.lon)<=180):[];const unique=[...new Map(rows.map(c=>[`${c.lat.toFixed(4)},${c.lon.toFixed(4)}`,c])).values()];const c=unique.length===1?unique[0]:null;return {...input,located:!!c,lat:c?.lat,lon:c?.lon,cityName:c?.local_names?.pt_br||c?.local_names?.pt||c?.name,message:c?"":status===404||status===200&&Array.isArray(body)?"❌ Cidade não encontrada. Use o formato Cidade,UF,BR (ex.: São Paulo,SP,BR).":"⚠️ Não consegui consultar o clima agora. Tente novamente mais tarde."}}

function temperature(city,res){const b=res?.body,status=Number(res?.statusCode);const ok=city.located&&status===200&&Number(b?.cod)===200&&b?.sys?.country==="BR"&&Number.isFinite(b?.main?.temp)&&Number.isFinite(b?.coord?.lat)&&Number.isFinite(b?.coord?.lon)&&Math.abs(b.coord.lat-city.lat)<=0.01&&Math.abs(b.coord.lon-city.lon)<=0.01;return {chatId:city.chatId,ok,status,message:ok?`🌤️ A temperatura em ${city.cityName}, ${city.uf}, é de ${Math.round(b.main.temp)}°C.`:"⚠️ Não consegui consultar o clima agora. Tente novamente mais tarde."}}

function faqRows(chat){const raw=chat?.dados?.faq;if(!Array.isArray(raw)||!raw.length||raw.length>500)throw Error("Cadastre de 1 a 500 perguntas frequentes revisadas.");const rows=[],seen=new Map();for(const f of raw){if(typeof f?.pergunta!=="string"||typeof f?.resposta!=="string"||!norm(f.pergunta)||!f.resposta.trim()||f.pergunta.length>500||f.resposta.length>2500)throw Error("FAQ incompleto ou excede limite.");const a=f.resposta.trim(),q=norm(f.pergunta);if(/\b\d{6,12}:[A-Za-z0-9_-]{25,}\b|-----BEGIN .*PRIVATE KEY-----|(?:api[_ -]?key|token|senha)\s*[:=]\s*\S{8,}/i.test(f.pergunta+" "+a))throw Error("Possível credencial no FAQ. Revise os dados.");if(seen.has(q)&&seen.get(q)!==a)throw Error("Perguntas equivalentes com respostas conflitantes.");if(!seen.has(q)){seen.set(q,a);rows.push({q,a})}}return rows}

function faqReply(rows,text){return rows.find(x=>x.q===norm(text))?.a||"Não encontrei essa informação nas perguntas frequentes confirmadas. Consulte a equipe responsável."}

function lookupConfig(cfg){const url=String(cfg?.url||"").trim();const m=/^https:\/\/([a-z0-9.-]+\.[a-z]{2,})(\/[a-z0-9._~%/-]*)?$/i.exec(url);if(!m||/(?:^|\.)(?:localhost|local|internal|test|invalid)$/.test(m[1].toLowerCase())||m[1].split(".").some(x=>!x||x.startsWith("-")||x.endsWith("-")))throw Error("Use URL HTTPS pública, sem porta, parâmetros, credenciais ou fragmento.");const param=String(cfg.param||"id"),field=String(cfg.field||"status");if(!/^[A-Za-z][A-Za-z0-9_]{0,39}$/.test(param)||!/^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*){0,5}$/.test(field)||field.split(".").some(x=>["constructor","prototype","__proto__"].includes(x)))throw Error("Parâmetro ou campo JSON inválido.");return {url,param,field}}

function lookupResult(res,path){if(Number(res?.statusCode)!==200)return {ok:false,message:"Consulta indisponível."};let v=res.body;for(const k of path.split(".")){if(v===null||typeof v!=="object"||!Object.prototype.hasOwnProperty.call(v,k))return {ok:false,message:"Informação não encontrada."};v=v[k]}return ["string","number","boolean"].includes(typeof v)&&String(v).length<=500&&String(v).trim()?{ok:true,message:String(v)}:{ok:false,message:"Informação não encontrada."}}

function validateWorkflow(w){if(w.active!==false||!Array.isArray(w.nodes)||!w.nodes.length||w.nodes.length>50)throw Error("Workflow inválido ou ativo.");const names=new Set(w.nodes.map(n=>n.name)),ids=new Set(w.nodes.map(n=>n.id));if(names.size!==w.nodes.length||ids.size!==w.nodes.length)throw Error("Nós repetidos.");for(const n of w.nodes)if(n.credentials||!n.type.startsWith("n8n-nodes-base."))throw Error("Nó não permitido ou credencial incorporada.");for(const [src,c] of Object.entries(w.connections)){if(!names.has(src))throw Error("Origem inexistente.");for(const branch of c.main)for(const link of branch)if(!names.has(link.node))throw Error("Destino inexistente.")}const visited=new Set(),todo=[w.nodes[0].name];while(todo.length){const n=todo.pop();if(visited.has(n))continue;visited.add(n);for(const b of w.connections[n]?.main||[])for(const x of b)todo.push(x.node)}if(visited.size!==names.size)throw Error("Nós desconectados.");return w}

function n8nBuild(model,chat,cfg={}){const nodes=[],connections={};const id=String(chat?.id||"demo").replace(/[^A-Za-z0-9_-]/g,"").slice(0,60)||"demo";const add=(name,type,typeVersion,parameters,x,y,extra={})=>{const i=nodes.length+1;nodes.push({parameters,id:"00000000-0000-4000-8000-"+String(i).padStart(12,"0"),name,type:"n8n-nodes-base."+type,typeVersion,position:[x,y],...extra});return name};const wire=(a,b,out=0)=>{const o=connections[a]??={main:[]};while(o.main.length<=out)o.main.push([]);o.main[out].push({node:b,type:"main",index:0})};const code=(n,js,x,y)=>add(n,"code",2,{mode:"runOnceForAllItems",jsCode:js},x,y);const branch=(n,expr,x,y)=>add(n,"if",2.2,{conditions:{options:{caseSensitive:true,leftValue:"",typeValidation:"strict",version:2},conditions:[{id:"00000000-0000-4000-8000-000000000001",leftValue:expr,rightValue:"",operator:{type:"boolean",operation:"true",singleValue:true}}],combinator:"and"},options:{}},x,y);const http=(n,url,params,x,y,weather=false)=>add(n,"httpRequest",4.2,{url,sendQuery:true,queryParameters:{parameters:params.map(([name,value])=>({name,value}))},...(weather?{authentication:"genericCredentialType",genericAuthType:"httpQueryAuth"}:{}),options:{timeout:10000,redirect:{redirect:{followRedirects:false}},response:{response:{fullResponse:true,neverError:true,responseFormat:"json"}}}},x,y,{onError:"continueRegularOutput"});const send=(n,x,y)=>add(n,"telegram",1.2,{resource:"message",operation:"sendMessage",chatId:"={{ $json.chatId }}",text:"={{ $json.message }}",additionalFields:{appendAttribution:false}},x,y);const tg=()=>add("Telegram Trigger","telegramTrigger",1.2,{updates:["message"],additionalFields:{}},0,0);const webhook=()=>add("Webhook","webhook",2,{httpMethod:"POST",path:"ccs-"+id+"-"+model,responseMode:"responseNode",authentication:"headerAuth",options:{}},0,0,{webhookId:"ccs-"+id+"-"+model});const respond=(x,y)=>add("Responder JSON","respondToWebhook",1.4,{respondWith:"json",responseBody:"={{ $json }}",options:{}},x,y);
if(model==="faq-webhook"||model==="faq-telegram"){const rows=faqRows(chat),start=model==="faq-telegram"?tg():webhook(),src=model==="faq-telegram"?"row.message?.text":"row.body?.message";const proc=code("FAQ confirmada",`${norm.toString()}\n${faqReply.toString()}\nconst rows=${JSON.stringify(rows)};\nconst row=$input.first().json;return [{json:{chatId:String(row.message?.chat?.id??''),message:faqReply(rows,${src})}}];`,240,0);wire(start,proc);wire(proc,model==="faq-telegram"?send("Telegram resposta",480,0):respond(480,0))}
else if(model==="weather"){const start=tg(),set=add("Capturar queue","set",3.4,{assignments:{assignments:[{id:"queue",name:"queue",type:"string",value:"={{ String($json.message?.text ?? '') }}"},{id:"chatid",name:"chatId",type:"string",value:"={{ String($json.message?.chat?.id ?? '') }}"}]},options:{}},200,0),n=code("Normalizar entrada",`${norm.toString()}\n${normalizeCity.toString()}\nconst r=$input.first().json;return [{json:normalizeCity(r.queue,r.chatId)}];`,400,0),b=branch("Entrada válida?","={{ $json.valid }}",600,0),g=http("Geocodificação","https://api.openweathermap.org/geo/1.0/direct",[["q","={{ $json.geoQuery }}"],["limit","5"]],800,-100,true),l=code("Conferir UF",`${norm.toString()}\n${locate.toString()}\nreturn [{json:locate($('Normalizar entrada').first().json,$input.first().json)}];`,1000,-100),b2=branch("Município confirmado?","={{ $json.located }}",1200,-100),h=http("Clima por nome","https://api.openweathermap.org/data/2.5/weather",[["q","={{ $json.queue }}"],["units","metric"],["lang","pt_br"]],1400,-180,true),v=code("Validar nome",`${temperature.toString()}\nreturn [{json:temperature($('Conferir UF').first().json,$input.first().json)}];`,1600,-180),b3=branch("Temperatura por nome válida?","={{ $json.ok }}",1800,-180),retry=branch("Pode tentar coordenadas?","={{ ![401,403,429].includes($json.status) }}",2000,0),h2=http("Clima por coordenadas","https://api.openweathermap.org/data/2.5/weather",[["lat","={{ $('Conferir UF').first().json.lat }}"],["lon","={{ $('Conferir UF').first().json.lon }}"],["units","metric"],["lang","pt_br"]],2200,0,true),v2=code("Validar temperatura",`${temperature.toString()}\nreturn [{json:temperature($('Conferir UF').first().json,$input.first().json)}];`,2400,0),b4=branch("Temperatura válida?","={{ $json.ok }}",2600,0),ok=send("Telegram temperatura",2800,-180),err=send("Telegram orientação ou erro",2800,240);[[start,set],[set,n],[n,b],[b,g],[b,err,1],[g,l],[l,b2],[b2,h],[b2,err,1],[h,v],[v,b3],[b3,ok],[b3,retry,1],[retry,h2],[retry,err,1],[h2,v2],[v2,b4],[b4,ok],[b4,err,1]].forEach(x=>wire(...x))}
else if(model==="https"){const c=lookupConfig(cfg),start=webhook(),prep=code("Validar identificador","const v=$input.first().json.body?.message; const value=typeof v==='string'?v.trim():''; return [{json:{value,valid:/^[A-Za-z0-9_-]{1,100}$/.test(value),ok:false,message:'Identificador inválido.'}}];",200,0),b=branch("Identificador válido?","={{ $json.valid }}",400,0),h=http("Consultar HTTPS",c.url,[[c.param,"={{ $json.value }}"]],600,-100),v=code("Extrair campo autorizado",`${lookupResult.toString()}\nreturn [{json:lookupResult($input.first().json,${JSON.stringify(c.field)})}];`,800,-100),out=respond(1000,0);wire(start,prep);wire(prep,b);wire(b,h);wire(b,out,1);wire(h,v);wire(v,out)}
else throw Error("Modelo desconhecido");return validateWorkflow({name:"CCS "+id+" — "+model,nodes,connections,active:false,settings:{executionOrder:"v1"},pinData:{},tags:[]})}

function nodeRedBuild(chat){const rows=faqRows(chat),id=String(chat.id||"demo").replace(/[^A-Za-z0-9_-]/g,"").slice(0,60)||"demo";let hash=2166136261;for(const c of id)hash=Math.imul(hash^c.charCodeAt(0),16777619)>>>0;const k=i=>hash.toString(16).padStart(8,"0")+String(i).padStart(8,"0"),z=k(0);const func=`${norm.toString()}\n${faqReply.toString()}\nconst rows=${JSON.stringify(rows)}; const input=typeof msg.payload==='string'?msg.payload:msg.payload?.message; msg.payload={message:faqReply(rows,input)}; return msg.req?[null,msg]:[msg,null];`;return [{id:z,type:"tab",label:"CCS FAQ "+id,disabled:true,info:"Teste local; proteja endpoints antes de ativar."},{id:k(1),type:"inject",z,name:"Teste FAQ",props:[{p:"payload"}],payload:chat.dados.faq[0].pergunta,payloadType:"str",repeat:"",crontab:"",once:false,x:140,y:80,wires:[[k(3)]]},{id:k(2),type:"http in",z,name:"FAQ HTTP",url:"/ccs-"+id+"-faq",method:"post",upload:false,x:140,y:160,wires:[[k(3)]]},{id:k(3),type:"function",z,name:"FAQ confirmada",func,outputs:2,noerr:0,initialize:"",finalize:"",libs:[],x:370,y:120,wires:[[k(4)],[k(5)]]},{id:k(4),type:"debug",z,name:"Resultado de teste",active:true,tosidebar:true,console:false,complete:"payload",targetType:"msg",x:620,y:80,wires:[]},{id:k(5),type:"http response",z,name:"Responder JSON",statusCode:"",headers:{},x:620,y:160,wires:[]}]}

function guide(platform,model){const p=catalog.find(x=>x.id===platform);if(!p)throw Error("Plataforma inválida");const flow=model==="weather"?"Telegram → normalizar Cidade,UF,BR → geocodificar e conferir UF → clima → validar status e temperatura → responder ou erro.":model==="https"?"Webhook autenticado → validar identificador → GET HTTPS autorizado → extrair campo JSON permitido → responder ou erro.":"Receber mensagem → normalizar → comparar FAQ confirmada → resposta ou encaminhamento humano.";return "# CCS — "+p.name+"\n\n"+p.mode+". Este guia não é arquivo nativo nem prova de integração.\n\n"+flow+"\n\n"+p.steps+"\n\nSegurança: segredos só no cofre da plataforma; use conta de teste, autorização da empresa e dados fictícios. Não ative vários consumidores do mesmo bot. Confirme custos, licença e retenção. Documentação: "+p.url+"\n"}

function testAll(){let passed=0;const check=(x,m)=>{if(!x)throw Error(m);passed++};const fail=(fn,m)=>{let bad=false;try{fn()}catch{bad=true}check(bad,m)};const cities=[[" Curitiba , pr ","curitiba","PR"],["São Paulo,SP,BR","sao paulo","SP"],["Belo Horizonte,MG","belo horizonte","MG"],[" Brasília, df, br","brasilia","DF"],["Foz do Iguaçu,PR","foz do iguacu","PR"]];for(const [s,c,u] of cities){const v=normalizeCity(s,1);check(v.valid&&v.city===c&&v.uf===u,"cidade "+s)}for(const s of ["","São Paulo","São Paulo,XX","São Paulo,SP,US","X,PR,BR,BR","<script>,PR","123,PR","x".repeat(151)+",PR","Curitiba,PR,","Curitiba,PR\nextra"])check(!normalizeCity(s,1).valid,"entrada inválida "+s);const inp=normalizeCity("Curitiba,PR",1),row={name:"Curitiba",state:"Paraná",country:"BR",lat:-25.43,lon:-49.27},res={statusCode:200,body:[row]},c=locate(inp,res);check(c.located,"UF");check(!locate(inp,{statusCode:200,body:[{...row,state:"São Paulo"}]}).located,"UF errada");check(!locate(inp,{statusCode:200,body:[{...row,country:"US"}]}).located,"país");check(!locate(inp,{statusCode:200,body:[row,{...row,lat:-24}]}).located,"ambiguidade");check(locate(inp,{statusCode:200,body:[row,row]}).located,"deduplicação");for(const statusCode of [401,429,500,404])check(!locate(inp,{statusCode,body:[]}).located,"status geo");const b={cod:200,sys:{country:"BR"},main:{temp:24.6},coord:{lat:c.lat,lon:c.lon}};check(temperature(c,{statusCode:200,body:b}).message.includes("25°C"),"arredondamento");for(const bad of [{...b,main:{}},{...b,main:{temp:"25"}},{...b,coord:{lat:0,lon:0}},{...b,sys:{country:"US"}},{...b,cod:404}])check(!temperature(c,{statusCode:200,body:bad}).ok,"clima inválido");check(!temperature(c,{statusCode:429,body:b}).ok,"rate limit");const chat={id:"cliente1",dados:{faq:[{pergunta:"Horário?",resposta:"9h às 18h"},{pergunta:"Preço",resposta:"R$ 20"}]}};const rows=faqRows(chat);check(faqReply(rows,"  HORÁRIO? ")==="9h às 18h","faq");check(faqReply(rows,"invente").startsWith("Não encontrei"),"fallback");fail(()=>faqRows({dados:{faq:[]}}),"vazio");fail(()=>faqRows({dados:{faq:[{pergunta:"x",resposta:"token: abcdefghijklmnop"}]}}),"segredo");fail(()=>faqRows({dados:{faq:[{pergunta:"Oi",resposta:"A"},{pergunta:"oi",resposta:"B"}]}}),"conflito");for(const u of ["http://example.com","https://127.0.0.1","https://x.local","https://user:pass@example.com","https://example.com?key=1","https://example.com:444"])fail(()=>lookupConfig({url:u}),"url");check(lookupResult({statusCode:200,body:{x:{y:0}}},"x.y").message==="0","json zero");check(!lookupResult({statusCode:200,body:{x:{y:{}}}},"x.y").ok,"json objeto");check(!lookupResult({statusCode:403,body:{x:1}},"x").ok,"json 403");for(const model of ["faq-webhook","faq-telegram","weather","https"]){const w=n8nBuild(model,chat,{url:"https://example.com/orders",field:"status"});check(w.active===false,"inativo");check(w.nodes.every(n=>!n.credentials),"sem credenciais");check(JSON.parse(JSON.stringify(w)).nodes.length===w.nodes.length,"serialização");for(const n of w.nodes.filter(n=>n.type.endsWith(".if")))check(w.connections[n.name].main.length===2,"duas saídas "+n.name)}const nr=nodeRedBuild(chat);check(nr[0].disabled===true&&nr.length===6,"Node-RED");const ids=new Set(nr.map(x=>x.id));check(nr.every(n=>(n.wires||[]).flat().every(x=>ids.has(x))),"fios Node-RED");for(const p of catalog)for(const m of ["weather","https","faq-webhook"])check(guide(p.id,m).includes(p.url),"guia "+p.id);for(let i=0;i<500;i++){const uf=i%2?"PR":"SP",name="cidade"+String.fromCharCode(97+i%26),a=normalizeCity(" "+name.toUpperCase()+" , "+uf+" , BR ",i);check(a.valid&&a.chatId===String(i)&&a.queue===name+","+uf+",BR","variação "+i)}return passed}
const CCSAutomacao={catalog,norm,normalizeCity,locate,temperature,faqRows,faqReply,lookupConfig,lookupResult,validateWorkflow,n8nBuild,nodeRedBuild,guide,testAll};if(typeof module!=='undefined')module.exports=CCSAutomacao;else window.CCSAutomacao=CCSAutomacao;

})();
