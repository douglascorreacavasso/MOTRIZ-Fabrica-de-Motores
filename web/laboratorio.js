"use strict";
const $=id=>document.getElementById(id);
let state=null;
function node(tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e;}
function status(t){$("status").textContent=t;}
async function api(name,data){const opts=data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)};const r=await fetch("/api/laboratorio/"+name,opts);const j=await r.json();if(!r.ok||j.erro)throw Error(j.erro||r.status);return j;}
function detail(r){const t=$("detail");t.replaceChildren(node("h3",r.id),node("p",r.title||r.scope||"Registro de evidência"),node("p","Estado: "+(r.state||"registro")));
for(const k of ["criterion","source","blob","sha256","holdout","chain_status"])if(r[k])t.append(node("p",k+": "+r[k]));
if(r.dependencies||r.deps)t.append(node("p","Dependências: "+(r.dependencies||r.deps).join(", ")));
if(r.checks)t.append(node("p","Controles: "+Object.entries(r.checks).map(([k,v])=>k+"="+v).join("; ")));
if(r.metrics)t.append(node("p","Métricas: "+JSON.stringify(r.metrics)));
if(state.invalidations[r.id])t.append(node("p",state.invalidations[r.id],"bad"));
const b=node("button","Registrar invalidação");b.addEventListener("click",()=>{const form=node("form");const input=node("input");input.required=true;input.maxLength=500;input.placeholder="Motivo verificável";const submit=node("button","Suspender dependentes","primary");form.append(input,submit);form.addEventListener("submit",async e=>{e.preventDefault();try{render(await api("invalidate",{id:r.id,reason:input.value}));status("Invalidação registrada. Dependências suspensas.");}catch(err){status(err.message);}});t.append(form);b.disabled=true;});t.append(b);}
function card(r,body){const b=node("button",null,"card");b.append(node("h3",r.id+" · "+(r.title||r.state)),node("p",body));b.addEventListener("click",()=>detail(r));return b;}
function list(id,rows,body){const el=$(id);el.replaceChildren();if(!rows.length){el.append(node("p","Nenhum registro nesta etapa.","muted"));return;}rows.forEach(r=>el.append(card(r,body(r))));}
function render(s){state=s;$("m-hyp").textContent=s.hypotheses.length;$("m-verified").textContent=s.results.filter(r=>r.byte_valid).length;$("m-reject").textContent=s.results.filter(r=>!r.gate).length;$("m-stale").textContent=Object.keys(s.invalidations).length;
list("hyp-list",s.hypotheses,r=>r.criterion+" · "+r.state);list("cases-list",s.results.filter(r=>!r.gate),r=>JSON.stringify(r.metrics));list("hold-list",s.hypotheses,r=>"Compromisso SHA-256: "+r.holdout+" · não prova exclusão de vazamento");list("result-list",s.results,r=> (r.byte_valid?"Bytes conferidos · ":"Bytes divergentes · ")+(r.gate?"gate relatado verde":"gate relatado rejeitado")+" · "+r.state);
list("graph-list",[...s.results,...s.hypotheses],r=>(r.dependencies||r.deps||[]).join(" → ")+" | "+(s.invalidations[r.id]||"sem invalidação registrada"));
}
document.querySelectorAll("[data-tab]").forEach(b=>b.onclick=()=>{document.querySelectorAll("[data-tab]").forEach(x=>x.classList.toggle("on",x===b));document.querySelectorAll(".pane").forEach(x=>x.hidden=x.id!==b.dataset.tab);});
async function run(name,data){try{render(await api(name,data));status("Registro atualizado. Nenhuma ativação.");}catch(e){status("Não concluído: "+e.message);}}
$("reload").onclick=()=>run("state");$("verify").onclick=()=>run("verify",{});
$("new-hyp").onsubmit=e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));d.dependencies=d.dependencies.split(",").map(x=>x.trim()).filter(Boolean);run("freeze",d);};
run("state");