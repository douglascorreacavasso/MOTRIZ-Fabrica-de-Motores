"use strict";
function createCore(){
 const kinds=Object.freeze({constant:[],add:["a","b"],multiply:["a","b"],concat:["a","b"],upper:["a"],equals:["a","b"],subtract:["a","b"],divide:["a","b"],modulo:["a","b"],greater:["a","b"],less:["a","b"],and:["a","b"],or:["a","b"],not:["a"],lower:["a"],trim:["a"],length:["a"],choose:["a","b","c"],number:["a"],text:["a"],output:["a"]});
 const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
 const scalar=x=>x===null||typeof x==="boolean"||typeof x==="string"&&x.length<=100000||typeof x==="number"&&Number.isFinite(x);
 function validate(g){
  if(!g||!Array.isArray(g.nodes)||!Array.isArray(g.edges)||g.nodes.length>200||g.edges.length>400)throw Error("Grafo inválido ou limite excedido");
  const nodes=new Map(),incoming=new Map(),outgoing=new Map(),indegree=new Map();
  for(const n of g.nodes){
   if(!n||typeof n.id!=="string"||! /^[a-zA-Z0-9_-]{1,64}$/.test(n.id)||nodes.has(n.id)||!own(kinds,n.kind))throw Error("Nó inválido ou duplicado");
   if(n.kind==="constant"&&!scalar(n.value))throw Error("Constante precisa ser escalar JSON");
   nodes.set(n.id,n);incoming.set(n.id,new Map());outgoing.set(n.id,[]);indegree.set(n.id,0);
  }
  for(const e of g.edges){
   if(!e||!nodes.has(e.from)||!nodes.has(e.to)||!kinds[nodes.get(e.to).kind].includes(e.port)||incoming.get(e.to).has(e.port))throw Error("Conexão inválida ou porta ocupada");
   incoming.get(e.to).set(e.port,e.from);outgoing.get(e.from).push(e.to);indegree.set(e.to,indegree.get(e.to)+1);
  }
  for(const [id,n] of nodes)for(const p of kinds[n.kind])if(!incoming.get(id).has(p))throw Error("Entrada ausente: "+id+"."+p);
  const queue=[...nodes.keys()].filter(id=>indegree.get(id)===0),order=[];
  for(let i=0;i<queue.length;i++){const id=queue[i];order.push(id);for(const target of outgoing.get(id)){indegree.set(target,indegree.get(target)-1);if(indegree.get(target)===0)queue.push(target);}}
  if(order.length!==nodes.size)throw Error("Ciclo não suportado nesta versão");
  return {nodes,incoming,outgoing,order};
 }
 function execute(g){
  const {nodes,incoming,order}=validate(g), values=new Map(), trace=[];
  for(const id of order){
   const n=nodes.get(id), get=p=>values.get(incoming.get(id).get(p)),a=get("a"),b=get("b");let value;
   if(n.kind==="constant")value=n.value;
   else if(n.kind==="add"||n.kind==="multiply"){if(typeof a!=="number"||typeof b!=="number")throw Error("Operação numérica exige números");value=n.kind==="add"?a+b:a*b;}
   else if(n.kind==="concat"){if(typeof a!=="string"||typeof b!=="string")throw Error("Concatenação exige textos");value=a+b;}
   else if(n.kind==="upper"){if(typeof a!=="string")throw Error("Maiúsculas exige texto");value=a.toUpperCase();}
   else if(n.kind==="equals")value=a===b;
   else if(["subtract","divide","modulo","greater","less"].includes(n.kind)){if(typeof a!=="number"||typeof b!=="number")throw Error("Operação exige números");if(["divide","modulo"].includes(n.kind)&&b===0)throw Error("Divisor zero");value=n.kind==="subtract"?a-b:n.kind==="divide"?a/b:n.kind==="modulo"?a%b:n.kind==="greater"?a>b:a<b;}
   else if(["and","or","not"].includes(n.kind)){if(typeof a!=="boolean"||(n.kind!=="not"&&typeof b!=="boolean"))throw Error("Operação exige booleanos");value=n.kind==="and"?a&&b:n.kind==="or"?a||b:!a;}
   else if(["lower","trim","length"].includes(n.kind)){if(typeof a!=="string")throw Error("Operação exige texto");value=n.kind==="lower"?a.toLowerCase():n.kind==="trim"?a.trim():Array.from(a).length;}
   else if(n.kind==="choose"){if(typeof a!=="boolean")throw Error("Seleção exige condição booleana");value=a?b:get("c");}
   else if(n.kind==="number"){if(typeof a!=="number"&&(typeof a!=="string"||!/^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$/.test(a.trim())))throw Error("Número decimal inválido");value=Number(a);}
   else if(n.kind==="text")value=String(a);
   else value=a;
   if(!scalar(value))throw Error("Resultado excedeu limites ou não é finito");
   values.set(id,value);trace.push({id,kind:n.kind,value});
  }
  return {outputs:trace.filter(x=>x.kind==="output"),trace};
 }
 function inspect(g){
  const {outgoing,nodes}=validate(g);
  return [...nodes.values()].filter(n=>n.kind!=="output"&&!outgoing.get(n.id).length).map(n=>({node:n.id,reason:"Nó sem consumidor; avalie se é necessário.",type:"heurística",confidence:"não validada"}));
 }
 function cell(raw){
  if(!raw||typeof raw!=="object")throw Error("Célula inválida");
  const x=Number(raw.x),y=Number(raw.y),w=Number(raw.w),h=Number(raw.h);
  if(![x,y,w,h].every(Number.isFinite)||x<0||y<0||w<=0||h<=0||x+w>100.000001||y+h>100.000001)throw Error("Geometria fora do quadro");
  const text=String(raw.text??"").slice(0,500), color=String(raw.color??"#227cbd");
  if(!/^#[0-9a-f]{6}$/i.test(color))throw Error("Cor inválida");
  return {x,y,w,h,text,color};
 }
 const escape=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 function exportHtml(cells){
  if(!Array.isArray(cells)||cells.length>500)throw Error("Limite de células");
  return '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>RIP — protótipo estático</title><style>body{margin:0;background:#161e32;color:white}main{position:relative;width:100vw;height:100vh}section{position:absolute;box-sizing:border-box;border:1px solid #888;overflow:hidden;padding:4px;white-space:pre-wrap}</style><main>'+cells.map(raw=>{const c=cell(raw);return '<section style="left:'+c.x+'%;top:'+c.y+'%;width:'+c.w+'%;height:'+c.h+'%;background:'+c.color+'">'+escape(c.text)+'</section>'}).join("")+'</main></html>';
 }
 function importCell(raw){
  if(raw?.schema!=="rip-web-cell/1"||!raw.rect||!raw.viewport)throw Error("Formato de captura web desconhecido");
  const r=raw.rect,v=raw.viewport;
  if(![r.x,r.y,r.width,r.height,v.width,v.height].every(Number.isFinite)||v.width<=0||v.height<=0)throw Error("Dimensões inválidas");
  const x=Math.max(0,r.x),y=Math.max(0,r.y),right=Math.min(v.width,r.x+r.width),bottom=Math.min(v.height,r.y+r.height);
  return cell({x:x/v.width*100,y:y/v.height*100,w:(right-x)/v.width*100,h:(bottom-y)/v.height*100,text:raw.tag??"elemento",color:"#227cbd"});
 }
 function project(raw){
  if(raw?.schema!=="rip-project/1"||!Array.isArray(raw.cells)||raw.cells.length>500||typeof raw.code!=="string"||raw.code.length>500000)throw Error("Projeto inválido");
  if(!raw.graph||!Array.isArray(raw.graph.nodes)||!Array.isArray(raw.graph.edges)||raw.graph.nodes.length>200||raw.graph.edges.length>400)throw Error("Grafo inválido");
  // Rascunhos podem estar incompletos; a execução exige validate.
  const ids=new Set();
  const nodes=raw.graph.nodes.map(n=>{if(!n||typeof n.id!=="string"||! /^[a-zA-Z0-9_-]{1,64}$/.test(n.id)||ids.has(n.id)||!own(kinds,n.kind)||n.kind==="constant"&&!scalar(n.value))throw Error("Nó inválido");ids.add(n.id);return {id:n.id,kind:n.kind,...(n.kind==="constant"?{value:n.value}:{})};});
  const ports=new Set();
  const edges=raw.graph.edges.map(e=>{if(!e||!ids.has(e.from)||!ids.has(e.to)||!kinds[nodes.find(n=>n.id===e.to).kind].includes(e.port)||ports.has(e.to+"."+e.port))throw Error("Conexão inválida");ports.add(e.to+"."+e.port);return {from:e.from,to:e.to,port:e.port};});
  const layout={};for(const n of nodes){const p=raw.layout?.[n.id];if(p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&Math.abs(p.x)<=1000000&&Math.abs(p.y)<=1000000)Object.defineProperty(layout,n.id,{value:{x:p.x,y:p.y},enumerable:true,writable:true,configurable:true});}
  return {schema:"rip-project/1",graph:{nodes,edges},cells:raw.cells.map(cell),code:raw.code,layout};
 }
 return {kinds,validate,execute,inspect,cell,exportHtml,importCell,project};
}
const RIPCore=createCore();
if(typeof module!=="undefined"&&module.exports)module.exports=RIPCore;else globalThis.RIPCore=RIPCore;
