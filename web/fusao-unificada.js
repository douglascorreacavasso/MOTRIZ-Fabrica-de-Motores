"use strict";
const $=id=>document.getElementById(id);
const names={publico:"Biblioteca publicada",atual:"Registro funcional",historico:"Histórico 0.4.2"};
let previous=null,current="publico",requestId=0;
async function read(path){const r=await fetch(path,{cache:"no-store"});if(!r.ok)throw Error("Consulta indisponível ("+r.status+")");return r.json();}
function addText(parent,tag,text){const e=document.createElement(tag);e.textContent=text;parent.appendChild(e);return e;}
async function status(){const x=await read("/api/fusao/status");$("cards").replaceChildren();for(const k of Object.keys(names)){const row=x[k],card=addText($("cards"),"div","");card.className="card";addText(card,"span",names[k]);addText(card,"strong",row.disponivel?String(row.versoes):"Não disponível");addText(card,"small",row.disponivel?row.motores+" motores · versões públicas consultáveis":"Sem fonte autorizada");}}
async function catalog(){const id=++requestId;try{const q=new URLSearchParams({fonte:current});const data=await read("/api/fusao/catalog?"+q);if(id!==requestId)return;const filter=$("busca").value.trim().toLowerCase();const list=data.versoes.filter(x=>x.slug.includes(filter));$("rows").replaceChildren();for(const item of list){const row=addText($("rows"),"tr","");for(const value of [item.slug,item.versao,item.estado,item.fonte+" · "+item.hash_tipo+" "+item.hash])addText(row,"td",value);} $("status").textContent=data.disponivel?list.length+" versões exibidas · somente leitura":"Fonte ainda indisponível";}catch(e){if(id===requestId){$("rows").replaceChildren();$("status").textContent=e.message;}}}
$("fonte").addEventListener("change",()=>{previous=current;current=$("fonte").value;$("voltar").disabled=false;catalog();});
$("voltar").addEventListener("click",()=>{if(previous===null)return;current=previous;previous=null;$("fonte").value=current;$("voltar").disabled=true;catalog();});
$("consultar").addEventListener("click",catalog);$("busca").addEventListener("input",catalog);$("voltar").disabled=true;
status().catch(e=>$("status").textContent=e.message);catalog();

$("eco").addEventListener("click",async()=>{
 if(!$("confirma-eco").checked){$("eco-result").textContent="Confirme antes da prova.";return;}
 $("eco").disabled=true;
 try{const token=(await read("/api/cain/status")).token;const r=await fetch("/api/fusao/eco-fixture",{method:"POST",headers:{"Content-Type":"application/json","X-CAIN-CSRF":token},body:JSON.stringify({confirmed:true})});const x=await r.json();if(!r.ok)throw Error(x.erro);$("eco-result").textContent=x.passou?"Prova ECO aprovada, sem alterar o registro.":"Prova ECO não aprovada.";}
 catch(e){$("eco-result").textContent=e.message;}finally{$("eco").disabled=false;$("confirma-eco").checked=false;}
});
