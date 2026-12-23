import pathlib,sys,json,hashlib,threading,time,urllib.request,urllib.error,tempfile,os
from playwright.sync_api import sync_playwright
R=pathlib.Path(__file__).resolve().parent
for p in ('rules','recipe','meta','api'):sys.path.insert(0,str(R/'source'/p))
from mre import MotorRegras,Regra,Observacao
from cognicao31 import plan
from receitas_v32 import replanejar
from new_api_server import LocalServer,Operation,object_schema
P=R/'proof-r2';P.mkdir(exist_ok=False)
html='''<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><title>Oficina de prova BIM</title><style>body{background:#13243a;color:#e7f6ff;font:18px system-ui;padding:65px}main{max-width:700px;margin:auto;border:1px solid #5198b9;padding:34px;border-radius:20px;background:#1d3852}button{color:#d9faff;border:1px solid #60bfe4;background:#195879;padding:18px;border-radius:9px;font-size:26px}button:focus{outline:4px solid white}p{color:#b7dce9}#status{padding:12px;background:#102a3d}</style><main><h1>Oficina de rascunho</h1><p>Exemplo autoral local: melhorar acessibilidade do botão de salvar sem mudar o visual.</p><button id="save"><span aria-hidden="true">💾</span></button><p id="status" aria-live="polite">Ainda não salvo</p></main><script>document.getElementById('save').addEventListener('click',()=>document.getElementById('status').textContent='Rascunho salvo')</script></html>'''
before=html.encode();after=html.replace('<button id="save">','<button id="save" aria-label="Salvar rascunho">').encode()
F=P/'fixture.html';F.write_bytes(before)
def sha(b):return hashlib.sha256(b).hexdigest()
def atom(path,data):
 tmp=path.with_suffix('.tmp');tmp.write_bytes(data);os.replace(tmp,path)
def dump(name,obj):atom(P/name,json.dumps(obj,ensure_ascii=False,indent=2).encode())
def elapsed(t):return round((time.monotonic()-t)*1000,3)
steps=['identificar','isolar','observar','corrigir_rotulo','verificar','exportar']
def operation(payload,ctx):
 t=time.monotonic()
 native=MotorRegras()
 allow=Regra('fixture-scope',((('fixture',True),('missing_label',True)),),'permitir:editar',2,'validado')
 deny=Regra('no-outside',((('fixture',False),),),'proibir:editar',1,'validado')
 for r in [allow,deny]:native.autorizar(r)
 obs=[Observacao('fixture',payload['fixture_scope'],'fixture evidence'),Observacao('missing_label',payload['missing_label'],'fixture observation')]
 if payload['conflict']:obs.append(Observacao('fixture',not payload['fixture_scope'],'contradictory fixture test'))
 verdict=native.decidir([allow,deny],obs,'editar')
 if verdict!='permitido':return {'decision':verdict,'steps':[],'native_rules':True,'ms':elapsed(t)}
 m=plan(goal='candidato',limited=True,budget=128)
 if m['estado']!='plano_simbolico' or 'extrair_limitado' not in m['passos']:return {'decision':'abster','reason':'metacognition plan missing','steps':[]}
 facts=steps[:]
 actions=[{'nome':s,'requer':[steps[i-1]] if i else [],'impede':[],'acrescenta':[s],'remove':[],'custo':1} for i,s in enumerate(steps)]
 rec=replanejar({'fatos':facts,'atual':dict.fromkeys(facts,False),'objetivo':{'exportar':True},'acoes':actions,'bloqueadas':['corrigir_rotulo'] if payload['block_edit'] else [],'max_expansoes':32})
 if rec['estado']!='plano_encontrado':return {'decision':'abster','reason':'plan blocked','meta':m,'recipe':rec,'steps':[],'ms':elapsed(t)}
 return {'decision':'permitido','native_rules':True,'meta':m,'recipe':rec,'steps':rec['passos'],'ms':elapsed(t)}
enum=lambda vals:{'type':'string','enum':vals}
schema=object_schema({'fixture':enum(['layout-demo-v1']), 'fixture_scope':{'type':'boolean'},'missing_label':{'type':'boolean'},'conflict':{'type':'boolean'},'block_edit':{'type':'boolean'}})
operation_id='fixture.layout.plan'
op=Operation(operation_id,'Planejamento fixo: rotulo acessivel em fixture autoral',schema,operation,mutates=False,provenance='Native rules, metacognition and recipe modules; fixed offline fixture only')
srv=LocalServer(operations=[op],scope=[operation_id])
thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
url=f'http://127.0.0.1:{srv.server_port}'
def request(path,data=None,auth=True):
 hdr={'Authorization':'Bearer '+srv.token} if auth else {}
 if data is not None:hdr['Content-Type']='application/json'
 try:
  with urllib.request.urlopen(urllib.request.Request(url+path,data=None if data is None else json.dumps(data).encode(),headers=hdr),timeout=5) as r:return r.status,json.load(r)
 except urllib.error.HTTPError as e:return e.code,json.load(e)
def job(payload):
 code,body=request('/api/jobs',{'operation':operation_id,'input':payload})
 if code!=202:return code,body
 ident=body['id']
 for i in range(100):
  code,body=request('/api/jobs/'+ident)
  if body.get('status') not in ('queued','running'):return code,body
  time.sleep(.035)
 raise RuntimeError('timeout')
base={'fixture':'layout-demo-v1','fixture_scope':True,'missing_label':True,'conflict':False,'block_edit':False}
tests={};report={'scope':'fixture authorial only','not_bim':True,'provenance':json.loads((R/'provenance.json').read_text()),'tests':tests}
def check(key,cond):tests[key]=bool(cond);assert cond,key
try:
 c,contract=request('/openapi.json');check('real API contract served',c==200 and '/api/jobs' in contract['paths']);dump('contract.json',contract)
 c,_=request('/api/capabilities',auth=False);check('missing auth denied',c==401)
 c,_=request('/api/jobs',{'operation':'system.command','input':{}});check('non-allowlisted denied',c==404)
 c,_=job({**base,'path':'C:\\outside-fixture'});check('path field rejected',c==422)
 c,b=job({**base,'fixture_scope':False});check('out of scope abstention',b['result']['decision']=='proibido' and not b['result']['steps'])
 c,b=job({**base,'conflict':True});check('conflicting evidence abstention',b['result']['decision']=='adiado' and not b['result']['steps'])
 c,b=job({**base,'block_edit':True});check('mandatory edit blocked abstention',b['result']['decision']=='abster' and not b['result']['steps'])
 c,b=job({**base,'missing_label':False});check('already-labelled no action',b['result']['decision']!='permitido' and not b['result']['steps'])
 check('negative cases unchanged',F.read_bytes()==before)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True,args=['--disable-gpu','--no-first-run','--disable-background-networking'])
  context=browser.new_context(viewport={'width':1280,'height':860})
  context.route('**/*',lambda route:route.continue_() if route.request.url==F.as_uri() else route.abort())
  page=context.new_page()
  def observe():
   page.goto(F.as_uri());btn=page.locator('#save')
   return {'aria_label':btn.get_attribute('aria-label'),'named_button_count':page.get_by_role('button',name='Salvar rascunho',exact=True).count(),'bbox':btn.bounding_box(),'status':page.locator('#status').inner_text()}
  t=time.monotonic();obs0=observe();page.screenshot(path=str(P/'01-before.png'));report['before']=obs0;report['observe_ms']=elapsed(t)
  check('actual UI inaccessible label baseline',obs0['aria_label'] is None and obs0['named_button_count']==0)
  c,b=job({**base,'missing_label':obs0['aria_label'] is None});res=b['result'];dump('job.json',b)
  check('actual API completed planning',c==200 and b['status']=='completed' and res['decision']=='permitido')
  check('bounded plan',res['steps']==steps and 'extrair_limitado' in res['meta']['passos'])
  check('approved prior to mutation',F.read_bytes()==before)
  t=time.monotonic();atom(F,after);report['edit_ms']=elapsed(t)
  obs1=observe();page.screenshot(path=str(P/'02-after.png'));report['after']=obs1
  check('actual button accessible by exact name',obs1['named_button_count']==1 and obs1['aria_label']=='Salvar rascunho')
  check('geometry preserved',obs0['bbox']==obs1['bbox'])
  page.get_by_role('button',name='Salvar rascunho',exact=True).focus();page.keyboard.press('Enter')
  check('keyboard action causes expected state',page.locator('#status').inner_text()=='Rascunho salvo');page.screenshot(path=str(P/'03-keyboard.png'))
  report['hashes']={'before':sha(before),'after':sha(F.read_bytes())}
  check('only intended literal changed',F.read_bytes()==after and report['hashes']['before']!=report['hashes']['after'])
  t=time.monotonic();atom(F,before);obs2=observe();page.screenshot(path=str(P/'04-rollback.png'));report['rollback_ms']=elapsed(t)
  report['hashes']['rollback']=sha(F.read_bytes());report['rollback_observation']=obs2
  check('rollback file byte exact and UI exact',F.read_bytes()==before and obs2==obs0)
  report['image_hashes']={n:sha((P/n).read_bytes()) for n in ('01-before.png','02-after.png','03-keyboard.png','04-rollback.png')}
  check('before after rollback images byte exact',report['image_hashes']['01-before.png']==report['image_hashes']['02-after.png']==report['image_hashes']['04-rollback.png'])
  context.close();browser.close()
 c,events=request('/api/events');dump('events.json',events);check('API actual transitions',any(x['event']=='completed' for x in events['events']) and any(x['event']=='queued' for x in events['events']))
finally:
 if F.read_bytes()!=before:atom(F,before)
 srv.shutdown();srv.server_close();thread.join(3)
 report['passed']=sum(tests.values());report['tested']=len(tests);report['limitations']=['fixed symbolic task and authored fixture; no open-ended assistant or language understanding','no desktop observation/screen scraping or real OS control','no production access, no credential, no learning or generalisation claim','New API job is read-only planning; reversible literal change performed by harness on own authorial fixture only']
 dump('report.json',report)
 print(json.dumps({'passed':report['passed'],'tested':report['tested'],'tests':tests}))
