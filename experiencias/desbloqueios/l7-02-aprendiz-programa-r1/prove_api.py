"""New API authenticates fixed synthetic operation; consumes verified RIP intake receipt."""
import pathlib, json,hashlib,subprocess,sys,threading,time,urllib.request,urllib.error,collections,ast
import planner_program as P
import new_api_server as api
ROOT=pathlib.Path(sys.argv[1]).resolve()
checks=[]
def ck(label,value):assert value,label;checks.append(label)
brief=(ROOT/'synthetic-brief.json').read_bytes();data=json.loads(brief);receipt=json.loads((ROOT/'rip-request-proof.json').read_text())
ck('actual RIP queued receipt',receipt['registered'] and receipt['status']=='queued' and receipt['card']=='intake-l7-02-aprendiz-programa-entrada-r1' and not receipt['complete'])
ck('receipt bound to brief SHA',receipt['receipt']['evidence']=='request_sha256:'+hashlib.sha256(brief).hexdigest())
ck('fixed scope',data=={'schema':'motriz.l7-02.synthetic-brief.v1','families':['standard','marked','pending'],'output':'finite-state-program-candidate','confirmed_scope':'synthetic-only','automatic_activation':False})
cases=P.benchmark();ck('18 prior/candidate independent cases',len(cases)==18 and all(c['approved'] for c in cases))
# Negative ambiguity control: success literals draft and note are confounded; only their joint absence observed on failure.
def R(i,s,ok,post=None):return {'id':str(i),'acao':'review','antes':P.boolstate(s),'sucesso':ok,'depois':P.boolstate(post if post is not None else s)}
tr=[R(0,{'draft','note'},True,{'draft','note','reviewed'}),R(1,{'draft','note','pending'},True,{'draft','note','pending','reviewed'}),R(2,set(),False),R(3,{'pending'},False)]
va=[R(4,{'draft'},True,{'draft','reviewed'}),R(5,{'note'},False)]
native=P.p_ver.aprender_acoes({'fatos':list(P.FACTS),'treino':tr,'validacao':va})
mm=P.train(tr,native)['review'];ck('confounded minimal guards remain ambiguous',len(mm)>=2 and not all(P.allowed(m,{'draft'}) for m in mm))
ck('nonapproved gate emits no source',P.source_program({'approved':False}) is None)
by={f:next(c for c in cases if c['family']==f and c['seed']==P.SEEDS[0]) for f in P.FAMILIES}
def runner(payload,ctx):
 if ctx.cancel.is_set():raise ValueError('cancelled')
 f=payload['family'];c=by[f];res=P.source_program(c)
 if not res:raise ValueError('candidate did not pass')
 return {'family':f,'candidate':res,'receipt_sha256':hashlib.sha256(brief).hexdigest()}
op=api.Operation('motriz.aprendiz.program.fixture','L7-02 fixed synthetic program proof',api.object_schema({'family':{'type':'string','enum':list(P.FAMILIES)}}),runner,False,'pinned APRENDIZ, Receitas, Regras, Formulas, Metacognicao; synthetic only')
server=api.LocalServer(0,operations=[op],scope=[op.id]);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
def req(path,payload=None,auth=True):
 body=None if payload is None else P.canonical(payload);headers={'Content-Type':'application/json'}
 if auth:headers['Authorization']='Bearer '+server.token
 r=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+path,data=body,headers=headers)
 try:
  with urllib.request.urlopen(r,timeout=5) as x:return x.status,json.loads(x.read())
 except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
outputs={}
try:
 ck('New API unauthenticated refused',req('/api/capabilities',auth=False)[0]==401)
 st,cap=req('/api/capabilities');ck('New API closed operation registry',st==200 and len(cap['operations'])==1 and cap['operations'][0]['id']==op.id)
 ck('unsupported model refused',req('/api/jobs',{'operation':op.id,'input':{'family':'arbitrary'}})[0]==422)
 ck('extra payload refused',req('/api/jobs',{'operation':op.id,'input':{'family':'standard','code':'print(1)'}})[0]==422)
 for f in P.FAMILIES:
  st,j=req('/api/jobs',{'operation':op.id,'input':{'family':f}});ck('job queued '+f,st==202)
  for _ in range(100):
   st,r=req('/api/jobs/'+j['id'])
   if r['status'] not in ('queued','running'):break
   time.sleep(.05)
  ck('job completed '+f,r['status']=='completed')
  v=r['result'];ck('candidate source hash bound '+f,v['receipt_sha256']==hashlib.sha256(brief).hexdigest() and hashlib.sha256(v['candidate']['source'].encode()).hexdigest()==v['candidate']['source_sha256'])
  outputs[f]=v
 _,ev=req('/api/events')
finally:server.shutdown();server.server_close();thread.join()
# Run only our fixed emitted source in a subprocess, after checking its exact content and import allowlist.
gen=ROOT/'generated-fixture';gen.mkdir(exist_ok=True)
programs=[]
for f,v in outputs.items():
 x=v['candidate'];code=x['source'];tree=ast.parse(code)
 assert all(isinstance(n,ast.Import) and all(a.name in ('sys','json') for a in n.names) for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom)))
 path=gen/(f+'_worksheet.py');path.write_text(code,encoding='utf8',newline='\n')
 ck('source bytes '+f,hashlib.sha256(path.read_bytes()).hexdigest()==x['source_sha256'])
 # Fixed Python runner loads only this hash-verified authored program in this fixture.
 driver="import runpy,json,sys;ns=runpy.run_path(sys.argv[1]);print(json.dumps([ns['run'](x) for x in json.load(sys.stdin)]))"
 inputs=[P.boolstate(s) for s in P.STATES]+[{}, {'draft':1}]
 proc=subprocess.run([sys.executable,'-I','-S','-B','-c',driver,str(path)],cwd=gen,input=P.canonical(inputs),capture_output=True,timeout=15,check=True)
 observed=json.loads(proc.stdout);assert len(observed)==len(inputs)
 for s,r in zip(P.STATES,observed):
  state=s
  for a in by[f]['plans']['good']['candidate_steps']:
   state=P.oracle(f,a,state)
   if state is None:break
  ok=state is not None and {'exported','reviewed','formatted'}<=state
  assert (r['state']=='candidate-success')==ok
  if ok:assert r['result']==P.boolstate(state) and r['score']==7 and r['steps']==list(P.ACTIONS)
 ck('128 exhaustive synthetic initial states + 2 invalid '+f,all(r['state']=='abstain-invalid' for r in observed[-2:]))
 programs.append({'family':f,'sha256':x['source_sha256'],'states':128,'invalid':2,'successes':sum(r['state']=='candidate-success' for r in observed),'factory_gate':x['gate'],'hash_verified':True,'activated':False})
summary={'schema':'motriz.l7-02.aprendiz-programa-proof.v1','checks':checks,'pass':len(checks),'cases':cases,'programs':programs,'api_events':[e.get('event') for e in ev.get('events',[])],'scope':'actual RIP receipt and New API local HTTP, 4 pinned factory functions, APRENDIZ source, generated synthetic finite-state program verified only; user data absent; manual corridor adapter, not autonomous RIP code generation; no activation or whole Megazord homologation'}
(ROOT/'proof.json').write_bytes(P.canonical(summary))
print(json.dumps({'checks':len(checks),'programs':programs,'proof_sha256':hashlib.sha256((ROOT/'proof.json').read_bytes()).hexdigest()}))
