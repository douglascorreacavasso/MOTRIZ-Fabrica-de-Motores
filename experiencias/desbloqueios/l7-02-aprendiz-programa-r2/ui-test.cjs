'use strict';
const {app,BrowserWindow,dialog,session}=require('electron'),fs=require('fs'),p=require('path'),assert=require('assert/strict'),crypto=require('crypto')
const root=p.resolve(process.env.RIP_L702_WORKSPACE),profile=p.join(root,'profile-visual');
assert(!fs.existsSync(profile),'fresh profile required');
for(const k of ['userData','appData','documents','downloads','temp','sessionData','logs']){let d=p.join(profile,k);fs.mkdirSync(d,{recursive:true});app.setPath(k,d)}
const fixture=p.join(root,'project-fixture');dialog.showOpenDialog=async()=>({canceled:false,filePaths:[fixture]});
const checks=[],ck=(name,v)=>{assert(v,name);checks.push(name)};
const timer=setTimeout(()=>app.exit(1),75000);
app.whenReady().then(async()=>{try{
 const blocked=[];session.defaultSession.webRequest.onBeforeRequest({urls:['http://*/*','https://*/*','ws://*/*','wss://*/*']},(d,cb)=>{blocked.push(d.url);cb({cancel:true})});
 const win=new BrowserWindow({show:false,width:1440,height:1200,webPreferences:{preload:p.join(root,'src','preload.cjs'),sandbox:true,contextIsolation:true,nodeIntegration:false}});
 require(p.join(root,'src','mesa-ipc.cjs'))(win);await win.loadFile(p.join(root,'src','interface','project-brief.html'));
 const run=s=>win.webContents.executeJavaScript(s),call=(k,d)=>run('Oficina.call('+JSON.stringify(k)+','+JSON.stringify(d||{})+')');
 const C=require(p.join(root,'src','finite-controller-r2.cjs'));
 const wait=async(fn)=>{for(let i=0;i<200;i++){if(await run(fn))return;await new Promise(r=>setTimeout(r,40))}throw Error('UI condition timeout '+fn)};
 const legacy=(await call('casos7'));ck('3 legacy cases preserved before',legacy.length===3);
 await run('(async()=>{for(const [id,val] of Object.entries('+JSON.stringify({id:C.ID,objective:C.OBJECTIVE,language:'Python',targetFile:'catalogue fixture',criteria:'Exhaustive finite state validation',interface:'RIP candidate only'})+')){const x=document.getElementById(id);x.value=val;x.dispatchEvent(new Event("input",{bubbles:true}))};const d=new DataTransfer();d.items.add(new File(['+JSON.stringify(C.REF)+'],"reference.txt",{type:"text/plain"}));const f=document.getElementById("attachments");f.files=d.files;f.dispatchEvent(new Event("change",{bubbles:true}));})()');
 await wait('document.getElementById("list").textContent.includes("reference.txt")');
 await run('document.getElementById("queue").click()');ck('real dossier prepared',await run('!document.getElementById("register-brief").disabled'));
 await run('document.getElementById("register-brief").click()');await wait('document.getElementById("analysis-result").textContent.includes("Projeto registrado na fila")');
 const cases=await call('casos7');ck('queued card in actual RIP registry',cases.length===4&&cases.at(-1).destino==='queued');
 await assert.rejects(()=>call('finiteProgram7',{id:C.ID,confirmed:false}),/restrito ou não confirmado/);checks.push('IPC denied unconfirmed');
 await run('document.getElementById("run-finite").click()');ck('UI denied unconfirmed',await run('document.getElementById("finite-result").textContent.includes("confirme")'));
 await run('document.getElementById("finite-confirm").click();document.getElementById("run-finite").scrollIntoView({block:"center"})');
 fs.writeFileSync(p.join(root,'proof-before.png'),(await win.webContents.capturePage()).toPNG());
 await run('document.getElementById("run-finite").click()');
 await wait('document.getElementById("finite-result").textContent.includes("source_sha256")');
 const result=JSON.parse(await run('document.getElementById("finite-result").textContent'));
 ck('candidate proof real UI',result.verified_states===128&&result.invalid_inputs===4&&result.holdout_states===217&&result.false_accept===0&&result.activated===false&&result.idempotent===false);
 const registered=await call('casos7');ck('same registry card updated',registered.length===4&&registered.at(-1).destino==='rip-program-verified'&&registered.at(-1).feitos===3&&!registered.at(-1).completo);
 const rows=JSON.parse(fs.readFileSync(p.join(app.getPath('userData'),'project-intake-v1.json'),'utf8'));ck('registry persisted once',rows.length===1&&rows[0].program.job_id===result.job_id);
 const output=p.join(app.getPath('userData'),'l7-02-catalogue-r2.py');
 ck('source bytes bound to registry',crypto.createHash('sha256').update(fs.readFileSync(output)).digest('hex')===result.source_sha256);
 await run('document.getElementById("finite-result").scrollIntoView({block:"end"})'); await new Promise(r=>setTimeout(r,500));
 fs.writeFileSync(p.join(root,'proof-after.png'),(await win.webContents.capturePage()).toPNG());
 await run('document.getElementById("run-finite").click()');await wait('document.getElementById("finite-result").textContent.includes(\'"idempotent": true\')');
 ck('duplicate UI action reuses verified receipt',JSON.parse(await run('document.getElementById("finite-result").textContent')).job_id===result.job_id);
 await assert.rejects(()=>call('finiteProgram7',{id:'unrelated-project',confirmed:true}),/restrito ou não confirmado/);checks.push('IPC denied project outside fixture');
 ck('legacy cards unchanged',JSON.stringify((await call('casos7')).slice(0,3))===JSON.stringify(legacy));
 ck('renderer no network',blocked.length===0);
 ck('no activation or complete project claim',result.activated===false&&registered.at(-1).completo===false);
 fs.writeFileSync(p.join(root,'ui-proof.json'),JSON.stringify({checks,pass:checks.length,receipt:result,card:{id:registered.at(-1).id,destino:registered.at(-1).destino,completo:registered.at(-1).completo,feitos:registered.at(-1).feitos},legacy:3},null,2));clearTimeout(timer);app.exit(0);
 }catch(e){console.error(e.stack);clearTimeout(timer);app.exit(1)}})
