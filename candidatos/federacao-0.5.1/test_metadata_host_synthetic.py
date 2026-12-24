"""Isolated metadata regression: no original snapshots, no UI, no motors."""
import tempfile,shutil
import json,hashlib,sqlite3,threading,sys,os,subprocess
from contextlib import closing
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from http.client import HTTPConnection

def main():
 source=Path(__file__).resolve().parent
 with tempfile.TemporaryDirectory(prefix='motriz-federacao-meta-') as tmp:
  base=Path(tmp)
  for name in ('reconcile.py','federar.py','runtime.py','federation_host.py'):
   shutil.copyfile(source/name,base/name)
  sys.path.insert(0,str(base))
  from federar import stage
  from federation_host import attach,BASE
  assert BASE==base
  sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
  fixtures={
  'lab-checkout':[('qa','1',{'a':1,'b':2}),('qa','2',{'q':3})],
  'lab-instalado':[('qa','1',{'b':2,'a':1})],
  'teste-2':[('qa','1',{'a':4}),('qa','2',{'q':3})]}
  manifest={}
  for src,rows in fixtures.items():
   p=base/(src+'.snapshot.sqlite')
   with closing(sqlite3.connect(p)) as c,c:
    c.execute('create table versoes(slug text,versao text,contrato text,primary key(slug,versao))')
    c.executemany('insert into versoes values(?,?,?)',[(s,v,json.dumps(d)) for s,v,d in rows])
   manifest[src]={'sha256':sha(p),'tables':{'versoes':len(rows)}}
  (base/'snapshot-manifest.json').write_text(json.dumps(manifest),encoding='utf8')
  assert stage(base)=='staged'
  idx=base/'federacao-candidata.sqlite';state=base/'runtime-selection.json'
  class TestEnvelope(BaseHTTPRequestHandler):
   # Only the inherited envelope is a fixture; every tested federation route
   # is the exact patched host attach() and native CLI subprocess.
   def _env(self,data,status=200):
    b=json.dumps(data).encode('utf8');self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
   def log_message(self,*args): pass
   def do_GET(self): self._env({'erro':'legacy fixture deliberately unavailable'},404)
  checks=[]
  def check(name,cond):
   checks.append({'test':name,'passed':bool(cond)})
   assert cond,name
  handler,token=attach(TestEnvelope,base/'no-web')
  server=ThreadingHTTPServer(('127.0.0.1',0),handler)
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  origin=f'http://127.0.0.1:{server.server_port}'
  def call(method,path,body=None,auth=True,host=None,origin_header=None):
   c=HTTPConnection('127.0.0.1',server.server_port,timeout=12)
   h={'Content-Type':'application/json','Origin':origin if origin_header is None else origin_header,'X-Motriz-Federacao':token if auth else '-'}
   if host is not None:h['Host']=host
   try:
    c.request(method,path,None if body is None else json.dumps(body),h)
    r=c.getresponse();return r.status,json.loads(r.read())
   finally:c.close()
  status='/api/federacao/status';catalog='/api/federacao/catalog?slug=qa';select='/api/federacao/select';rollback='/api/federacao/rollback'
  h=sha(idx)
  check('stage replay identical bytes',stage(base)=='replay' and sha(idx)==h)
  def refused_stage():
   try:stage(base)
   except (ValueError,sqlite3.Error):return True
   return False
  def set_sql(q):
   with closing(sqlite3.connect(idx)) as c,c:c.execute(q)
  try:
   code,d=call('GET',status);check('native status with synthetic counts',code==200 and d['counts']=={'slugs':1,'contracts':3} and d['mode']=='read-only-origins')
   code,d=call('GET',catalog);check('native catalog readback conflict and dedupe',code==200 and len(d['source_candidates'])==3 and sorted(sorted(x[2]) for x in d['source_candidates'])==sorted([['lab-checkout','lab-instalado'],['teste-2'],['lab-checkout','teste-2']]))
   cli=subprocess.check_output([sys.executable,'-B',str(base/'runtime.py'),'catalog','qa'],text=True);ci=json.loads(cli)
   check('HTTP and CLI equivalent metadata',d['source_candidates']==[[v,h,json.loads(o)] for v,h,o in ci['source_candidates']])
   check('invalid slug denied',call('GET','/api/federacao/catalog?slug=../bad')[0]==422)
   check('wrong Host denied',call('GET',status,host='other.invalid')[0]==403)
   check('bad token denied',call('POST',select,{'source':'teste-2'},auth=False)[0]==403 and not state.exists())
   check('wrong Origin denied',call('POST',select,{'source':'teste-2'},origin_header='http://other.invalid')[0]==403 and not state.exists())
   check('unknown source denied',call('POST',select,{'source':'alien'})[0]==422 and not state.exists())
   code,d=call('POST',select,{'source':'teste-2'});check('native POST selection via real CLI',code==200 and d=={'current':'teste-2','previous':'lab-checkout'})
   before=sha(state);check('idempotent select bytes',call('POST',select,{'source':'teste-2'})[0]==200 and sha(state)==before)
   code,d=call('POST',rollback,{});check('native rollback via real CLI',code==200 and d=={'current':'lab-checkout','previous':'teste-2'} and sha(idx)==h)
   check('legacy activation denied',call('POST','/api/ativar',{})[0]==422)
   before=sha(state);set_sql('update politica set ativa=1');bad=sha(idx)
   check('active policy replay rejected',refused_stage() and sha(idx)==bad)
   check('active policy GET fails closed',call('GET',status)[0]==409 and call('GET',catalog)[0]==409 and sha(idx)==bad)
   check('active policy POST fails closed',call('POST',select,{'source':'teste-2'})[0] in (409,422) and call('POST',rollback,{})[0] in (409,422) and sha(state)==before and sha(idx)==bad)
   set_sql('update politica set ativa=0');set_sql('pragma user_version=99');bad=sha(idx)
   check('unknown schema replay rejected',refused_stage() and sha(idx)==bad)
   check('unknown schema GET fails closed',call('GET',status)[0]==409 and call('GET',catalog)[0]==409 and sha(idx)==bad)
   check('unknown schema POST fails closed',call('POST',select,{'source':'teste-2'})[0] in (409,422) and sha(state)==before and sha(idx)==bad)
   set_sql('pragma user_version=0');check('restored v0 HTTP status and catalog',call('GET',status)[0]==200 and call('GET',catalog)[0]==200)
   state.write_text('{"current":"alien","previous":"teste-2"}',encoding='utf8');badstate=sha(state)
   check('invalid selection read rejects',call('GET',status)[0]==409 and call('GET',catalog)[0]==409 and sha(state)==badstate)
   check('invalid selection write refuses',call('POST',select,{'source':'lab-checkout'})[0] in (409,422) and sha(state)==badstate)
   state.write_text('{"current":"lab-checkout","previous":"teste-2"}',encoding='utf8')
   # Corrupt synthetic index temporarily, ensure no automatic reset or mutation.
   good=idx.read_bytes();idx.write_bytes(b'not a sqlite database');bad=sha(idx)
   check('corrupt index GET rejects without recovery',call('GET',status)[0]==409 and call('GET',catalog)[0]==409 and sha(idx)==bad)
   check('corrupt index POST rejects without recovery',call('POST',select,{'source':'teste-2'})[0] in (409,422) and sha(idx)==bad)
   idx.write_bytes(good)
   check('all three synthetic snapshots unchanged',all(sha(base/(src+'.snapshot.sqlite'))==v['sha256'] for src,v in manifest.items()))
  finally:
   server.shutdown();server.server_close();t.join()
  receipt={'tested_parent_pin':'c524d9eced55b38eb542a495e18ea5b66b61293c','scope':'native federation attach/real loopback-HTTP, real native CLI subprocess; fixture parent JSON envelope only. No historical service/GUI/build/ECO execution, no private snapshots.','checks':checks,'candidate_hashes':{name:sha(base/name) for name in ('federation_host.py','runtime.py','reconcile.py','federar.py')},'production_touched':False}
  print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
