/* Original visual shell, backend results replace prototype output. */
(() => {
const token=document.querySelector('meta[name=heureka-token]').content;
const request=async(path,body)=>{
  const r=await fetch(path,{method:body?'POST':'GET',headers:{'X-Heureka-Token':token,'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
  const out=await r.json();if(!r.ok)throw Error(out.error||r.statusText);return out;
};
const renderOriginal=show, supported=new Set(Array.from({length:24},(_,i)=>i)), results=new Map();
let selected=0, busy=false, history=[];
const causalExample=()=>{let t=[],z=[],y=[];for(let i=0;i<120;i++){let v=Math.sin(i*1.71),w=v+Math.cos(i*2.13);z.push(v);t.push(w);y.push(3*w+2*v+.03*Math.sin(i*3.77))}return {t,z,y,assume_dag:false}};
const dynamicsExample=()=>{let time=[],states=[];for(let i=0;i<181;i++){let t=i*.1;time.push(t);states.push([Math.exp(-.04*t)*Math.cos(t),Math.exp(-.04*t)*Math.sin(t)])}return {time,states}};
const templates={5:causalExample,6:dynamicsExample,7:()=>({replicates:3,seed:42}),9:causalExample,15:()=>({population:200,generations:50,replicates:8,initial_frequency:0.2,selection:0.1,seed:42}),12:()=>({id:history.find(h=>[1,2,3,4,5,6,7,8,9,10,11,13,14,22].includes(h.bench)&&h.status==='executado')?.id||''})};
const advanceHints={5:'Exemplo sintético. Confirme assume_dag=true apenas se aceitar Z→T, Z→Y, T→Y, linearidade e ausência de confundimento não medido.',6:'Exemplo sintético. Substitua time e states por trajetória própria.',7:'Plano fatorial: réplicas e seed.',9:'Mesmo DAG causal. Contraste linear, não contrafactual individual.',12:'ID da evidência offline determinística a reproduzir.',15:'Experimento Wright–Fisher simplificado: população, gerações, réplicas, frequência e seleção.'};
const methods={
  0:[['batch','Executar fila científica','Fila offline finita. Confirme a execução após revisar as tarefas.']],
  3:[['questions','Priorizar perguntas científicas','Heurísticas auditáveis sobre lacunas de evidência; não afirmar novidade.'],['curiosity','Fila de curiosidade','Propostas de investigação limitada por orçamento.']],
  6:[['temporal','Previsão temporal AR','Série ordenada e igualmente espaçada; previsão de um passo.']],
  7:[['optimize','Otimizar experimento','Candidatos limitados à faixa observada no treino. Confirme a direção e os candidatos.']],
  9:[['counterfactual','Contrafactual individual (SCM assumido)','Confirme DAG e modelo estrutural linear aditivo antes de intervir.']],
  10:[['uncertainty','Intervalo de confiança (bootstrap)','Confirme assume_iid=true somente para observações independentes e identicamente distribuídas.']],
  11:[['counterexamples','Buscar contraexemplos','Defina tolerance antes de examinar os erros do conjunto reservado.']],
  16:[['cumulative','Aprendizagem cumulativa','Lotes de treino separados de um teste final independente.']],
  17:[['literature','Consultar Crossref','Somente o texto query será enviado; confirme allow_network=true.'],['novelty','Triar novidade em corpus fornecido','Insira referências reais; triagem lexical não prova novidade.'],['novelty_from_evidence','Triar hipótese em consulta anterior','ID de busca Crossref anterior e texto da hipótese.']],
  19:[['memory_search','Pesquisar memória de evidências','Busca lexical local por termos nos resultados e notas.']],
  20:[['import_exchange','Validar pacote de outro programa','Cole o JSON heureka.exchange/1. Integridade não comprova autoria ou validade científica.'],['export_exchange','Preparar pacote de evidência','Informe o ID de uma evidência local. O pacote é gerado sem transmissão.']],
  21:[['audit_integrity','Auditar integridade de registros','Verifica hashes e consistência local; não certifica ciência.'],['method_review','Revisar método de evidência','Checklist automático sobre uma evidência anterior.']]
};
let advancedCache={},methodState={};
const choice=()=>methodState[selected]||'';
const complex=()=>Boolean(templates[selected]||choice());
const pair=()=>({x:data.map(a=>a[0]),y:data.map(a=>a[1])});
function methodInput(op){
  const d=pair();
  if(op==='import_exchange')return {operation:op,package:{schema:'heureka.exchange/1',source:'CAIN',kind:'observations',payload_json:'{}',sha256:''}};
  if(op==='export_exchange')return {operation:op,id:history.find(h=>h.status==='executado'&&h.bench!==20)?.id||''};
  if(op==='questions')return {...d,operation:op};
  if(op==='curiosity')return {...d,operation:op,budget:3};
  if(op==='temporal')return {operation:op,x:Array.from({length:160},(_,i)=>i),y:Array.from({length:160},(_,i)=>Math.sin(i/4))};
  if(op==='counterfactual')return {...causalExample(),operation:op,assume_structural:false,individual:0,treatment_new:0};
  if(op==='cumulative'){
    const x=Array.from({length:30},(_,i)=>i);
    return {operation:op,batches:[{x,y:x.map(v=>3*v+2+10*Math.sin(v))},{x,y:x.map(v=>3*v+2)}],holdout:{x,y:x.map(v=>3*v+2)},confirm_holdout:false};
  }
  if(op==='literature')return {operation:op,query:'symbolic regression scientific discovery',limit:10,allow_network:false};
  if(op==='novelty')return {operation:op,claim:'',references:[]};
  if(op==='novelty_from_evidence')return {operation:op,claim:'',id:history.find(h=>h.bench===17&&h.status==='executado')?.id||''};
  if(op==='audit_integrity')return {operation:op};
  if(op==='memory_search')return {operation:op,query:'matemática'};
  if(op==='method_review')return {operation:op,id:history.find(h=>h.status==='executado')?.id||''};
  if(op==='batch')return {operation:op,budget:2,confirm_execution:false,tasks:[{bench:4,data:d},{bench:3,data:{...d,operation:'questions'}}]};

  if(op==='uncertainty')return {operation:op,y:d.y,replicates:1000,seed:42,confidence:.95,assume_iid:false};
  if(op==='counterexamples')return {...d,operation:op,tolerance:1};
  if(op==='optimize'){
    let train=d.x.slice(0,Math.floor(d.x.length*3/4)),lo=Math.min(...train),hi=Math.max(...train);
    return {...d,operation:op,direction:'min',candidates:Array.from({length:41},(_,i)=>lo+(hi-lo)*i/40)};
  }
}
function configureInput(){
  const op=choice(),m=methods[selected];
  $('#methodBox').hidden=!m;
  $('#methodChoice').replaceChildren(new Option('Operação original',''));
  if(m)for(const [value,label] of m)$('#methodChoice').append(new Option(label,value));
  $('#methodChoice').value=op;
  $('#advanced').hidden=!complex();
  if(complex()){
    $('#advancedInput').value=advancedCache[selected+':'+op]||JSON.stringify(op?methodInput(op):templates[selected](),null,1);
    $('#advancedHint').textContent=op?m.find(x=>x[0]===op)?.[2]:advanceHints[selected];
  }
}
$('#methodChoice').onchange=()=>{
  if(complex()&&!$('#advanced').hidden)advancedCache[selected+':'+choice()]=$('#advancedInput').value;
  methodState[selected]=$('#methodChoice').value;configureInput();
};

function display(r){
  $('#result').textContent=r?JSON.stringify(r.result,null,2):supported.has(selected)?'Nenhuma operação executada nesta bancada.':'Backend ainda não conectado nesta bancada.';
  if(r){
    let rows=Object.entries(r.result).map(([k,v])=>[k,typeof v==='object'?JSON.stringify(v).slice(0,800):String(v)]);
    $('#details').innerHTML=table(['Resultado do backend','Valor'],rows);
    let drawn=false;
    function draw(caption,svg){$('#visual').innerHTML='<div class="visual-caption">'+esc(caption)+'</div>'+svg;drawn=true}
    if(selected===15&&r.result.mean_frequency)draw('Frequência alélica média por geração',plot(r.result.mean_frequency.map((v,i)=>[i,v]),'line'));
    if(r.result.test_predictions&&selected===4){
      const x=r.data.x.slice(-r.result.test_predictions.length);
      draw('Previsões do motor — conjunto reservado (RMSE abaixo)',plot(x.map((v,i)=>[v,r.result.test_predictions[i]]),'line'));
    }
    if(r.result.curve)draw('Curva cumulativa (RMSE no teste final)',plot(r.result.curve.map(v=>[v.n_train,v.rmse_holdout]),'line'));
    if(selected===6&&r.data.time)draw('Trajetória observada — estado x0 por tempo',plot(r.data.time.map((v,i)=>[v,r.data.states[i][0]]),'line'));
    if(selected===8&&r.result.distance)draw('Distância ideal (m) por tempo (s)',plot(r.result.time.map((v,i)=>[v,r.result.distance[i]]),'line'));
    if(selected===11&&r.result.residuals)draw('Resíduos no teste reservado',plot(r.result.residuals.map((v,i)=>[i,v]),'scatter'));
    if(selected===14&&r.result.train_rmse!==undefined)draw('Erro RMSE de treino e teste',bars([['Treino',r.result.train_rmse],['Teste',r.result.test_rmse]]));
    if(r.result.predictions&&r.result.candidates)draw('Objetivo previsto nos candidatos (não resultados experimentais)',plot(r.result.candidates.map((v,i)=>[v,r.result.predictions[i]]),'line'));
    if(selected===16&&r.result.metrics)draw('RMSE dos candidatos no teste reservado',bars(Object.entries(r.result.metrics.rmse)));
    if([5,9].includes(selected)&&r.result.dag)draw('DAG assumido — não descoberto pelos dados','<svg viewBox="0 0 640 250"><defs><marker id="ca" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0 0L9 5L0 10Z" fill="#36ddf4"/></marker></defs><g stroke="#36ddf4" stroke-width="2" marker-end="url(#ca)" fill="none"><path d="M320 62L160 168"/><path d="M320 62L480 168"/><path d="M190 190H450"/></g><g fill="#14263a" stroke="#36ddf4"><rect x="250" y="15" width="140" height="46" rx="8"/><rect x="70" y="168" width="140" height="46" rx="8"/><rect x="450" y="168" width="140" height="46" rx="8"/></g><g fill="#edf5ff" text-anchor="middle" font-size="15"><text x="320" y="43">Confundidor Z</text><text x="140" y="196">Tratamento T</text><text x="520" y="196">Desfecho Y</text></g></svg>');
    if(!drawn)$('#visual').insertAdjacentHTML('afterbegin','<div class="visual-caption">Visualização de referência · resultado computacional abaixo</div>');
    $('#tableTitle').textContent='RESULTADO · '+r.status.toUpperCase()+' · '+r.id.slice(0,12);
  }else if(supported.has(selected)){
    $('#tableTitle').textContent='PRÉVIA — AINDA NÃO EXECUTADA NO BACKEND';
  }else{
    $('#details').innerHTML=table(['Estado','Limitação'],[['Planejamento','Sem simulador ou avaliação integrada']]);
    $('#tableTitle').textContent='PENDENTE DE INTEGRAÇÃO';
  }
  $('#cards').innerHTML=[['Observações',data.length],['Registros',history.length],['Estado',r?r.status:supported.has(selected)?'Preparação':'Pendente']].map(([a,b])=>'<div class="card"><small>'+esc(a)+'</small><b style="font-size:20px">'+esc(b)+'</b></div>').join('');
}
show=function(i){
  if(complex()&&!$('#advanced').hidden)advancedCache[selected+':'+choice()]=$('#advancedInput').value;
  selected=i;renderOriginal(i);configureInput();
  display(results.get(i));document.querySelector('nav .primary').disabled=busy||!supported.has(i);
};
run=async function(){
  if(busy||!supported.has(selected))return;
  const bench=selected, mode=$('#engineMode').value;
  if([4,5,6,9].includes(bench)&&mode!=='fallback'&&!confirm('O modo escolhido pode inicializar bibliotecas externas (Julia/PySR) e demorar. Continuar?'))return;
  busy=true;document.querySelector('nav .primary').disabled=true;$('#status').textContent='Executando no backend…';
  try{
    const input=complex()?JSON.parse($('#advancedInput').value):[0,17,18,19,20,21,23].includes(bench)?{}:{x:data.map(a=>a[0]),y:data.map(a=>a[1])};
    if(input.operation==='literature'&&input.allow_network===true&&!confirm('Enviar somente o texto da consulta à Crossref?')){$('#status').textContent='Consulta cancelada';return;}
    const r=await request('/api/run',{bench,data:input,mode,note:$('#note').value});results.set(bench,r);
    history=await request('/api/history');if(selected===bench)display(r);
    $('#status').textContent=r.status==='executado'?'Registro persistido · '+r.id.slice(0,12):'Falha registrada · '+r.id.slice(0,12);
  }catch(e){$('#result').textContent='Erro: '+e.message;$('#status').textContent='Operação não concluída'}
  finally{busy=false;document.querySelector('nav .primary').disabled=!supported.has(selected)}
};
exportRun=async function(){
  try{
    history=await request('/api/history');
    const records=await Promise.all(history.slice(0,50).map(async h=>({id:h.id,created:h.created,...await request('/api/evidence/'+h.id)})));
    let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({schema:1,records,note:$('#note').value},null,2)],{type:'application/json'}));a.download='heureka-evidencias.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  }catch(e){$('#result').textContent='Erro de exportação: '+e.message}
};
const importOriginal=$('#file').onchange;
$('#file').onchange=async e=>{results.clear();await importOriginal(e);advancedCache={};configureInput();if($('#status').textContent.startsWith('CSV importado'))$('#dataSource').textContent='CSV importado · '+data.length+' linhas; origem fornecida pelo usuário.'};
reset=function(){if(confirm('Reiniciar a tela e restaurar o exemplo? O SQLite será preservado.'))location.reload()};
let updateState=null;
function showUpdate(s){
  updateState=s;$('#updateAuto').checked=!!s.auto_check;
  $('#updateInfo').textContent=JSON.stringify(s,null,2);
  $('#updateStage').disabled=!(s.state==='disponivel'&&s.platform_supported);
  $('#updateIndicator').textContent=s.state==='disponivel'?'Atualização disponível':'Atualizações';
}
$('#updateIndicator').onclick=async()=>{
  $('#updateDialog').showModal();
  try{showUpdate(await request('/api/update/status'))}catch(e){$('#updateInfo').textContent=e.message}
};
$('#updateCheck').onclick=async()=>{
  $('#updateInfo').textContent='Consultando canal oficial…';
  try{showUpdate(await request('/api/update/check',{}))}catch(e){$('#updateInfo').textContent=e.message}
};
$('#updateAuto').onchange=async()=>{
  try{showUpdate(await request('/api/update/configure',{enabled:$('#updateAuto').checked}))}catch(e){$('#updateInfo').textContent=e.message}
};
$('#updateStage').onclick=async()=>{
  if(!updateState||!confirm('Baixar instalador oficial, verificar SHA-256 e criar backup do banco? Não será executado automaticamente.'))return;
  $('#updateStage').disabled=true;$('#updateInfo').textContent='Baixando e verificando…';
  try{const s=await request('/api/update/stage',{version:updateState.latest});$('#updateInfo').textContent=JSON.stringify(s,null,2)+'\nFeche o aplicativo e execute o instalador verificado.'}catch(e){$('#updateInfo').textContent=e.message;$('#updateStage').disabled=false}
};
request('/api/update/status').then(showUpdate).catch(()=>{});
setInterval(()=>request('/api/update/status').then(s=>{if(!$('#updateDialog').open)showUpdate(s)}).catch(()=>{}),15000);
request('/api/history').then(h=>{history=h;show(0)}).catch(e=>{$('#result').textContent='Backend indisponível: '+e.message;document.querySelector('nav .primary').disabled=true});
show(0);
})();
