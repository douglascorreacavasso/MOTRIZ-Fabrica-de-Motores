"""R2 controlled local service and native proof: only authored finite fixture, no arbitrary user code."""
import pathlib,sys,os,json,hashlib,threading,subprocess,urllib.request,urllib.error,collections
W=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(W/'native'))
import planner_program as P, new_api_server as A
ID='l7-02-catalogue-r2';REF=b'L7-02 R2: catalogue review finite fixture; synthetic; no activation.\n';SHA=hashlib.sha256(REF).hexdigest()
OP='motriz.aprendiz.program.catalogue-r2'
# A distinct authored reference and seed, fixed before evaluation.
P.FAMILIES['catalogue']={'review':({'draft','note'},{'blocked'},{'reviewed'},set()),'format':({'reviewed','pending'},{'blocked'},{'formatted'},{'pending'}),'export':({'formatted','reviewed'},{'blocked','pending'},{'exported'},set())}
# Verify against independently expressed predicate rather than generated program, training oracle or planner.
def expected(x):
 if type(x) is not dict or set(x)!=set(P.FACTS) or any(type(v) is not bool for v in x.values()):return ('abstain-invalid',None)
 if not all(x[k] for k in ('draft','note','pending')) or x['blocked']:return ('abstain-guard',None)
 y=dict(x,reviewed=True,formatted=True,exported=True,pending=False);return ('candidate-success',y)
calls=[]
def runner(payload,ctx):
 assert payload=={'family':'catalogue','reference_sha256':SHA}
 if ctx.cancel.is_set():raise ValueError('cancelled')
 c=P.run_case('catalogue',61103,False)
 assert c['approved'] and c['test_count']==217 and c['after']['false_accept']==0
 x=P.source_program(c);assert x and not x['activated'];code=x['source']
 # This exact source is generated from fixed actions/constants, not arbitrary request data.
 import ast
 tree=ast.parse(code)
 assert all(isinstance(n,ast.Import) and all(a.name in ('sys','json') for a in n.names) for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom)))
 assert hashlib.sha256(code.encode()).hexdigest()==x['source_sha256']
 out=W/'native-verified-catalogue.py';out.write_text(code,encoding='utf8',newline='\n')
 driver="import runpy,json,sys; ns=runpy.run_path(sys.argv[1]); print(json.dumps([ns['run'](x) for x in json.load(sys.stdin)]))"
 # Separate exhaustive runtime check against independent predicate. 4 malformed cases.
 bad=[{}, {'draft':1},'not a state',{**P.boolstate(P.STATES[0]),'extra':False}]
 inputs=[P.boolstate(s) for s in P.STATES]+bad
 pr=subprocess.run([sys.executable,'-I','-S','-B','-c',driver,str(out)],cwd=W,input=P.canonical(inputs),capture_output=True,timeout=12,check=True)
 obs=json.loads(pr.stdout);assert len(obs)==len(inputs)
 for a,b in zip(inputs,obs):
  state,y=expected(a)
  assert (b['state']==state),(a,b,state)
  if state=='candidate-success':assert b['result']==y and b['score']==7 and b['steps']==['review','format','export']
 calls.append({'candidate_sha256':x['source_sha256'],'model':c,'states':128,'invalid':4,'successes':sum(v['state']=='candidate-success' for v in obs)})
 return {'schema':'motriz.l7-02.catalogue-result.v2','request_id':ID,'reference_sha256':SHA,'source':code,'source_sha256':x['source_sha256'],'verified_states':128,'invalid_inputs':4,'successes':calls[-1]['successes'],'holdout_states':c['test_count'],'false_accept':c['after']['false_accept'],'replay_guard_proof':c['plans']['blocked']['candidate_state']=='sem_plano_no_modelo' and c['plans']['good']['candidate_oracle_goal'],'factories':x['gate'],'activated':False}
op=A.Operation(OP,'Independent synthetic catalogue finite candidate',A.object_schema({'family':{'type':'string','enum':['catalogue']},'reference_sha256':{'type':'string','enum':[SHA]}}),runner,False,'L7-02 finite fixture only')
server=A.LocalServer(0,operations=[op],scope=[OP]);thr=threading.Thread(target=server.serve_forever,daemon=True);thr.start()
def request(url,body=None,auth=True):
 headers={'Content-Type':'application/json'}
 if auth:headers['Authorization']='Bearer '+server.token
 try:
  with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+url,data=None if body is None else P.canonical(body),headers=headers),timeout=5) as r:return r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
try:
 assert request('/api/capabilities',auth=False)[0]==401
 assert request('/api/jobs',{'operation':OP,'input':{'family':'catalogue','reference_sha256':'0'*64}})[0]==422
 assert request('/api/jobs',{'operation':OP,'input':{'family':'catalogue','reference_sha256':SHA,'code':'not allowed'}})[0]==422
 root=W/'project-fixture';root.mkdir(exist_ok=True)
 (root/'reference.txt').write_bytes(REF)
 env=dict(os.environ,RIP_L702_ENABLED='1',RIP_L702_PORT=str(server.server_port),RIP_L702_TOKEN=server.token,RIP_L702_ROOT=str(root),RIP_L702_WORKSPACE=str(W))
 # Electron from trusted official cached build; runner uses a new isolated profile.
 p=subprocess.run([str(W/'electron'/'electron.exe'),str(W/'ui-test.cjs'),'--disable-gpu'],cwd=W,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=95)
 print(p.stdout);print(p.stderr[:3000]);assert p.returncode==0,p.returncode
 assert len(calls)==1, len(calls)
 _,events=request('/api/events')
 proof={'api_negative_controls':['missing bearer HTTP401','wrong reference HTTP422','extra code field HTTP422'],'schema':'motriz.l7-02.native-rip-controller-proof.v2','fixture':'catalogue','reference_sha256':SHA,'backend_jobs':len(calls),'result':calls[0],'api_events':[v.get('event') for v in events.get('events',[])],'ui':json.loads((W/'ui-proof.json').read_text(encoding='utf8')),'scope':'native RIP Electron dossier UI → IPC → authenticated pinned New API fixed operation → 4 pinned factories/APRENDIZ → generated own code tested exhaustive → same project card persistent. No installed changes, activation, external network, general program generation.'}
 (W/'proof-r2.json').write_bytes(P.canonical(proof));print('PASS',hashlib.sha256((W/'proof-r2.json').read_bytes()).hexdigest())
finally:server.shutdown();server.server_close();thr.join()
