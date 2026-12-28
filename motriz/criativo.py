"""MOTRIZ creative bench: read-only catalog planning, separate verified candidate workspace."""
from __future__ import annotations
import hashlib,json,math,os,pathlib,re,secrets,shutil,subprocess,threading,time,unicodedata,zipfile
from . import contrato as C
A=pathlib.Path(__file__).resolve().parent/'cain_creative_assets'
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def file_sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p,default=None):
 if not p.exists():return default
 return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 t=p.with_name(p.name+'.'+secrets.token_hex(4)+'.tmp')
 t.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
 os.replace(t,p)
def norm(x):return C.slug(str(x))
def tokens(s):return set(re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower()))-{'de','a','o','e','do','da','um','uma','para','motor','com','em'}
def near(a,b):
 x,y=tokens(a),tokens(b);return len(x&y)/max(1,len(x|y))
def finite_tree(x,n=0):
 if n>8:raise ValueError('nesting')
 if isinstance(x,(list,dict)):
  if len(x)>4096:raise ValueError('size')
  for v in (x.values() if isinstance(x,dict) else x):finite_tree(v,n+1)
 elif type(x) in (int,float):
  if not math.isfinite(x):raise ValueError('nonfinite')
 elif type(x)==str:
  if len(x)>4096:raise ValueError('text bound')
 elif x is not None and type(x)!=bool:raise ValueError('type')
def eval_ast(ast,row,depth=0):
 if depth>32 or not isinstance(ast,dict):raise ValueError('invalid AST')
 if ast.get('op')=='var' and set(ast)=={'op','i'} and type(ast['i']) is int and 0<=ast['i']<3:return (row>>ast['i'])&1
 if ast.get('op')=='const' and set(ast)=={'op','v'} and ast['v'] in (0,1):return int(ast['v'])
 if ast.get('op')=='nand' and set(ast)=={'op','a','b'}:return 1-(eval_ast(ast['a'],row,depth+1)&eval_ast(ast['b'],row,depth+1))
 raise ValueError('opcode')
def guard():
 try:
  import psutil
  ram=psutil.virtual_memory().available/2**30; cpu=psutil.cpu_percent(.5)
 except ImportError:
  if os.name=='nt':
   import ctypes
   class Mem(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(s,ctypes.c_ulonglong) for s in ('total','avail','totalpage','availpage','totalvirt','availvirt','extended')]
   class FileTime(ctypes.Structure):_fields_=[('low',ctypes.c_ulong),('high',ctypes.c_ulong)]
   m=Mem();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
   def sample():
    a,b,c=FileTime(),FileTime(),FileTime();assert ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(a),ctypes.byref(b),ctypes.byref(c))
    return [(z.high<<32)|z.low for z in (a,b,c)]
   x=sample();time.sleep(.5);y=sample();idle,kernel,user=[v-u for u,v in zip(x,y)];cpu=100*(1-idle/max(1,kernel+user));ram=m.avail/2**30
  else:
   try:
    ram=int(re.search(r'MemAvailable:\s+(\d+)',pathlib.Path('/proc/meminfo').read_text())[1])/2**20
    def sample():return list(map(int,pathlib.Path('/proc/stat').read_text().splitlines()[0].split()[1:]))
    x=sample();time.sleep(.5);y=sample();d=[v-u for u,v in zip(x,y)];cpu=100*(1-(d[3]+d[4])/max(1,sum(d[:8])))
   except Exception:raise ValueError('medição de recursos indisponível')
 if ram<10.5 or cpu>=55:raise ValueError(f'aguardando recursos: RAM {ram:.1f} GiB / CPU {cpu:.1f}% (mínimo 10,5 GiB, CPU <55%)')
 return {'ram_gib':round(ram,2),'cpu_pct':round(cpu,1)}
def expected(actual,ref):
 if isinstance(ref,dict):return isinstance(actual,dict) and all(k in actual and expected(actual[k],v) for k,v in ref.items())
 if isinstance(ref,list):return isinstance(actual,list) and len(actual)==len(ref) and all(expected(a,b) for a,b in zip(actual,ref))
 if type(ref) in (int,float):return type(actual) in (int,float) and math.isclose(actual,ref,rel_tol=1e-7,abs_tol=1e-8)
 return type(actual) is type(ref) and actual==ref

# Recipes are not executable user input: reviewed templates combine only pinned pure parents.
TEMPLATES={
 'paired_series':{'parents':['eco','limiar'],'scope':'series','name':'Série • diagnóstico e classificação paralelos','why':'ECO mede a série e LIMIAR classifica a mesma entrada; resultados independentes são reunidos sem alterar os pais.','how':'Contrato comum lista_numeros; dois pais em paralelo lógico, saída com dois objetos e indicação explícita de contexto.','fields':['valores'],'fixture':{'valores':[0,1,2,3,4,5]},'expected':{'eco':{'n':6,'media':1.75},'limiar':{'classe':'alto','n':6}}},
 'window_eco':{'parents':['eco'],'scope':'series','name':'ECO • diagnóstico por janelas','why':'Uma estatística global oculta a mudança regional na série.','how':'Adaptador recebe janela limitada e lista completa, recorta blocos e aplica ECO original a cada bloco; conserva resultados de cada bloco.','fields':['valores','janela'],'fixture':{'valores':[0,1,2,3,4,5],'janela':3},'expected':{'janelas':[{'n':3,'media':.5},{'n':3,'media':3.5}]}},
 'window_limiar':{'parents':['limiar'],'scope':'series','name':'LIMIAR • perfil de classes por janelas','why':'Classificar trechos separadamente permite detectar variação interna sem alterar o motor original.','how':'Adaptador recorta blocos limitados, executa LIMIAR com limiar explícito e reúne classe de cada região.','fields':['valores','janela'],'fixture':{'valores':[0,2,2,0,0,2],'janela':3},'expected':{'janelas':[{'classe':'alto','n':3},{'classe':'baixo','n':3}]}},
 'batch_prisma':{'parents':['prisma'],'scope':'design','name':'PRISMA • catálogo de paletas por matiz','why':'Vários matizes separados permitem comparar a paleta de cada conceito, sem redesenhar ícones automaticamente.','how':'Adaptador de lista de matizes limitados chama PRISMA para cada um e mantém rótulo e paleta, sem modificar o pai.','fields':['valores'],'fixture':{'valores':[0,180]},'expected':{'matizes':[0,180],'quantidade':2}},
 'series_summary_threshold':{'parents':['eco','limiar'],'scope':'series','name':'ECO → LIMIAR • classe do resumo','why':'Transforma o resumo filtrado em três pontos explícitos para classificar o centro relativo sem confundir com as amostras originais.','how':'ECO produz mínimo, média e máximo; adaptador tipado envia os três ao LIMIAR. A saída é classe do resumo, não da série inteira.','fields':['valores'],'fixture':{'valores':[0,1,2,3,4,5]},'expected':{'resumo':[0,1.75,4],'classe_resumo':'baixo'}},
 'palette_contrast':{'parents':['prisma'],'source_candidates':['cain-r20-general-wcag-contrast'],'scope':'design','name':'PRISMA → contraste • auditoria de paleta','why':'Uma paleta proposta pode conter texto de baixo contraste; este candidato mede as cores propostas sem aplicar desenho ou ícone.','how':'PRISMA gera paleta e o utilitário R20 wcag_contrast mede contraste de cada cor com fundos branco/preto; resultado diagnóstico.','fields':['valores'],'fixture':{'valores':[210]},'expected':{'quantidade':5}},
 'audio_roundtrip':{'parents':[],'source_candidates':['cain-r20-audio-sample-to-ms','cain-r20-audio-ms-to-sample'],'scope':'audio','name':'Amostra ↔ tempo • conferência de ida e volta','why':'Confronta duas operações R20, detectando inconsistência de unidade em material PCM fornecido.','how':'Composição usa sample_to_ms e ms_to_sample do repertório R20; calcula diferença em amostras. Não cria nem reconstrói áudio.','fields':['sample','sr'],'fixture':{'sample':480,'sr':48000},'expected':{'ms':10,'sample_retornado':480,'erro_amostra':0}}
}
# Package code is generated exclusively from these deterministic bodies.
RUNNER=r"""
import math,json,hashlib
def ev(a,row):
 if a['op']=='var':return (row>>a['i'])&1
 if a['op']=='const':return a['v']
 return 1-(ev(a['a'],row)&ev(a['b'],row))
def sh(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def execute(e,p=None):
 d=e.get('dados'); kind='rejected';value=None;reason=None
 try:
  if not isinstance(d,dict) or set(d)!=set(FIELDS):raise ValueError('campos tipados incorretos')
  if not ev(GATE,int(e.get('autorizado') is True)|2|4*int(e.get('contexto') is True)):raise ValueError('gate CAIN')
  if MODE=='audio_roundtrip':
   from engine import ops
   s,sr=d['sample'],d['sr']
   if type(s) is not int or not 0<=s<=1000000 or type(sr) is not int or not 1000<=sr<=384000:raise ValueError('sample/sr')
   ms=ops['sample_to_ms'](s,sr);back=ops['ms_to_sample'](ms,sr)
   value={'ms':ms,'sample_retornado':back,'erro_amostra':abs(s-back)}
  else:
   v=d['valores']
   if not isinstance(v,list) or not 1<=len(v)<=256 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e9 for x in v):raise ValueError('lista numérica limitada')
   def parent(mod,vs,params):
    r=mod.executar({'valores':vs},params)
    if 'erro' in r or not isinstance(r.get('resultado'),dict):raise ValueError('pai recusou')
    return r['resultado']
   if MODE=='paired_series':
    import parent_eco,parent_limiar
    value={'eco':parent(parent_eco,v,{'permutacoes':200,'desvios_corte':3.0,'janela':3}),'limiar':parent(parent_limiar,v,{'limiar':.5})}
   elif MODE=='series_summary_threshold':
    import parent_eco,parent_limiar
    a=parent(parent_eco,v,{'permutacoes':200,'desvios_corte':3.0,'janela':3})
    t=[a['minimo'],a['media'],a['maximo']]
    b=parent(parent_limiar,t,{'limiar':.5})
    value={'resumo':t,'classe_resumo':b['classe'],'classe_resumo_detalhe':b}
   elif MODE=='palette_contrast':
    import parent_prisma
    from engine import ops
    if len(v)!=1:raise ValueError('um matiz')
    cols=parent(parent_prisma,v,{'saturacao':.7})['paleta']
    def rgb(s):return [int(s[i:i+2],16)/255 for i in (1,3,5)]
    value={'quantidade':len(cols),'contrastes':[{'cor':c,'preto':ops['wcag_contrast'](rgb(c),[0,0,0]),'branco':ops['wcag_contrast'](rgb(c),[1,1,1])} for c in cols]}
   elif MODE in ('window_eco','window_limiar'):
    w=d['janela']
    if type(w) is not int or not 2<=w<=64 or len(v)%w or len(v)//w>32:raise ValueError('janela inteira e blocos completos')
    if MODE=='window_eco':
     import parent_eco as mod
     params={'permutacoes':200,'desvios_corte':3.0,'janela':3}
    else:
     import parent_limiar as mod
     params={'limiar':.5}
    value={'janelas':[parent(mod,v[i:i+w],params) for i in range(0,len(v),w)],'janela':w}
   elif MODE=='batch_prisma':
    import parent_prisma
    if len(v)>32:raise ValueError('matizes limitados')
    value={'matizes':v,'quantidade':len(v),'paletas':[parent(parent_prisma,[h],{'saturacao':.7})['paleta'] for h in v]}
   else:raise ValueError('método')
  kind='ok'
 except Exception as ex:reason=type(ex).__name__+': '+str(ex)[:150]
 out={'status':kind,'value':value,'operation':MODE,'reason':reason};out['receipt_sha256']=sh(out);return out
def executar(entrada,parametros):return execute(entrada,parametros)
"""
class Criativo:
 def __init__(self,fab):
  self.fab=fab;self.root=pathlib.Path(fab.dir_dados)/'cain_criativo';self.lock=threading.Lock();self.token=secrets.token_urlsafe(32)
  self.manifest=read(A/'MANIFEST.json')
  for f in ('parents/pins.json','R20/catalog.json','R21/catalog.json'):self.verify_asset(A/f)
  self.pins=read(A/'parents/pins.json');self.pool=read(A/'R20/catalog.json')+read(A/'R21/catalog.json')
  self.poolmap={r['id']:r for r in self.pool}
 def verify_asset(self,p):
  p=pathlib.Path(p);name=p.relative_to(A).as_posix();h=self.manifest.get(name)
  if not h or not p.is_file() or file_sha(p)!=h:raise ValueError('integridade do componente CAIN')
 def state(self):
  return read(self.root/'state.json',{'requests':0,'history':[],'feedback':[],'proposals':{}})
 def mem(self):return read(self.root/'cain-memory.json',{})
 def inventory(self):
  # No reading arbitrary files, private code, graph nodes or training data.
  rows=self.fab.b.q('SELECT slug,nome,categoria,origem,versao_ativa,estado FROM motores ORDER BY slug')
  verses=self.fab.b.q("SELECT slug,versao,contrato,CASE WHEN pasta LIKE 'motores/%' THEN 1 ELSE 0 END AS public_meta FROM versoes ORDER BY slug,versao")
  summaries=[]
  for v in verses:
   try:
    c=json.loads(v['contrato'] or '{}')
    sides={x:sorted(str(k.get('tipo','qualquer')) for k in c.get(x,[]) if isinstance(k,dict)) for x in ('entradas','saidas')}
    sides['ports']={x:[{'name':str(k.get('nome',''))[:60],'type':str(k.get('tipo','qualquer'))} for k in c.get(x,[]) if isinstance(k,dict)] for x in ('entradas','saidas')}
    summaries.append({'slug':v['slug'],'version':v['versao'],'public_meta':bool(v['public_meta']),**sides})
   except Exception:summaries.append({'slug':v['slug'],'version':v['versao'],'invalid':True})
  active={r['slug']:r['versao_ativa'] for r in rows}
  parents={}
  for sl,(version,h) in self.pins.items():
   # Only opened files in the audited allowlist; verify exact active version and hash before using.
   ok=active.get(sl)==version
   p=(pathlib.Path(self.fab.dir_motores)/sl/version/'motor.py').resolve()
   try:ok=ok and p.is_relative_to(pathlib.Path(self.fab.dir_motores).resolve()) and file_sha(p)==h
   except OSError:ok=False
   parents[sl]={'version':version,'sha256':h,'available':bool(ok)}
  data={'motor_count':len(rows),'version_count':len(verses),'typed_versions':sum('invalid' not in x for x in summaries),'catalog_sha256':sha({'motors':rows,'typed':summaries}),'parents':parents,'candidate_pool_count':len(self.pool),'graph_mutated':False}
  return rows,summaries,data
 def status(self):
  _,_,inv=self.inventory();s=self.state();m=self.mem()
  return {'inventory':inv,'token':self.token,'history':s['history'][-30:],'feedback':s['feedback'][-30:],'requests':s['requests'],'memory':{'accepted':len(m.get('accepted',[])),'metaPlans':len(m.get('metaPlans',[])),'separate':True},'working':self.lock.locked(),'node_ready':C._node()[0] is not None}
 def bridge(self,q):
  no,why=C._node()
  if not no:raise ValueError(why)
  for f in (A/'bridge.cjs',*list((A/'cain').rglob('*.js'))):self.verify_asset(f)
  cmd=[no,'--permission','--allow-fs-read='+str(A),str(A/'bridge.cjs')]
  proc=subprocess.run(cmd,input=canonical(q),capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
  try:out=json.loads(proc.stdout.strip().splitlines()[-1])
  except Exception:raise ValueError('CAIN não respondeu')
  if proc.returncode or not out.get('ok'):raise ValueError('CAIN: '+str(out.get('error','recusado'))[:200])
  mask=q['mask']
  if any(eval_ast(out['ast'],r)!=((mask>>r)&1) for r in range(8)):raise ValueError('AST não comprovou oito linhas')
  return out
 def _guarded(self,fn):
  if not self.lock.acquire(False):raise ValueError('CAIN ocupado; aguarde')
  try:return fn()
  finally:self.lock.release()
 def suggest(self,d):
  return self._guarded(lambda:self._suggest(d))
 def _suggest(self,d):
  if set(d)!={'scope','goal','limit'} or d['scope'] not in ('all','series','design','audio','general') or not isinstance(d['goal'],str) or len(d['goal'])>160 or type(d['limit']) is not int or not 1<=d['limit']<=12:raise ValueError('consulta tipada inválida')
  resources=guard()
  rows,types,inv=self.inventory();s=self.state();known={norm(r[k]) for r in rows for k in ('slug','nome')}
  built={x['proposal_id'] for x in s['history'] if x.get('status') in ('approved_fixture','rejected_fixture')}
  ratings={x['proposal_id']:x['rating'] for x in s['feedback']}
  family={}
  for x in s['feedback']:
   f=x.get('family');family[f]=family.get(f,0)+(1 if x['rating']=='useful' else -1)
  # Re-score dynamically against goal, available typed parents, collisions and feedback.
  candidates=[]
  for key,r in TEMPLATES.items():
   live=r['parents'];parents_ok=all(inv['parents'][a]['available'] for a in live) and all(a in self.poolmap for a in r.get('source_candidates',[]))
   type_ok=all(any(t['slug']==a and t['version']==inv['parents'][a]['version'] and 'lista_numeros' in t.get('entradas',[]) for t in types) for a in live)
   scope=r['scope'];mode='compose' if len(live)>1 or r.get('source_candidates') else 'adapt'
   pid='cain-creative-'+key.replace('_','-')+'-'+sha({'key':key,'parents':{a:self.pins[a] for a in live},'source':r.get('source_candidates',[])})[:10]
   candidates.append({'id':pid,'name':r['name'],'scope':scope,'family':mode,'why':r['why'],'how':r['how'],'parents':[{'slug':a,'version':self.pins[a][0],'source':'MOTRIZ real'} for a in live]+[{'slug':a,'version':'0.1.0','source':'R20 candidate only'} for a in r.get('source_candidates',[])],'fields':r['fields'],'recipe':key,'provenance':'new structured template composition/adaptation','eligible':parents_ok and type_ok,'novelty':'candidate structure; not global novelty'})
  # Actual catalog-wide typed compatibility search. Metadata-only proposals remain
  # explicitly unbuildable until a version-specific source and semantics review.
  blocked=('credencial','credential','senha','password','token','vault','laser','arma','weapon','drone','missil','target','alvo','ataque','exploit','malware','bomba','cannon','gun','biometr','clone','vocal','voz','forecast','previsao','finance','aposta','trade','adult')
  groups={'series':{'series','padroes'},'design':{'design','material'},'audio':set(),'general':{'geral','texto','validacao','memoria','conhecimento'}}
  active={r['slug']:r for r in rows if r.get('versao_ativa') and r.get('estado')=='ok' and r.get('origem') in ('proprio','automatico','fundido','registrado','extraido','codigo_importado') and not any(b in norm(r['slug']+' '+r['nome']) for b in blocked)}
  typed={x['slug']:x for x in types if x['slug'] in active and x['version']==active[x['slug']]['versao_ativa'] and x.get('public_meta') and 'ports' in x}
  specific={'numero','inteiro','lista_numeros','texto','booleano'}
  generic={'resultado','dados','valor','valores','entrada','saida','input','output','data','objeto','string','texto','numero','flag','ok','sucesso','status','pasta','arquivo','caminho','path','url','file','link','token','chave','key'}
  def port_semantic(out,inc):
   a,b=tokens(out['name']),tokens(inc['name'])
   return not (a&{'pasta','arquivo','caminho','path','url','file','link','token','key'} or b&{'pasta','arquivo','caminho','path','url','file','link','token','key'}) and bool((a-generic)&(b-generic))
  pairs=[]
  for a,t in typed.items():
   for b,u in typed.items():
    if a==b or active[a]['categoria']!=active[b]['categoria']:continue
    sc=next((k for k,cats in groups.items() if active[a]['categoria'] in cats),None)
    if not sc:continue
    # Exact typed matches only; same type alone does not establish semantic compatibility.
    matches=[(out,inc) for out in t['ports']['saidas'] for inc in u['ports']['entradas'] if out['type']==inc['type'] and out['type'] in specific and port_semantic(out,inc)]
    if not matches:continue
    out,inc=matches[0];gscore=near(d['goal'],active[a]['nome']+' '+active[b]['nome']+' '+out['name']+' '+inc['name'])
    if d['goal'].strip() and gscore==0:continue
    pairs.append((gscore,a,b,sc,out,inc))
  # Deterministic ordering, preserve distinct directed structural pairs, bound UI.
  for score,a,b,sc,out,inc in sorted(pairs,key=lambda z:(-z[0],z[1],z[2]))[:40]:
   rid='cain-review-'+sha({'a':a,'va':typed[a]['version'],'b':b,'vb':typed[b]['version'],'out':out,'in':inc})[:16]
   candidates.append({'id':rid,'name':active[a]['nome']+' → '+active[b]['nome']+' (análise de contrato)','scope':sc,'family':'review','why':'Os portos '+out['name']+' e '+inc['name']+' compartilham tipo '+out['type']+' e termos específicos. É uma hipótese de fluxo, não compatibilidade demonstrada.','how':'Revisar unidades, semântica, fonte autorizada e oráculo independente; só depois elaborar adaptador e executar. Esta proposta não executa código.','parents':[{'slug':a,'version':typed[a]['version'],'source':'MOTRIZ metadados'},{'slug':b,'version':typed[b]['version'],'source':'MOTRIZ metadados'}],'fields':[inc['name']],'recipe':rid,'provenance':'live catalog typed port search','eligible':True,'novelty':'comparação tipada, requer revisão semântica','buildable':False})
  for p in self.pool:
   scope=p['domain'] if p['domain'] in ('audio','general') else 'general'
   if p['round']=='R21' and any(w in tokens(p['name']+' '+p['purpose']) for w in ('color','texture','paleta','contraste','interface','design')):scope='design'
   candidates.append({'id':p['id'],'name':p['name'],'scope':scope,'family':'reuse','why':p['purpose'],'how':'Recompõe contrato e gate comprovados no piloto '+p['round']+' e repete fixture com executor real; não conta como criação inédita.','parents':[],'fields':p['fields'],'recipe':p['id'],'provenance':p['round']+' historical candidate','eligible':True,'novelty':'historical candidate; no semantic novelty claim'})
  q=d['goal'];scope=d['scope'];chosen=[];rejected={'exact_collision':0,'already_built':0,'scope_or_goal':0,'unavailable_parent':0}
  # CAIN synthesizes the explicit three-bit selection rule (eligible, relevant, unique).
  gate=self.bridge({'action':'prepare','id':'suggest-'+str(s['requests']+1),'mask':128,'memory':self.mem()})
  for p in candidates:
   lexical=near(q,p['name']+' '+p['why']+' '+p['how']) if q.strip() else .1
   # A goal with no matching tokens is not hallucinated; scope can supply explicit domain evidence.
   rel=(scope=='all' or scope==p['scope'] or (scope=='general' and p['scope'] in ('general','series','design'))) and (not q.strip() or lexical>0)
   duplicate=norm(p['id']) in known or norm(p['name']) in known
   unique=not duplicate and p['id'] not in built and not (self.root/'candidates'/p['id']).exists()
   if duplicate:rejected['exact_collision']+=1
   elif not unique:rejected['already_built']+=1
   elif not rel:rejected['scope_or_goal']+=1
   elif not p['eligible']:rejected['unavailable_parent']+=1
   if not eval_ast(gate['ast'],int(p['eligible'])|2*int(rel)|4*int(unique)):continue
   # lexical comparison to *all* catalog metadata; names remain local and private.
   max_similarity=max((near(p['name'],r['nome']) for r in rows), default=0)
   v=ratings.get(p['id']);p['rank']=round(lexical*5+(1.5 if p['family'] in ('compose','adapt') else -0.25 if p['family']=='review' else 0)+.15*max(-4,min(4,family.get(p['family'],0)))+(.7 if v=='useful' else -.7 if v=='not_useful' else 0)-max_similarity*.3,6)
   p['max_catalog_lexical_similarity']=round(max_similarity,4)
   p['reason']='scope '+scope+'; '+('explicit goal overlap' if q.strip() else 'scope relevance')+'; typed capability; exact dedup passed; '+('feedback ranking applied' if family else 'no prior rating')
   chosen.append(p)
  chosen.sort(key=lambda x:(-x['rank'],x['id']))
  # Diversity: structural proposals first per method, then remaining score-sorted (bounded).
  out=[];seen=set()
  for p in chosen:
   if p['family'] not in seen and len(out)<d['limit']:out.append(p);seen.add(p['family'])
  for p in chosen:
   if len(out)>=d['limit']:break
   if p not in out:out.append(p)
  s['requests']+=1; s['proposals']={p['id']:p for p in out};write(self.root/'state.json',s)
  return {'proposals':out,'inventory':inv,'rejections':rejected,'eligible_count':len(chosen),'queried_count':len(candidates),'cain':{k:gate[k] for k in ('ast','used','method','strategy','receipt')},'resource':resources,'feedback_rank':family,'status':'ready' if out else 'abstain','notes':'CAIN gate synthesized from explicit examples; planning grammar and typed transforms authored by engineering; no weight training or semantic novelty guarantee.'}
 def build(self,d):return self._guarded(lambda:self._build(d))
 def _build(self,d):
  if set(d)!={'proposal_id','confirmed'} or d['confirmed'] is not True or not isinstance(d['proposal_id'],str):raise ValueError('seleção/confirmacao necessária')
  resources=guard();s=self.state();pid=d['proposal_id'];p=s['proposals'].get(pid)
  if p and p.get('buildable') is False:raise ValueError('proposta de análise: falta revisão semântica e código auditado')
  if p is None or not re.fullmatch(r'[a-z0-9-]{3,120}',pid):raise ValueError('proposta atual inexistente')
  rows,_,inv=self.inventory()
  if norm(pid) in {norm(r[k]) for r in rows for k in ('slug','nome')} or any(x['proposal_id']==pid for x in s['history']):raise ValueError('duplicata ou tentativa histórica; não reconstruída')
  if p['family']!='reuse' and any(not inv['parents'][x['slug']]['available'] for x in p['parents'] if x['source']=='MOTRIZ real'):raise ValueError('pai alterado; novo planejamento obrigatório')
  memory=self.mem();gate=self.bridge({'action':'prepare','id':'construct-'+pid,'mask':128,'memory':memory})
  where=self.root/'candidates'/pid/'0.1.0';where.mkdir(parents=True,exist_ok=False)
  c={'nome':p['name'],'versao':'0.1.0','categoria':'CAIN '+p['scope'],'descricao':p['why'],'origem':'cain_candidata','pais':[x['slug'] for x in p['parents']],'entradas':[{'nome':'dados','tipo':'objeto'},{'nome':'autorizado','tipo':'booleano'},{'nome':'contexto','tipo':'booleano'}],'saidas':[{'nome':'status','tipo':'texto'},{'nome':'value','tipo':'qualquer'},{'nome':'receipt_sha256','tipo':'texto'}],'nota':'Candidato separado, sem homologação de fábrica.'}
  assert not C.validar(c)
  C.gravar(str(where),c)
  def asset(src,dst):
   self.verify_asset(src);shutil.copy2(src,where/dst)
  if p['family']=='reuse':
   r=self.poolmap[p['recipe']];rw=A/r['round'];fixture=r['fixtures']
   if r['round']=='R20':
    for file in ('engine.py','bridge_runtime.py'):asset(rw/file,file)
    text='from bridge_runtime import run\n'
   else:
    for file in ('engine_r21.py','runtime_r21.py'):asset(rw/file,file)
    text='from runtime_r21 import execute as run\n'
   # Keep historical route rule, use fresh verified strict consent/context gate.
   text+='def executar(entrada,parametros): return run('+repr(r['operation'])+','+repr(r['fields'])+','+repr(gate['ast'])+','+repr(r['route'])+',entrada,parametros)\n'
  else:
   key=p['recipe'];t=TEMPLATES[key]
   for sl in t['parents']:asset(A/'parents'/(sl+'.py'),'parent_'+sl+'.py')
   if key in ('audio_roundtrip','palette_contrast'):asset(A/'R20/engine.py','engine.py')
   text='MODE='+repr(key)+'\nFIELDS='+repr(t['fields'])+'\nGATE='+repr(gate['ast'])+'\n'+RUNNER
   fixture=[{'args':t['fixture'],'expected':t['expected']}]
  (where/'motor.py').write_text(text,encoding='utf8')
  samples=[{'entrada':{'dados':f['args'],'autorizado':True,'contexto':True},'parametros':{}} for f in fixture]
  negative=[{'entrada':{**samples[0]['entrada'],'autorizado':False},'parametros':{}},{'entrada':{**samples[0]['entrada'],'dados':{}},'parametros':{}}]
  run=C.rodar(str(where),samples+negative,limite_s=30);checks=[]
  try:
   res=run['resultados'];assert len(res)==len(samples)+len(negative)
   for idx,(rr,f) in enumerate(zip(res[:len(samples)],fixture)):
    x=rr.get('saida',{});rec=x.get('receipt_sha256')
    ok=rr.get('ok') and x.get('status')=='ok' and expected(x.get('value'),f['expected']) and rec==sha({k:v for k,v in x.items() if k!='receipt_sha256'})
    if p['recipe']=='batch_prisma' and ok:ok=len(x['value']['paletas'])==2 and x['value']['paletas'][0]!=x['value']['paletas'][1] and all(len(a)==5 and all(re.fullmatch(r'#[0-9a-f]{6}',v) for v in a) for a in x['value']['paletas'])
    if p['recipe']=='palette_contrast' and ok:ok=len(x['value']['contrastes'])==5 and all(1<=v['preto']<=21 and 1<=v['branco']<=21 for v in x['value']['contrastes'])
    checks.append({'kind':'positive','pass':bool(ok),'expected':f['expected'],'output':x.get('value'),'receipt':rec})
   for rr in res[len(samples):]:
    x=rr.get('saida',{});checks.append({'kind':'negative','pass':rr.get('ok') and x.get('status')=='rejected'})
  except Exception:checks=[{'kind':'executor_failure','pass':False,'error':str(run.get('erro_carga','invalid output'))[:120]}]
  passed=bool(checks) and all(x['pass'] for x in checks)
  proof={'proposal_id':pid,'name':p['name'],'recipe':p['recipe'],'family':p['family'],'parents':p['parents'],'candidate':True,'promoted':False,'factory_homologated':False,'checks':checks,'passed':passed,'catalog_sha256_before':inv['catalog_sha256'],'resource':resources,'cain':{k:gate[k] for k in ('ast','used','strategy','method','receipt')},'input_sha256':sha(samples+negative)}
  proof['asset_sha256']={x.name:file_sha(x) for x in where.iterdir() if x.is_file()}
  proof['technical_receipt']=sha(proof)
  if passed:
   try:
    learned=self.bridge({'action':'learn','id':'construct-'+pid,'mask':128,'memory':memory,'ast':gate['ast'],'fixture_receipt':proof['technical_receipt']})
    assert learned['learned'];write(self.root/'cain-memory.json',learned['memory']);proof['cain_memory_sha256']=sha(learned['memory']);proof['feedback_state']='learned'
   except Exception as e:proof['feedback_state']='not_persisted';proof['feedback_error']=str(e)[:180]
  write(where/'proof-cain-fixtures.json',proof)
  record={'proposal_id':pid,'name':p['name'],'family':p['family'],'status':'approved_fixture' if passed else 'rejected_fixture','checks':len(checks),'passed_checks':sum(bool(x['pass']) for x in checks),'receipt':proof['technical_receipt'],'path':str(where.relative_to(self.root)),'promoted':False,'timestamp':time.time()}
  s['history'].append(record);s['history']=s['history'][-100:];write(self.root/'state.json',s)
  return {'record':record,'proof':proof,'download_ready':passed,'no_native_catalog_write':True}
 def feedback(self,d):
  def inner():
   if set(d)!={'proposal_id','rating'} or d['rating'] not in ('useful','not_useful') or not isinstance(d['proposal_id'],str):raise ValueError('feedback inválido')
   s=self.state();r=next((x for x in reversed(s['history']) if x['proposal_id']==d['proposal_id']),None)
   if r is None:raise ValueError('prova inexistente')
   if any(x['proposal_id']==r['proposal_id'] for x in s['feedback']):raise ValueError('feedback já registrado')
   s['feedback'].append({'proposal_id':r['proposal_id'],'family':r['family'],'rating':d['rating'],'receipt':r['receipt'],'timestamp':time.time()});write(self.root/'state.json',s)
   return {'ok':True,'ranking_only':True,'no_promotion':True}
  return self._guarded(inner)
 def package(self,pid):
  def inner():
   if not re.fullmatch(r'[a-z0-9-]{3,120}',pid):raise ValueError('id inválido')
   state=self.state()
   if not any(x['proposal_id']==pid and x['status']=='approved_fixture' for x in state['history']):raise ValueError('apenas candidato com fixture aprovada')
   p=self.root/'candidates'/pid/'0.1.0';proof=read(p/'proof-cain-fixtures.json')
   for name,h in proof['asset_sha256'].items():
    if '/' in name or '\\' in name or file_sha(p/name)!=h:raise ValueError('integridade do pacote')
   z=p.parent/(pid+'.motor')
   if not z.exists():
    with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED) as f:
     for name in proof['asset_sha256']:f.write(p/name,name)
     f.write(p/'proof-cain-fixtures.json','proof-cain-fixtures.json')
   return z
  return self._guarded(inner)
