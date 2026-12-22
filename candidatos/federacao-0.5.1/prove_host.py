"""Proof of the source 0.5 UI and federation routes in a discarded test profile."""
import json,threading,sys,tempfile,shutil
from pathlib import Path
from http.server import ThreadingHTTPServer
from http.client import HTTPConnection
from federation_host import attach,BASE
s=Path.home()/'Downloads'/'MOTORES-ORIGAMI'/'motriz-0.5.0-teste-2'
sys.path.insert(0,str(s))
from motriz.servidor import criar
from motriz.servico import Fabrica
with tempfile.TemporaryDirectory(dir=BASE) as temp:
 root=Path(temp);(root/'dados').mkdir();shutil.copyfile(BASE/'teste-2.snapshot.sqlite',root/'dados'/'motriz.db')
 f=Fabrica(str(root),str(root))
 h,token=attach(criar(f),BASE/'overlay-web'/'web')
 with ThreadingHTTPServer(('127.0.0.1',0),h) as server:
  thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  c=HTTPConnection('127.0.0.1',server.server_port,timeout=12)
  def call(method,path,status,body=None,auth=True):
   c.request(method,path,None if body is None else json.dumps(body),{'Origin':f'http://127.0.0.1:{server.server_port}','X-Motriz-Federacao':token if auth else '-','Content-Type':'application/json'})
   r=c.getresponse();b=r.read();assert r.status==status,(r.status,b[:150]);return b
  try:
   assert b'/federacao.html' in call('GET','/',200)
   assert token.encode() in call('GET','/federacao.html',200)
   assert b'X-Motriz-Federacao' in call('GET','/federacao.mjs',200)
   assert call('GET','/federacao.css',200)
   orig=json.loads(call('GET','/api/motores',200))
   state=json.loads(call('GET','/api/federacao/status',200))
   assert state['counts']=={'slugs':610,'contracts':680}
   cat=json.loads(call('GET','/api/federacao/catalog?slug=eco',200));assert len(cat['source_candidates'])==1
   call('POST','/api/federacao/select',403,{'source':'teste-2'},False)
   call('POST','/api/federacao/select',422,{'source':'invalid'})
   call('POST','/api/federacao/select',200,{'source':'teste-2'})
   proof=json.loads(call('POST','/api/federacao/eco-fixture',200,{}));assert proof['origin']=='teste-2'
   old=json.loads(call('POST','/api/federacao/rollback',200,{}));assert old['current']=='lab-checkout'
   assert call('POST','/api/ativar',422,{})
   print(json.dumps(dict(native_05_ui=True,native_05_motor_metadata=len(orig),origin_catalog=state['counts'],eco=proof,rollback=True,legacy_write_blocked=True)))
  finally:c.close();server.shutdown();thread.join();f.b.con.close()
