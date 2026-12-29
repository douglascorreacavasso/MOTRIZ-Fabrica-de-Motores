"use strict";
const q=id=>document.getElementById(id);let qaToken=null,cainToken=null;
function node(tag,text,cls){const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e}
async function api(path,body,needsCain=false){const headers={};if(qaToken)headers["X-FEDERACAO-QA"]=qaToken;if(needsCain&&cainToken)headers["X-CAIN-CSRF"]=cainToken;if(body!==undefined)headers["Content-Type"]="application/json";const r=await fetch(path,{method:body===undefined?"GET":"POST",headers,body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});const obj=await r.json();if(!r.ok)throw Error(obj.erro||"Recusado");return obj}
function error(e){q("status").textContent=e.message}
async function refresh(){const d=await api("/api/federacao/status");qaToken=d.qa_token;q("source").value=d.current;q("counts").replaceChildren(...Object.entries(d.counts).map(([k,v])=>node("div",k+": "+v,"tile")));q("generate").disabled=d.current!=="runtime-fixture";q("confirm").checked=false;q("result").replaceChildren();q("status").textContent=d.current==="runtime-fixture"?"Runtime de ensaio: R24 disponível":"Origem histórica: leitura apenas";if(d.current==="runtime-fixture"){const x=await api("/api/cain/status");cainToken=x.token}else cainToken=null}
async function query(){const d=await api("/api/federacao/catalog?slug="+encodeURIComponent(q("slug").value));q("catalog").textContent=JSON.stringify(d.source_candidates,null,2)}
q("select").onclick=async()=>{try{await api("/api/federacao/select",{source:q("source").value});await refresh();await query()}catch(e){error(e)}};
q("rollback").onclick=async()=>{try{await api("/api/federacao/rollback",{});await refresh();await query()}catch(e){error(e)}};
q("search").onclick=()=>query().catch(error);
q("generate").onclick=async()=>{q("generate").disabled=true;try{const x=await api("/api/cain/gerar-r24",{mode:q("mode").value,seed:q("seed").value===""?null:Number(q("seed").value),confirmed:q("confirm").checked},true);q("result").replaceChildren();for(const r of x.results||[]){const a=node("div",r.status+" · "+(r.path||[]).join(" → "),"candidate");q("result").append(a);if(r.status==="approved_fixture"){const f=node("button","Útil");f.onclick=async()=>{try{await api("/api/cain/feedback-r24",{recipe_sha:r.recipe_sha,rating:"useful"},true);f.disabled=true}catch(e){error(e)}};a.append(f)}}q("status").textContent=x.status}catch(e){error(e)}finally{q("generate").disabled=false}};
refresh().then(query).catch(error);

