"use strict";
const $=id=>document.getElementById(id),frame=$("target");
let observed=null,current=null;
async function req(path,data){
 const r=await fetch(path,data===undefined?{cache:"no-store"}:{method:"POST",headers:{"Content-Type":"application/json","X-Fixture-UI":"1"},body:JSON.stringify(data)});
 const j=await r.json();if(!r.ok){if(j.phase){draw(j);if(j.phase==="rolled-back-failed-post")await loadFrame()}throw Error(j.error||"Ação recusada")}return j;
}
function draw(s){
 current=s;$("phase").textContent=s.phase;
 $("plan").disabled=!observed;$("apply").disabled=s.phase!=="planned";$("verify").disabled=s.phase!=="applied-pending";
 $("undo").disabled=!["verified","applied-pending","conflict-after"].includes(s.phase);
 $("plan-view").textContent=s.plan?JSON.stringify(s.plan,null,2):"Nenhum plano.";
 $("receipt").textContent=s.receipt?JSON.stringify(s.receipt,null,2):"Nenhum recibo.";
}
async function loadFrame(){await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error("Fixture indisponível")),5000);frame.onload=()=>{clearTimeout(timer);resolve()};frame.src="/fixture.html?rev="+Date.now()});}
function nodes(){
 const d=frame.contentDocument;
 if(!d||!frame.contentWindow.location.href.startsWith(location.origin+"/fixture.html"))throw Error("Alvo fora do escopo");
 const b=d.querySelectorAll("#details"),p=d.querySelectorAll("#details-panel");if(b.length!==1||p.length!==1)throw Error("Âncoras ambíguas");
 return [b[0],p[0]]
}
function box(b){const a=b.getBoundingClientRect();return [a.x,a.y,a.width,a.height].map(x=>Math.round(x*1000)/1000)}
async function digest(){
 const r=await fetch("/fixture.html",{cache:"no-store"});if(!r.ok)throw Error("Fixture indisponível");
 const bytes=await r.arrayBuffer();return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("")
}
function sample(){
 const [b,p]=nodes();return {controls:b.getAttribute("aria-controls"),expanded:b.getAttribute("aria-expanded"),hidden:p.hidden,label:b.textContent.trim(),box:box(b)}
}
function setMsg(s){$("message").textContent=s}
async function act(fn){try{await fn()}catch(e){setMsg(e.message)}}
$("observe").onclick=()=>act(async()=>{await loadFrame();observed={sha:await digest(),...sample()};$("observation").textContent=JSON.stringify(observed,null,2);$("confirm").checked=false;draw(await req("/api/status"));setMsg("Observação DOM delimitada; nenhum arquivo alterado.")});
$("plan").onclick=()=>act(async()=>{if(!observed)throw Error("Observe primeiro.");draw(await req("/api/plan",{observation:observed}));$("confirm").checked=false;setMsg("Plano disponível; revise antes da confirmação.")});
$("apply").onclick=()=>act(async()=>{if(!$("confirm").checked||!current?.plan)throw Error("Revise e confirme o plano.");draw(await req("/api/apply",{plan_sha:current.plan.sha,confirmed:true}));await loadFrame();setMsg("Candidato aplicado. Aguardando verificação da pós-condição.")});
$("verify").onclick=()=>act(async()=>{if(current?.phase!=="applied-pending")throw Error("Nenhum candidato pendente.");await loadFrame();const initial=sample(),[b]=nodes();b.click();const open=sample();b.click();const closed=sample();const post={sha:await digest(),initial,open,closed};draw(await req("/api/verify",{plan_sha:current.plan.sha,post}));setMsg("Pós-condição comprovada: estado acessível sincronizado e geometria conservada.")});
$("undo").onclick=()=>act(async()=>{if(!$("confirm-undo").checked||!current?.plan)throw Error("Confirme a reversão primeiro.");draw(await req("/api/rollback",{plan_sha:current.plan.sha,confirmed:true}));await loadFrame();$("confirm-undo").checked=false;setMsg("Reversão verificada pelos bytes; alvo restaurado.")});
(async()=>{draw(await req("/api/status"));})();
