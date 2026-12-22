const $=id=>document.getElementById(id), put=(k,v)=>{$(k).textContent=v};
const allowed=new Map([['lab-checkout','Laboratório · checkout'],['teste-2','Teste 2']]);
const slugOK=s=>typeof s==='string'&&/^[a-z0-9][a-z0-9_-]{0,63}$/.test(s);
const hex=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);
const label=x=>allowed.get(x)||(!x?'Não informada':'Origem não suportada');
const versionOK=v=>typeof v==='string'&&/^[0-9A-Za-z][0-9A-Za-z._+-]{0,63}$/.test(v);
let status=null,busy=false,request=0,desired=null;
function origin(){
 return /^https?:$/.test(location.protocol)&&['127.0.0.1','localhost','[::1]'].includes(location.hostname);
}
function token(){
 const t=document.querySelector('meta[name=motriz-federacao-token]')?.content;
 return typeof t==='string'&&/^[A-Za-z0-9._~+/-]{16,256}$/.test(t)?t:null;
}
function problem(e){
 put('notice',({403:'Operação não autorizada neste perfil local.',422:'Entrada rejeitada pelo catálogo.',404:'Federação não disponível nesta instalação.',409:'A seleção mudou. Atualize e confira antes de tentar de novo.',timeout:'A bancada não respondeu a tempo.',protocol:'Resposta inválida. Operação não confirmada.',offline:'Abra esta página pela aplicação local.'})[e.message]||'A consulta não pôde ser confirmada. Confira a conexão local.');
}
async function call(path,body=null){
 if(!origin())throw Error('offline');
 const urls={status:'/api/federacao/status',catalog:'/api/federacao/catalog',select:'/api/federacao/select',rollback:'/api/federacao/rollback',eco:'/api/federacao/eco-fixture'};
 if(!Object.hasOwn(urls,path))throw Error('protocol');
 let url=urls[path], options={credentials:'same-origin',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(6500)};
 if(path==='catalog')url+='?slug='+encodeURIComponent(body.slug);
 else if(body!==null){if(!token())throw Error('403');options={...options,method:'POST',headers:{'Content-Type':'application/json','X-Motriz-Federacao':token()},body:JSON.stringify(body)}}
 let r;try{r=await fetch(url,options)}catch(e){throw Error(e.name==='TimeoutError'?'timeout':'offline')}
 if(!r.ok)throw Error(String(r.status));try{return await r.json()}catch{throw Error('protocol')}
}
const realOrigin=s=>s===null||s===undefined||typeof s==='string'&&/^[A-Za-z0-9_-]{1,40}$/.test(s);
function checkStatus(r){
 if(!r||!Object.hasOwn(r,'current')||!Object.hasOwn(r,'previous')||!realOrigin(r.current)||!realOrigin(r.previous)||!versionOK(r.version)||typeof r.mode!=='string'||!/^[\w -]{1,64}$/.test(r.mode))throw Error('protocol');
 return {current:r.current,previous:r.previous,version:r.version,mode:r.mode,counts:r.counts};
}
function statusView(s){
 status=s;
 const pretty=n=>Number.isSafeInteger(n)&&n>=0?n.toLocaleString('pt-BR'):'—';
 put('current',label(s?.current));put('previous',label(s?.previous));put('version',s?.version||'—');put('mode',s?.mode||'—');
 put('slugs',pretty(s?.counts?.slugs));put('contracts',pretty(s?.counts?.contracts));
 put('state',s?'Catálogo local conectado':'Desconectado');
 buttons();
}
function buttons(){
 $('connect').disabled=busy;$('connect').textContent=status?'Atualizar catálogo local':'Consultar catálogo local';
 $('query').disabled=busy||!status;$('slug').disabled=busy||!status;$('source').disabled=busy||!status||!token();
 $('select').disabled=busy||!status||!token()||!allowed.has($('source').value)||$('source').value===status.current;
 $('rollback').disabled=busy||!token()||!allowed.has(status?.previous)||status.previous===status.current;
 $('eco').disabled=busy||!token()||!allowed.has(status?.current);
}
function rows(data){
 if(!data||!Array.isArray(data.source_candidates)||data.source_candidates.length>300||!data.selection||!realOrigin(data.selection.current)||!realOrigin(data.selection.previous))throw Error('protocol');
 const vv=new Map(),nodes=[];
 for(const el of data.source_candidates){
  if(!Array.isArray(el)||el.length!==3||!versionOK(el[0])||!hex(el[1])||!Array.isArray(el[2])||el[2].length<1||el[2].length>8||!el[2].every(s=>typeof s==='string'&&realOrigin(s)))throw Error('protocol');
  const [v,hash,sources]=el;
  if(!vv.has(v))vv.set(v,new Set());vv.get(v).add(hash);
  const tr=document.createElement('tr');
  for(const [i,val] of [v,[...new Set(sources)].map(label).join(' • '),hash].entries()){
   const td=document.createElement('td');if(i===2)td.className='mono';td.textContent=val;tr.append(td);
  }
  nodes.push(tr);
 }
 $('versions').replaceChildren(...nodes);
 const n=[...vv.values()].filter(a=>a.size>1).length;
 put('conflict',n?n+' versão(ões) com contratos divergentes entre origens. Nenhum contrato foi escolhido automaticamente.':nodes.length?'Nenhum conflito de hash para as versões consultadas.':'Nenhum contrato retornado para o identificador informado.');
 put('lookup-state',nodes.length+' contrato(s)');
}
async function inspect(slug){
 if(!slugOK(slug)){put('notice','Use um identificador de 1 a 64 caracteres: letras minúsculas, números, hífen e sublinhado.');return false}
 const data=await call('catalog',{slug});
 if(!data.selection||data.selection.current!==status?.current||data.selection.previous!==status?.previous)throw Error('409');
 rows(data);return true;
}
async function action(work){
 if(busy)return;
 const id=++request;busy=true;buttons();
 try{await work(id)}catch(e){problem(e)}
 finally{if(id===request){busy=false;buttons()}}
}
$('connect').onclick=()=>action(async()=>{
 statusView(checkStatus(await call('status')));
 await inspect($('slug').value.trim());put('notice',token()?'Consulta local confirmada.':'Consulta local confirmada. Este painel está somente leitura.');
});
$('lookup').onsubmit=e=>{e.preventDefault();action(async()=>{
 const slug=$('slug').value.trim();if(!slugOK(slug)){await inspect(slug);return}
 $('versions').replaceChildren();put('lookup-state','Consultando…');
 if(await inspect(slug))put('notice','Consulta confirmada: '+slug+'.');
})};
$('source').onchange=buttons;
function prepare(kind){
 if(busy||!status||!token())return;
 const target=kind==='rollback'?status.previous:$('source').value;
 if(!allowed.has(target)||target===status.current)return;
 desired={kind,target,current:status.current,previous:status.previous};
 put('confirm-title',kind==='rollback'?'Confirmar retorno':'Confirmar troca');
 put('confirm-text','Fonte atual: '+label(status.current)+'. Fonte de destino: '+label(target)+'. A alteração vale para a bancada local; nenhum contrato será mesclado.');
 if(typeof $('confirm').showModal==='function'){$('confirm').returnValue='';$('confirm').showModal()}else{desired=null;put('notice','Este navegador não oferece o diálogo de confirmação. Nenhuma alteração enviada.')}
}
$('select').onclick=()=>prepare('select');$('rollback').onclick=()=>prepare('rollback');
$('confirm').onclose=()=>{
 const d=desired;desired=null;
 if($('confirm').returnValue!=='apply'||!d)return;
 action(async()=>{
  const latest=checkStatus(await call('status'));
  if(latest.current!==d.current||latest.previous!==d.previous){statusView(latest);throw Error('409')}
  await call(d.kind,d.kind==='rollback'?{}:{source:d.target});
  const after=checkStatus(await call('status'));statusView(after);
  if(after.current!==d.target)throw Error('protocol');
  $('receipt').hidden=true;await inspect($('slug').value.trim());
  put('notice',(d.kind==='rollback'?'Retorno confirmado: ':'Troca confirmada: ')+label(after.current)+'.');
 })
};
$('eco').onclick=()=>action(async()=>{
 if(!allowed.has(status?.current)||!token())return;
 $('receipt').hidden=true;
 const prior=checkStatus(await call('status'));if(prior.current!==status.current){statusView(prior);throw Error('409')}
 const r=await call('eco',{});
 if(!r||r.origin!==prior.current||typeof r.motor!=='string'||r.motor.toLowerCase()!=='eco'||!versionOK(r.version)||!hex(r.result_sha256))throw Error('protocol');
 put('receipt-origin',label(r.origin));put('receipt-motor',r.motor+' · '+r.version);put('receipt-hash',r.result_sha256);
 $('receipt').hidden=false;put('notice','Recibo retornado para o teste fixo ECO; o hash não comprova homologação do catálogo.');
});
buttons();if(!origin())put('notice','Abra esta bancada pelo MOTRIZ local para consultar o catálogo.');
