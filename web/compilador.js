"use strict";
const $=id=>document.getElementById(id);let state;
function el(tag,text,cls){let e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e}
async function run(name,data){try{const r=await fetch("/api/compilador/"+name,data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(j.erro||r.status);render(j);$("status").textContent="Registro atualizado. Nenhuma promoção.";return true}catch(e){$("status").textContent=e.message;return false}}
function detail(r){let d=$("detail");d.replaceChildren(el("h3",r.id),el("p",r.state||"candidato"),el("p",r.reason||r.scope||""),el("p",r.source||r.origin),el("p",r.blob));
let k=r.knowledge||r.candidate;if(k)for(let [a,v] of Object.entries(k))d.append(el("p",a+": "+v));
if(r.state==="eligible"){let b=el("button","Registrar conhecimento candidato","primary");b.onclick=()=>run("compile",{id:r.id});d.append(b)}}
function cards(root,list,body){root.replaceChildren();if(!list.length)root.append(el("p","Nenhum registro."));list.forEach(x=>{let b=el("button",null,"card");b.append(el("h3",x.id+" · "+x.state),el("p",body(x)));b.onclick=()=>detail(x);root.append(b)})}
function render(s){state=s;$("m-ready").textContent=s.rows.filter(x=>x.state==="eligible").length;$("m-refused").textContent=s.rows.filter(x=>x.state!=="eligible").length;$("m-compiled").textContent=s.knowledge.length;$("m-proposals").textContent=s.proposals.length;
cards($("review-list"),s.rows,x=>x.reason);cards($("knowledge-list"),s.knowledge,x=>x.candidate.kind+" · "+x.candidate.statement);$("criteria").textContent=JSON.stringify(s.criteria,null,2)+"\nSHA-256: "+s.criteria_sha256;
$("weights").replaceChildren();for(let [k,v] of Object.entries(s.weights)){let p=el("div",k+": "+v.toFixed(3),"meter");$("weights").append(p)}
$("proposals").replaceChildren();for(let p of s.proposals){let c=el("div",null,"card");c.append(el("h3",p.state),el("p",JSON.stringify(p.after)));if(p.state!=="withdrawn"){let b=el("button","Retirar proposta");b.onclick=()=>run("withdraw",{id:p.id});c.append(b)}$("proposals").append(c)}}
document.querySelectorAll("[data-tab]").forEach(b=>b.onclick=()=>{document.querySelectorAll("[data-tab]").forEach(x=>x.classList.toggle("on",x===b));document.querySelectorAll(".pane").forEach(x=>x.hidden=x.id!==b.dataset.tab)});
$("reload").onclick=()=>run("state");$("propose").onclick=()=>run("propose",{});run("state");