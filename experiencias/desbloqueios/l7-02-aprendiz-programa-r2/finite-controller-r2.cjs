'use strict';
const fs=require('fs'),p=require('path'),crypto=require('crypto'),http=require('http');
const ID='l7-02-catalogue-r2', REF='L7-02 R2: catalogue review finite fixture; synthetic; no activation.\n', OBJECTIVE='Validar a geração finita de um catálogo sintético autoral';
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const hash=sha(REF), OP='motriz.aprendiz.program.catalogue-r2';
let active=false;
function validate(entry,d){
 if(process.env.RIP_L702_ENABLED!=='1'||!entry||entry.id!==ID||d.id!==ID||d.confirmed!==true||Object.keys(d).sort().join(',')!=='confirmed,id')throw Error('Candidato L7-02 restrito ou não confirmado');
 if(entry.objective!==OBJECTIVE||entry.provenance!=='RIP Bancada Dossiê Multimídia — candidata local'||!entry.evidence.includes(hash))throw Error('Referência sintética não vinculada');
 const root=fs.realpathSync(process.env.RIP_L702_ROOT||'');
 if(fs.realpathSync(entry.root)!==root)throw Error('Projeto fora do sandbox L7-02');
 const port=Number(process.env.RIP_L702_PORT),token=process.env.RIP_L702_TOKEN;
 if(!Number.isInteger(port)||port<1024||port>65535||typeof token!=='string'||token.length<20)throw Error('Serviço local não configurado');
 return {port,token};
}
function request(cfg,url,payload){
 return new Promise((resolve,reject)=>{
  const bytes=payload===undefined?null:Buffer.from(JSON.stringify(payload));
  const req=http.request({host:'127.0.0.1',port:cfg.port,path:url,method:bytes?'POST':'GET',headers:{Authorization:'Bearer '+cfg.token,'Content-Type':'application/json',...(bytes?{'Content-Length':bytes.length}:{})},timeout:5000},res=>{
   let chunks=[],n=0;res.on('data',c=>{n+=c.length;if(n>100000){req.destroy(Error('Resposta maior que o limite'));return}chunks.push(c)});
   res.on('end',()=>{try{if(res.statusCode<200||res.statusCode>=300)throw Error('New API recusou a operação: HTTP '+res.statusCode);resolve(JSON.parse(Buffer.concat(chunks).toString('utf8')))}catch(e){reject(e)}});res.on('error',reject)
  });req.on('timeout',()=>req.destroy(Error('New API timeout')));req.on('error',reject);req.end(bytes||undefined)
 })
}
async function run(app,registry,d){
 const entry=registry.read(app).find(x=>x.id===d.id),cfg=validate(entry,d);
 const output=p.join(app.getPath('userData'),'l7-02-catalogue-r2.py');
 if(entry.status==='rip-program-verified'){
  if(!fs.existsSync(output)||sha(fs.readFileSync(output))!==entry.program.source_sha256)throw Error('Artefato previamente verificado não corresponde ao recibo');
  return {...entry.program,idempotent:true}
 }
 if(entry.status!=='queued'||active||fs.existsSync(output))throw Error('Projeto não está na fila ou há candidato já existente');
 active=true;let wrote=false;
 try{
  const queued=await request(cfg,'/api/jobs',{operation:OP,input:{family:'catalogue',reference_sha256:hash}});
  if(!/^[a-f0-9-]{12,80}$/.test(queued.id))throw Error('Identificador de job inválido');
  let job;for(let i=0;i<120;i++){job=await request(cfg,'/api/jobs/'+queued.id);if(!['queued','running'].includes(job.status))break;await new Promise(r=>setTimeout(r,125))}
  if(job?.status!=='completed')throw Error('Job não comprovado');
  const x=job.result, s=x?.source;
  if(x?.schema!=='motriz.l7-02.catalogue-result.v2'||x.reference_sha256!==hash||x.request_id!==ID||typeof s!=='string'||s.length>16000||sha(s)!==x.source_sha256||x.verified_states!==128||x.invalid_inputs!==4||x.false_accept!==0||x.holdout_states!==217||x.replay_guard_proof!==true||x.activated!==false||!x.factories?.graph||x.factories.recipe_conformity!==true||x.factories.formula_scores?.acerto!==1||!Array.isArray(x.factories.meta_terms))throw Error('Recibo de verificação finita incompleto');
  const result={schema:'rip.l7-02.program-proof.v2',job_id:queued.id,reference_sha256:hash,source_sha256:x.source_sha256,verified_states:x.verified_states,invalid_inputs:x.invalid_inputs,successes:x.successes,holdout_states:x.holdout_states,false_accept:x.false_accept,factory_checks:4,replay_guard_proof:x.replay_guard_proof,activated:false};
  fs.writeFileSync(output,s,{encoding:'utf8',flag:'wx'});wrote=true;
  if(sha(fs.readFileSync(output))!==result.source_sha256)throw Error('Artefato difere do recibo');
  registry.recordProgram(app,ID,result);wrote=false;
  return {...result,idempotent:false}
 }catch(e){if(wrote){try{fs.unlinkSync(output)}catch{}}throw e}finally{active=false}
}
module.exports={run,ID,OBJECTIVE,REF};
