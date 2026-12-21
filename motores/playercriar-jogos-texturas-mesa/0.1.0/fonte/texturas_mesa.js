'use strict';
(function(){
const M=window.PlayerTexture,{h}=App;let box,p,project,library=[],id=null,history=[],future=[],seq=0;
const $=s=>box.querySelector(s),clone=o=>JSON.parse(JSON.stringify(o));
const status=s=>$('[data-t-status]').textContent=s;
function store(){App.p.textureStudio={draft:clone(p),library:clone(library)};App.mudou();}
function edit(d){voxelEpoch++;$('[data-t-compare]').replaceChildren();history.push(clone(p));if(history.length>24)history.shift();future=[];p=M.normalize({...p,...d});store();render();}
function undo(){voxelEpoch++;if(history.length){future.push(clone(p));p=history.pop();store();render();}}
function redo(){voxelEpoch++;if(future.length){history.push(clone(p));p=future.pop();store();render();}}
let drawing=null;
function point(e){const r=e.currentTarget.getBoundingClientRect();return [Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))];}
function begin(e){if(e.button!==0||drawing)return;const kind=$('[data-t-brush]').value;drawing={pointer:e.pointerId,project,points:[point(e)],settings:{kind,radius:+$('[data-t-radius]').value,strength:+$('[data-t-strength]').value,hardness:+$('[data-t-hard]').value,color:$('[data-t-ink]').value}};e.currentTarget.setPointerCapture(e.pointerId);status('Desenhando — solte para aplicar.');}
function drag(e){if(!drawing||drawing.pointer!==e.pointerId)return;const q=point(e),prev=drawing.points[drawing.points.length-1];if(drawing.points.length<8191&&Math.hypot(q[0]-prev[0],q[1]-prev[1])>.001)drawing.points.push(q);}
function finish(e){if(!drawing||drawing.pointer!==e.pointerId)return;const d=drawing;drawing=null;if(d.project!==project)return;try{d.points.push(point(e));const result=M.strokePath(p,d.points,d.settings);edit({strokes:result.recipe.strokes});status(result.added+' marcas aplicadas em uma operação.'+(result.limited?' Limite de 128 marcas atingido; traço truncado.':''));}catch(err){status(err.message);}}
function cancel(){drawing=null;}
function currentPhase(){return App.p.fases?.[App.p.faseAtual||0];}
function applyTile(){const f=currentPhase();if(!f||App.p.dimensao==='3d'||App.p.genero==='3d'){status('Aplicação direta disponível nas fases 2D.');return;}const ch=$('[data-t-tile]').value;f.texturasTiles={...(f.texturasTiles||{}),[ch]:clone(p)};App.mudou();status('Receita independente aplicada ao tipo '+ch+' na fase atual. Abra Mesa 2D ou Testar.');}
function restoreTile(){const f=currentPhase();if(f?.texturasTiles){delete f.texturasTiles[$('[data-t-tile]').value];App.mudou();}status('Material padrão restaurado para o tipo escolhido.');}
function cellAction(clear){try{const f=currentPhase();if(!f||App.p.dimensao==='3d'||App.p.genero==='3d')throw Error('Abra uma fase 2D');const x=Number($('[data-t-x]').value),y=Number($('[data-t-y]').value);f.texturasCells=M.setCell(f,x,y,clear?null:p);App.mudou();status(clear?'Variação local removida; volta ao material do tipo.':'Material independente aplicado à célula '+x+', '+y+'. Abra Mesa 2D ou Testar.');}catch(e){status(e.message);}}
function add(){const name=$('[data-t-name]').value.trim().slice(0,80)||'Material '+(library.length+1);const entry={id:Date.now().toString(36)+'-'+(++seq),name,recipe:clone(p),parent:id};library.push(entry);id=entry.id;store();render();status('Nova cópia independente salva.');}
function select(){const entry=library.find(a=>a.id===$('[data-t-library]').value);if(entry){id=entry.id;edit({voxel:null,reference:null,...M.normalize(entry.recipe)});$('[data-t-name]').value=entry.name;}}
function download(name,blob){const u=URL.createObjectURL(blob),a=h('a',{href:u,download:name});document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000);}
let highWorker=null;
function cancelHigh(announce=true){if(highWorker){highWorker.terminate();highWorker=null;if(announce)status('Exportação de alta resolução cancelada.');}}
function exportHigh(recipe,size,map){
 if(highWorker){status('Já existe uma exportação de alta resolução em andamento.');return;}
 const q=project;try{
  const w=new Worker('engines/texture_png_worker.js');highWorker=w;
  const finish=()=>{w.terminate();if(highWorker===w)highWorker=null;};
  w.onmessage=e=>{if(highWorker!==w||project!==q||App.p!==q){finish();return;}const d=e.data;
   if(d.error){finish();status(d.error);}
   else if(d.done){finish();download('player-'+map+'-'+size+'.png',d.blob);status('PNG nativo gerado: '+d.width+' × '+d.height+' · '+(d.blob.size/1048576).toFixed(2)+' MiB');}
   else status('Gerando '+map+' '+size+' px: '+d.progress+'%'+(d.progress===100?' · finalizando PNG':''));
  };
  w.onerror=e=>{if(highWorker===w){finish();status('Falha no worker PNG: '+(e.message||'indisponível'));}};
  w.postMessage({recipe,size,map});
 }catch(e){cancelHigh(false);status(e.message);}
}
function exportMap(){const map=$('[data-t-map]').value,size=+$('[data-t-size]').value;const recipe=clone(p);status('Gerando '+map+' '+size+' px…');if(size>2048){exportHigh(recipe,size,map);return;}setTimeout(()=>{try{const c=M.canvas(recipe,size,map);c.toBlob(b=>{if(b){download('player-'+map+'-'+size+'.png',b);status('PNG gerado: '+size+' × '+size);}else status('Falha ao codificar PNG');},'image/png');}catch(e){status(e.message);}},20);}

let packageBusy=false;
async function exportPackage(studio=false){
 if(packageBusy)return;const q=project,recipe=clone(p),size=+$('[data-t-size]').value;
 const say=t=>{if(project===q&&App.p===q)status(t);};
 try{
  if(studio===true&&(recipe.level<5||size<128))throw Error('Studio exige N5–N10 e 128–1024 px');
  const manifest=M.packageManifest(recipe,size),entries=[],enc=new TextEncoder();
  packageBusy=true;
  for(const m of manifest.maps){
   say('Pacote: gerando '+m.id+' ('+(entries.length+1)+'/'+manifest.maps.length+')…');
   await new Promise(resolve=>setTimeout(resolve,0));
   if(project!==q||App.p!==q)throw Error('Projeto alterado; exportação cancelada');
   const cv=M.canvas(recipe,size,m.id),b=await new Promise((resolve,reject)=>cv.toBlob(x=>x?resolve(x):reject(Error('Falha PNG')),'image/png'));
   const data=new Uint8Array(await b.arrayBuffer());m.bytes=data.length;m.crc32=M.crc32(data).toString(16).padStart(8,'0');entries.push({name:m.file,data});
   cv.width=cv.height=1;
  }
  if(project!==q||App.p!==q)return;
  entries.push({name:'manifest.json',data:enc.encode(JSON.stringify(manifest,null,2))},{name:'recipe.json',data:enc.encode(JSON.stringify(recipe,null,2))});
  const zip=M.zipStore(entries);if(studio===true){const pack=PlayerStudioMaterialBridge.toStudio(zip);download('studio-material-player-N'+recipe.level+'.json',new Blob([JSON.stringify(pack)],{type:'application/json'}));say('Pacote Studio exportado: seis mapas reais e receita PLAYER de origem.');return;}download('player-material-N'+recipe.level+'-'+size+'.zip',new Blob([zip],{type:'application/zip'}));say('Pacote exportado: '+manifest.maps.length+' mapas PNG, receita e manifesto.');
 }catch(e){say(e.message);}finally{packageBusy=false;}
}
async function importPackageFile(file){
 if(!file)return;const q=project,token=++voxelEpoch;
 try{
  if(file.size>128*1024*1024)throw Error('ZIP excede 128 MiB');
  status('Verificando pacote e integridade dos mapas…');
  const data=new Uint8Array(await file.arrayBuffer());
  if(q!==project||App.p!==q||token!==voxelEpoch)return;
  const decoder=new TextDecoder('utf-8',{fatal:true}),result=M.readMaterialPackage(data,b=>decoder.decode(b));
  edit({voxel:null,reference:null,...result.recipe});status('Pacote verificado: '+result.mapCount+' mapas. Receita importada; mapas são regenerados pelo PLAYER. Desfazer disponível.');
 }catch(e){if(q===project&&App.p===q&&token===voxelEpoch)status(e.message);}
}
async function importStudioPack(file){
 if(!file)return;const q=project,token=++voxelEpoch;
 try{if(file.size>128*1024*1024)throw Error('Pacote Studio excede 128 MiB');
 const result=PlayerStudioMaterialBridge.toPlayer(JSON.parse(await file.text()));
 if(q!==project||App.p!==q||token!==voxelEpoch)return;
 edit({voxel:null,reference:null,...result.recipe});status('Receita PLAYER recuperada do Studio, '+result.mapCount+' mapas originais verificados por CRC. O PLAYER regenera os mapas.');
 }catch(e){if(q===project&&App.p===q&&token===voxelEpoch)status(e.message);}
}
async function importRecipeFile(file){
 if(!file)return;const q=project,token=++voxelEpoch;
 try{if(file.size>2*1024*1024)throw Error('Receita deve ter até 2 MiB');const next=M.importRecipe(JSON.parse(await file.text()));
 if(q!==project||App.p!==q||token!==voxelEpoch)return;
 edit({voxel:null,reference:null,...next});status('Receita importada na área de trabalho; Desfazer preserva a anterior.');
 }catch(e){if(q===project&&token===voxelEpoch)status(e.message);}
}

function compare(){try{if(p.voxel&&!p.reference)throw Error('Importe a referência N10 antes de comparar os níveis.');const area=$('[data-t-compare]');area.replaceChildren();for(let level=1;level<=10;level++){const q=M.normalize({...p,schema:2,level}),cv=M.canvas(q,128,'albedo'),lit=M.previewCanvas(q,128);cv.style.width=lit.style.width='100%';area.append(h('div',{},h('strong',{},'N'+level+' · '+(p.voxel?(level===1?'Voxel':level===10?'Referência':'Transição'):M.profiles[level-1][0])),h('small',{},'Albedo'),cv,h('small',{},'Luz / óptica aproximada'),lit));}status('Comparação R32: albedo e iluminação aproximada; materiais ópticos ativos exibem transmissão sobre xadrez, dispersão e emissão. Não é ray tracing nem homologação N10.');}catch(e){status(e.message);}}
function render(){if(p.voxel)$('[data-t-voxel]').value=p.voxel.id;const opt=$('[data-t-physical]');opt.checked=p.voxel?.physical===true;opt.disabled=!p.voxel||!M.supportedPhysicalKinds.includes(p.voxel.id);for(const el of box.querySelectorAll('[data-t-k]')){el.value=p[el.dataset.tK];el.disabled=p.level<+(el.dataset.min||1);}for(const opt of $('[data-t-brush]').options)opt.disabled=p.level<M.brushes[opt.value];if(p.level<M.brushes[$('[data-t-brush]').value])$('[data-t-brush]').value='paint';const maps=M.mapsFor(p),select=$('[data-t-map]'),prev=select.value;select.replaceChildren(...maps.map(m=>h('option',{value:m},m)));select.value=maps.includes(prev)?prev:'albedo';const cv=$('canvas'),ctx=cv.getContext('2d');ctx.drawImage(M.canvas(p,128,select.value),0,0,cv.width,cv.height);const profile=M.inspectProfile(p);$('[data-t-profile]').textContent='Gerador V'+p.schema+' · '+(M.materialCatalog.some(m=>m.id===p.kind)?'Catálogo R40: superfície procedural, não escaneada · ':'')+profile.capability+(profile.missing.length?' | Pendente: '+profile.missing.join('; '):'');const goal=M.levels[p.level-1],size=+$('[data-t-size]').value;$('[data-t-info]').textContent='N'+p.level+' · alvo '+(goal||'cor sólida')+' · exportação '+size+' px · estimativa RGBA + mipmaps: '+(M.estimate(size,maps.length)/1048576).toFixed(1)+' MiB. '+(size>2048?'PNG individual nativo por faixas; ZIP continua até 1024 px. Referências importadas mantêm sua resolução original.':'');const lib=$('[data-t-library]');lib.replaceChildren(h('option',{value:''},'Selecione uma receita'),...library.map(a=>h('option',{value:a.id},a.name)));lib.value=id||'';}
let voxelEpoch=0;
function pixels(img,size,nearest=false){
 const cv=document.createElement('canvas');cv.width=cv.height=size;const ctx=cv.getContext('2d');ctx.imageSmoothingEnabled=!nearest;
 ctx.fillStyle='#000';ctx.fillRect(0,0,size,size);ctx.drawImage(img,0,0,size,size);
 const b=ctx.getImageData(0,0,size,size).data;let hex='';for(let i=0;i<b.length;i+=4)for(let k=0;k<3;k++)hex+=b[i+k].toString(16).padStart(2,'0');return hex;
}
function imageFrom(src){return new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=()=>reject(Error('Imagem inválida'));img.src=src;});}
async function selectVoxel(file=null,bundled=false){
 const token=++voxelEpoch,q=project;try{
 const entry=M.voxelCatalog.find(x=>x.id===$('[data-t-voxel]').value);
 const local=bundled?M.bundledReference(entry.id):null;
 if(bundled&&!local)throw Error('Ainda não existe referência local deste material.');
 const src=local?local.source:$('[data-t-voxel-source]').value.trim(),lic=local?local.license:$('[data-t-voxel-license]').value.trim();
 if(file&&(!src||!lic))throw Error('Informe origem e licença/autorização da imagem N10');
 if(file&&(file.size>20*1024*1024||!/^image\/(png|jpeg|webp)$/.test(file.type)))throw Error('Use PNG, JPEG ou WebP até 20 MiB');
 const low=await imageFrom('data:image/png;base64,'+entry.png);let ref=null;
 if(file){const url=URL.createObjectURL(file);try{const img=await imageFrom(url);if(img.naturalWidth*img.naturalHeight>32000000||img.naturalWidth!==img.naturalHeight)throw Error('Use recorte quadrado até 32 MP');ref={version:1,pyramid:Object.fromEntries([4,8,16,32,64,128,256].map(n=>[n,pixels(img,n)]))};}finally{URL.revokeObjectURL(url);}}
 if(local){const img=await imageFrom(local.file);if(img.naturalWidth!==local.width||img.naturalHeight!==local.height)throw Error('Dimensões da referência local divergentes');ref={version:1,pyramid:Object.fromEntries([4,8,16,32,64,128,256].map(n=>[n,pixels(img,n)]))};}
 if(token!==voxelEpoch||q!==project)return;
 const next=M.voxelRecipe(entry.id,pixels(low,48,true),ref,src,lic);
 edit({...next,reference:next.reference||null,strokes:[]});$('[data-t-name]').value=entry.name;
 if(local){$('[data-t-voxel-source]').value=src;$('[data-t-voxel-license]').value=lic;}
 status(local?'Referência local '+local.asset+' carregada; prévia candidata, não homologada. Compare N1–N10.':file?'Duas âncoras carregadas; compare os níveis.':'N1 CC0 carregado; importe uma referência N10.');
 }catch(e){if(token===voxelEpoch&&q===project)status(e.message);}
}
let fireTimer=null,firePhase=0,fire= M.fireRecipe();
function stopFire(){clearInterval(fireTimer);fireTimer=null;}
function drawFire(){
 const cv=$('[data-t-fire-preview]');cv.getContext('2d').putImageData(new ImageData(M.fireFrame(fire,128,firePhase),128,128),0,0);
}
function syncFire(){
 $('[data-t-fire-type]').value=fire.type;$('[data-t-fire-level]').value=fire.level;
 $('[data-t-fire-intensity]').value=fire.intensity;$('[data-t-fire-wind]').value=fire.wind;drawFire();
}
function changeFire(d){stopFire();fire=M.fireRecipe({...fire,...d});firePhase=0.35;syncFire();}
function playFire(){
 stopFire();firePhase=0;drawFire();fireTimer=setInterval(()=>{
  firePhase+=1/24;
  if(fire.type==='burst'&&firePhase>=1){firePhase=1;drawFire();stopFire();return;}
  firePhase%=1;drawFire();
 },83);
}
function exportFire(map){
 try{const q=M.fireSheet(fire,128,8,map),cv=document.createElement('canvas');cv.width=q.width;cv.height=q.height;cv.getContext('2d').putImageData(new ImageData(q.data,q.width,q.height),0,0);
 cv.toBlob(b=>{if(b)download('player-fire-'+fire.type+'-N'+fire.level+'-'+map+'-8f.png',b);},'image/png');
 status('Atlas 4×2; quadros de 128 px em ordem de leitura. '+(fire.type==='burst'?'Execução única.':'Loop.'));
 }catch(e){status(e.message);}
}
const slider=(key,label,min,max,step,level)=>h('label',{style:{display:'grid',gap:'3px'}},label+' · N'+level,h('input',{type:'range',min,max,step,'data-t-k':key,'data-min':level,onchange:e=>edit({[key]:+e.target.value})}));
App.mesa('texturestudio',{nome:'Oficina de texturas',icone:'▧',grupo:'Construir',precisaProjeto:true,dica:'Fabrique mapas PNG, receitas e variações sem IA.',montar(el){box=el;box.append(h('h2',{},'Oficina de texturas — PLAYER'),h('p',{},'Geradores procedurais determinísticos: mapas de textura calculados, não digitalizações fotográficas nem medições físicas. Aplicação em 2D, blocos 3D e editor de malhas.'),h('div',{style:{display:'flex',gap:'8px',flexWrap:'wrap'}},h('select',{'data-t-k':'level',onchange:e=>edit({level:+e.target.value})},...M.profiles.map((q,i)=>h('option',{value:i+1},'N'+(i+1)+' — '+q[0]))),h('select',{'data-t-k':'kind',onchange:e=>edit((p.schema===2||M.materialCatalog.some(m=>m.id===e.target.value))?{voxel:null,reference:null,...M.preset(e.target.value,p.level,p.seed),strokes:p.strokes}:{voxel:null,reference:null,kind:e.target.value,metal:e.target.value==='metal'?1:0})},...M.allKinds.map((k,i)=>h('option',{value:k},['Pedra','Tijolo','Madeira','Metal','Concreto','Ladrilho','Tecido'][i]||M.materialCatalog.find(m=>m.id===k)?.name||k))),h('input',{type:'color','data-t-k':'color',onchange:e=>edit({color:e.target.value})}),h('input',{type:'number',min:0,max:2147483647,'data-t-k':'seed',title:'Semente',onchange:e=>edit({seed:+e.target.value})}),h('button',{onclick:()=>edit({seed:(p.seed+1)%2147483647})},'Nova variação'),h('button',{onclick:()=>{if(p.schema===2){status('A receita já utiliza o gerador revisado.');return;}edit({schema:2});status('Cópia de trabalho migrada; Desfazer retorna ao gerador antigo.');}},'Atualizar receita para V2'),h('button',{onclick:undo},'Desfazer'),h('button',{onclick:redo},'Refazer')),h('div',{style:{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(150px,1fr))',gap:'8px'}},slider('detail','Detalhe multiescala',0,1,.05,3),slider('relief','Intensidade de relevo',0,1,.05,4),slider('cols','Colunas',2,24,1,3),slider('rows','Fileiras',2,24,2,3),slider('joint','Juntas',.005,.15,.005,3),slider('irregular','Irregularidade',0,1,.05,3),slider('rough','Rugosidade',.04,1,.02,5),slider('metal','Metalicidade',0,1,.05,5),slider('wear','Desgaste',0,1,.05,6),slider('wet','Umidade',0,1,.05,6),slider('moss','Musgo',0,1,.05,7)),h('div',{style:{display:'flex',gap:'12px',flexWrap:'wrap',marginTop:'12px'}},h('canvas',{width:320,height:320,onpointerdown:begin,onpointermove:drag,onpointerup:finish,onpointercancel:cancel,onlostpointercapture:cancel,style:{width:'min(320px,100%)',border:'1px solid #46758b',cursor:'crosshair',touchAction:'none'}}),h('div',{},h('p',{},'Mapa individual (prévia 128 px)'),h('select',{'data-t-map':'',onchange:render}),h('p',{},'Resolução de saída'),h('select',{'data-t-size':'',onchange:render},...(M.nativeSizes.map(s=>h('option',{value:s,selected:s===512},s+' px')))),h('button',{onclick:exportMap},'Exportar mapa PNG'),h('button',{onclick:()=>cancelHigh()},'Cancelar PNG 4K/8K'),h('button',{onclick:()=>download('player-receita.json',new Blob([JSON.stringify(p,null,2)],{type:'application/json'}))},'Exportar receita'),h('button',{onclick:exportPackage},'Exportar pacote ZIP PBR'),h('button',{onclick:()=>exportPackage(true)},'Exportar material para Studio (N5–N10)'),h('label',{},'Retornar material PLAYER do Studio ',h('input',{type:'file',accept:'.json,application/json',onchange:e=>{const f=e.target.files[0];e.target.value='';importStudioPack(f);}})),h('label',{},'Importar receita JSON ',h('input',{type:'file',accept:'.json,application/json',onchange:e=>{const f=e.target.files[0];e.target.value='';importRecipeFile(f);}})),h('label',{},'Importar pacote ZIP ',h('input',{type:'file',accept:'.zip,application/zip',onchange:e=>{const f=e.target.files[0];e.target.value='';importPackageFile(f);}})),h('small',{},'ZIP PLAYER: todos os mapas até 1024 px; valida integridade e importa receita, sem alterar o arquivo original.'))),h('p',{'data-t-info':''}),h('p',{'data-t-profile':''}),h('button',{onclick:compare},'Comparar N1–N10 — albedo e iluminação'),h('button',{onclick:()=>{try{const area=$('[data-t-compare]');area.replaceChildren();for(const [label,opts] of [['Luz sem óptica',{optical:false}],['Óptica · instante 0',{time:0}],['Óptica · instante 2',{time:2}]]){const cv=M.previewCanvas(p,128,opts);cv.style.width='100%';area.append(h('div',{},h('strong',{},label),cv));}status('R32: comparação ilustrativa de transmissão, dispersão e emissão. Ative mapas físicos em gelo, neve, lava ou água.');}catch(e){status(e.message);}}},'Comparar óptica / tempo'),h('div',{'data-t-compare':'',style:{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(100px,1fr))',gap:'8px'}}),h('h3',{},'Pincéis inteligentes'),h('p',{},'Clique ou arraste na prévia; solte para aplicar um traço completo. Os canais relacionados são recalculados; as marcas são periódicas nas bordas.'),h('div',{style:{display:'flex',flexWrap:'wrap',gap:'8px'}},h('select',{'data-t-brush':''},...Object.entries(M.brushes).map(([k,n],i)=>h('option',{value:k},['Cor','Elevação','Rachadura','Ferrugem','Umidade','Poeira','Musgo'][i]+' · N'+n))),h('label',{},'Cor ',h('input',{type:'color','data-t-ink':'',value:'#ffb070'})),h('label',{},'Raio ',h('input',{type:'range','data-t-radius':'',min:.01,max:.35,step:.01,value:.12})),h('label',{},'Intensidade ',h('input',{type:'range','data-t-strength':'',min:0,max:1,step:.05,value:.8})),h('label',{},'Dureza ',h('input',{type:'range','data-t-hard':'',min:0,max:1,step:.05,value:.3})),h('button',{onclick:()=>edit({strokes:[]})},'Limpar marcas')),h('h3',{},'Biblioteca voxel → referência real'),h('p',{},'Base Kenney CC0, análoga a blocos Minecraft. Importe uma referência quadrada de albedo autorizada. Gelo, neve, lava e água são distintos. N10 nesta prévia: até 256 px, sem homologação física.'),h('select',{'data-t-voxel':'',onchange:()=>{voxelEpoch++;const entry=M.voxelCatalog.find(x=>x.id===$('[data-t-voxel]').value);$('[data-t-voxel-source]').value=entry?.candidate||'';status(entry?.query||'');}},...M.voxelCatalog.map(x=>h('option',{value:x.id},x.name))),h('button',{onclick:()=>selectVoxel()},'Carregar N1 voxel'),h('button',{onclick:()=>selectVoxel(null,true)},'Carregar par N1 + referência local'),h('p',{},'R31: seis referências CC0 incluídas no programa; são prévias de albedo, algumas procedurais. O botão carrega o par sem internet.'),h('input',{'data-t-voxel-source':'',placeholder:'Origem / URL N10'}),h('input',{'data-t-voxel-license':'',placeholder:'Licença / autorização'}),h('label',{},'Importar referência N10 ',h('input',{type:'file',accept:'image/png,image/jpeg,image/webp',onchange:e=>{const f=e.target.files[0];e.target.value='';if(f)selectVoxel(f);}})),h('button',{onclick:()=>{voxelEpoch++;edit({voxel:null,reference:null});}},'Voltar ao procedural'),h('label',{},h('input',{type:'checkbox','data-t-physical':'',onchange:e=>{if(p.voxel)edit({voxel:{...p.voxel,physical:e.target.checked}});}}),' Mapas físicos experimentais R28/R30 (12 materiais)'),h('p',{},'Relevo, rugosidade, transmissão, emissão e dispersão são estimativas procedurais; não são medições da foto. Argila: controle Umidade altera fissuras e rugosidade. Não certifica render N10.'),h('h3',{},'Estúdio de fogo animado — R29'),h('p',{},'Efeito 2D independente da malha: chama, fogo rasteiro e expansão/dissipação. N1 pixelado; níveis maiores são aproximações procedurais, não simulação 3D ou N10 certificado.'),h('canvas',{'data-t-fire-preview':'',width:128,height:128,style:{width:'256px',imageRendering:'pixelated',background:'#15151b'}}),h('select',{'data-t-fire-type':'',onchange:e=>changeFire({type:e.target.value})},...M.fireTypes.map((x,i)=>h('option',{value:x},['Chama','Fogo rasteiro','Explosão estilizada'][i]))),h('label',{},'Nível ',h('input',{'data-t-fire-level':'',type:'number',min:1,max:10,onchange:e=>changeFire({level:+e.target.value})})),h('label',{},'Intensidade ',h('input',{'data-t-fire-intensity':'',type:'range',min:.2,max:1,step:.05,onchange:e=>changeFire({intensity:+e.target.value})})),h('label',{},'Vento ',h('input',{'data-t-fire-wind':'',type:'range',min:-.35,max:.35,step:.05,onchange:e=>changeFire({wind:+e.target.value})})),h('button',{onclick:playFire},'Animar'),h('button',{onclick:stopFire},'Parar efeito'),h('button',{onclick:()=>{if(App.p!==project)return;App.p.fireStudio=clone(fire);App.mudou();status('Receita de fogo salva no projeto.');}},'Salvar receita do fogo'),h('button',{onclick:()=>exportFire('rgba')},'Exportar atlas RGBA'),h('button',{onclick:()=>exportFire('emission')},'Exportar atlas emissão'),h('button',{onclick:()=>exportFire('smoke')},'Exportar atlas fumaça'),h('h3',{},'Biblioteca de receitas'),h('input',{'data-t-name':'',placeholder:'Nome do material'}),h('button',{onclick:add},'Salvar cópia / variação'),h('select',{'data-t-library':'',onchange:select}),h('button',{onclick:()=>App.Bau.adicionar({nome:$('[data-t-name]').value||'Material '+p.kind,tipo:'receita_textura',dados:clone(p)})},'Guardar no baú'),h('h3',{},'Aplicar à fase 2D atual'),h('select',{'data-t-tile':''},h('option',{value:'#'},'Chão'),h('option',{value:'B'},'Tijolos / paredes'),h('option',{value:'='},'Plataformas')),h('button',{onclick:applyTile},'Aplicar receita'),h('button',{onclick:restoreTile},'Restaurar padrão'),h('h3',{},'Variação localizada'),h('p',{},'Coordenadas da fase, começando em 0 (coluna X, linha Y). A alteração fica restrita à célula do tipo escolhido.'),h('label',{},'X ',h('input',{type:'number',min:0,step:1,value:0,'data-t-x':'',style:{width:'85px'}})),h('label',{},'Y ',h('input',{type:'number',min:0,step:1,value:0,'data-t-y':'',style:{width:'85px'}})),h('button',{onclick:()=>cellAction(false)},'Aplicar nesta célula'),h('button',{onclick:()=>cellAction(true)},'Remover variação local'),h('p',{'data-t-status':'',role:'status'}),h('p',{},'Mapas procedurais aproximados, sem iluminação física ou bake. Aplicação usa albedo na fase 2D; materiais por face e óptica aproximada também disponíveis na Mesa 3D. ZIP até 1024 px; PNG individual até 8192 px. Instâncias vinculadas e homologação física ainda pendentes.'));},abrir(q){if(project!==q){cancelHigh(false);stopFire();fire=M.fireRecipe(q.fireStudio||{});firePhase=.35;voxelEpoch++;$('[data-t-compare]').replaceChildren();cancel();project=q;id=null;history=[];future=[];p=q.textureStudio?.draft?M.normalize(q.textureStudio.draft):M.preset('stone');library=clone(q.textureStudio?.library||[]);}render();syncFire();},fechar:()=>{cancelHigh(false);stopFire();voxelEpoch++;cancel();}});
})();
