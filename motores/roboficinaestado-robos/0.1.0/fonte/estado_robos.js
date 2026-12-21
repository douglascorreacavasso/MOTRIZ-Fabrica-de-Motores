// Slots persistentes por modelo; principal mantém a chave V1.
export function chaveEstado(id,lugar='principal'){
  if(typeof id!=='string'||!/^[a-z0-9_]{1,80}$/.test(id)||Object.hasOwn(Object.prototype,id))throw Error('Identificador inválido');
  if(lugar==='principal')return id;
  if(lugar==='secundario')return 'secundario:'+id;
  throw Error('Lugar inválido');
}
export const copiarEstado=v=>JSON.parse(JSON.stringify(v));
export function guardarAtor(estados,a){
  const chave=chaveEstado(a.R.id,a.lugarPersistente||'principal');
  estados[chave]=copiarEstado({emocao:a.emocao.exportar(),conversa:a.conversa.exportar(),estado:a.estado});
  return chave;
}
export function lerAtor(estados,id,lugar){
  const chave=chaveEstado(id,lugar);
  return Object.hasOwn(estados,chave)?copiarEstado(estados[chave]):null;
}
export function importarEstados(entrada){
  const res=Object.create(null);
  if(entrada==null)return res;
  if(typeof entrada!=='object'||Array.isArray(entrada))throw Error('Estados inválidos');
  for(const [k,v] of Object.entries(entrada)){
    const m=/^(?:(secundario):)?([a-z0-9_]{1,80})$/.exec(k);
    if(!m||Object.hasOwn(Object.prototype,m[2]))continue;
    if(!v||typeof v!=='object'||Array.isArray(v))continue;
    res[chaveEstado(m[2],m[1]||'principal')]=copiarEstado(v);
  }
  return res;
}
// Serializa e coalesce pedidos. A UI informa falhas do serviço.
export function gravadorSerial(enviar){
  let ativo=null,pendente=null;
  return function gravar(dados){
    pendente=copiarEstado(dados);
    if(!ativo){
      ativo=Promise.resolve().then(async()=>{
        while(pendente!==null){
          const snapshot=pendente;pendente=null;
          await enviar(snapshot);
        }
      }).finally(()=>{ativo=null;});
    }
    return ativo;
  };
}

// Identidades independentes dos modelos e dos lugares da mesa.
// O arquivo V1 de estados continua legível; o registro V2 é um campo adicional.
const idOK=id=>typeof id==='string'&&/^[a-zA-Z0-9_-]{1,80}$/.test(id)&&!Object.hasOwn(Object.prototype,id);
const fonteOK=s=>typeof s==='string'&&s.length>0&&s.length<=512&&!/[\x00-\x1f]/.test(s);
export const novoId=()=>globalThis.crypto.randomUUID();
export function novoRegistro(entrada=null){
  const r={individuos:Object.create(null),slots:Object.create(null),fontes:Object.create(null)};
  if(entrada==null)return r;
  if(!entrada||typeof entrada!=='object'||entrada.versao!==2)throw Error('Registro de identidades inválido');
  for(const [id,v] of Object.entries(entrada.individuos||{})){
    if(!idOK(id)||!v||v.id!==id||typeof v!=='object')throw Error('Identidade inválida');
    r.individuos[id]=copiarEstado(v);
  }
  for(const [s,id] of Object.entries(entrada.slots||{})){
    if(!/^(?:secundario:)?[a-z0-9_]{1,80}$/.test(s)||(id!==null&&!Object.hasOwn(r.individuos,id)))throw Error('Slot inválido');
    r.slots[s]=id;
  }
  for(const [f,id] of Object.entries(entrada.fontes||{})){
    if(!fonteOK(f)||!Object.hasOwn(r.individuos,id))throw Error('Origem inválida');
    r.fontes[f]=id;
  }
  return r;
}
export function exportarRegistro(r){return copiarEstado({versao:2,...r});}
function criar(r,gerar){
  const id=gerar();
  if(!idOK(id)||Object.hasOwn(r.individuos,id))throw Error('UUID inválido ou duplicado');
  return r.individuos[id]={id,corpo:null,snapshot:null,origem:null};
}
export function criarIndividuo(r,gerar=novoId){return criar(r,gerar);}
export function identidadeXodo(r,dados,arquivo,gerar=novoId){
  // Se a ficha não oferece id estável, usa o nome exato do arquivo da ponte.
  // Renomear uma ficha antiga sem id cria outra identidade, não mescla por nome.
  const f=dados.idXodo?'id:'+dados.idXodo:'arquivo:'+arquivo;
  if(!fonteOK(f)||(!dados.idXodo&&!arquivo))throw Error('Origem XODÓ inválida');
  const existente=r.fontes[f];
  if(existente)return r.individuos[existente];
  const v=criar(r,gerar);v.origem={tipo:'xodo',chave:f};r.fontes[f]=v.id;return v;
}
export function vincularIdentidade(r,modelo,lugar,legado=null,preferida=null,gerar=novoId){
  const slot=chaveEstado(modelo,lugar);
  let v;
  if(preferida!==null){
    v=r.individuos[preferida];if(!v)throw Error('Identidade desconhecida');
    for(const [s,id] of Object.entries(r.slots))if(id===v.id&&s!==slot)r.slots[s]=null;
  }else{
    v=r.individuos[r.slots[slot]];
    if(!v){v=criar(r,gerar);if(legado&&!Object.hasOwn(r.slots,slot))v.snapshot=copiarEstado(legado);}
  }
  v.corpo=modelo;r.slots[slot]=v.id;return v;
}
export function capturarIdentidade(r,a,personalidades){
  const v=r.individuos[a.identidadeId];if(!v)throw Error('Ator sem identidade');
  const pers=Object.keys(personalidades).find(k=>personalidades[k]===a.emocao.p)||v.snapshot?.personalidade||null;
  v.corpo=a.R.id;
  v.snapshot=copiarEstado({emocao:a.emocao.exportar(),conversa:a.conversa.exportar(),estado:a.estado,
    nome:a.conversa.nome,personalidade:pers,bmoMemoria:a.bmoMemoria||[]});
  return v;
}
export function restaurarIdentidade(a,v,personalidades){
  a.identidadeId=v.id;
  const s=v.snapshot;if(!s)return;
  if(s.personalidade&&Object.hasOwn(personalidades,s.personalidade))a.emocao.p=personalidades[s.personalidade];
  if(s.emocao)a.emocao.importar(copiarEstado(s.emocao));
  if(s.conversa)a.conversa.importar(copiarEstado(s.conversa));
  if(typeof s.nome==='string')a.conversa.nome=s.nome;
  if(s.personalidade&&Object.hasOwn(personalidades,s.personalidade))a.emocao.p=personalidades[s.personalidade];
  Object.assign(a.estado,copiarEstado(s.estado||{}));a.estado.dormindo=false;
  a.bmoMemoria=copiarEstado(s.bmoMemoria||[]);
}
