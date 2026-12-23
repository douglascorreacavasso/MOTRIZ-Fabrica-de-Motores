
import pathlib, argparse, hashlib
parser=argparse.ArgumentParser();parser.add_argument('--workspace',required=True);args=parser.parse_args()
root=pathlib.Path(args.workspace).resolve()/'src'
pins={'mesa-ipc.cjs':'9b522f49e733d9c6c77a433aaf3fd0433a7c2fed16e675326b6034ba2298a9e4','project-intake.cjs':'f8b7a011ae22a8519b2b4f2430bf6c5d605f83eb96007d60ffc32c82955ecb8b','interface/project-brief.js':'edec4845b23b986fe683294943d241a22f7c4ce1356827f89c14751b3e9b558c'}
for rel,expected in pins.items():
 assert hashlib.sha256((root/rel).read_bytes()).hexdigest()==expected,('wrong base',rel)
assert not (root/'finite-controller-r2.cjs').exists()
(root/'finite-controller-r2.cjs').write_bytes((pathlib.Path(__file__).resolve().parent/'finite-controller-r2.cjs').read_bytes())
def edit(rel,a,b):
 p=root/rel;s=p.read_text(encoding='utf-8')
 assert s.count(a)==1,(rel,a[:80],s.count(a))
 p.write_text(s.replace(a,b),encoding='utf-8',newline='\n')
edit('mesa-ipc.cjs'," if(key==='importReceipt7'){"," if(key==='finiteProgram7'){return require('./finite-controller-r2.cjs').run(app,require('./project-intake.cjs'),d)}\n if(key==='importReceipt7'){")
p=root/'project-intake.cjs';s=p.read_text(encoding='utf8')
a="module.exports={VERSION,normalize,read,append,cards,recordAnalysis}"
assert s.count(a)==1
s=s.replace(a,"""function recordProgram(app,id,result){
 const rows=read(app),idx=rows.findIndex(r=>r.id===id);if(idx<0||rows[idx].status!=='queued'||result?.schema!=='rip.l7-02.program-proof.v2')throw Error('Projeto não está na fila ou prova inválida');
 rows[idx]={...rows[idx],status:'rip-program-verified',program:result};
 const f=file(app),tmp=f+'.'+crypto.randomUUID()+'.tmp';fs.writeFileSync(tmp,JSON.stringify(rows,null,2),{flag:'wx'});try{fs.renameSync(tmp,f)}catch(e){fs.unlinkSync(tmp);throw e}
 return rows[idx]
}
module.exports={VERSION,normalize,read,append,cards,recordAnalysis,recordProgram}""")
a="return read(app).map(r=>{const ext="
assert s.count(a)==1
# Preserve the three legacy cards and other intake rendering. Candidate remains incomplete.
s=s.replace(a,"return read(app).map(r=>{if(r.status==='rip-program-verified'){const f=pasta('intake-'+r.id,'Diretório escolhido pelo operador',r.root);return {id:'intake-'+r.id,tag:'Candidato finito RIP',nome:r.id,destino:r.status,resumo:r.objective,passos:[{titulo:'Recibo registrado',estado:'ok',detalhe:r.provenance},{titulo:'RIP → New API → quatro Fábricas',estado:'ok',detalhe:'Job '+r.program.job_id},{titulo:'Programa candidato verificado',estado:'ok',detalhe:r.program.source_sha256+'; 128 estados e 4 entradas inválidas'},{titulo:'Homologação geral e ativação',estado:'pendente',detalhe:'Não executa dados reais.'}],feitos:3,completo:false,registrado:true,pastas:[f],final:f}}const ext=")
p.write_text(s,encoding='utf8',newline='\n')
p=root/'interface'/'project-brief.js';s=p.read_text(encoding='utf8')
a="function download(value,suffix)"
assert s.count(a)==1
s=s.replace(a,"""const finite=document.createElement('section');finite.className='card';finite.innerHTML='<h3>MEGAZORD L7-02 — catálogo sintético (R2)</h3><p>Gera e verifica um candidato finito pelo New API e quatro Fábricas. Restrito à referência sintética e perfil de teste. Não instala nem ativa.</p><label><input type="checkbox" id="finite-confirm"> Confirmo a execução do candidato sintético local</label><button id="run-finite">Gerar e verificar programa finito pelo RIP</button><pre role="status" id="finite-result">Aguardando registro e confirmação.</pre>';host.append(finite);
$('run-finite').onclick=async()=>{if(!queued||!globalThis.Oficina||!$('finite-confirm').checked){$('finite-result').textContent='Registre e confirme o candidato sintético primeiro.';return}const b=$('run-finite');b.disabled=true;try{const r=await Oficina.call('finiteProgram7',{id:queued.id,confirmed:true});$('finite-result').textContent=JSON.stringify(r,null,2)}catch(e){$('finite-result').textContent=e.message}finally{b.disabled=false}};
function download(value,suffix)""")
p.write_text(s,encoding='utf8',newline='\n')
