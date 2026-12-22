"""MOTRIZ 0.5 source overlay: local and read-only except explicit federation selection."""
import json,sys,threading,tempfile,shutil
from pathlib import Path
from http.server import ThreadingHTTPServer
from http.client import HTTPConnection
from federation_host import attach,BASE

def main():
 frozen=getattr(sys,'frozen',False)
 if frozen:web=Path(sys._MEIPASS)/'overlay-web'/'web'
 else:
  web=BASE/'overlay-web'/'web'
  sys.path.insert(0,str(Path.home()/'Downloads'/'MOTORES-ORIGAMI'/'motriz-0.5.0-teste-2'))
 from motriz import servidor,janela
 from motriz.servico import Fabrica
 servidor.WEB=str(web)
 with tempfile.TemporaryDirectory(dir=BASE,ignore_cleanup_errors=True) as t:
  local=Path(t);(local/'dados').mkdir()
  shutil.copyfile(BASE/'teste-2.snapshot.sqlite',local/'dados'/'motriz.db')
  f=Fabrica(str(local),str(local))
  h,token=attach(servidor.criar(f),web)
  with ThreadingHTTPServer(('127.0.0.1',0),h) as app:
   t=threading.Thread(target=app.serve_forever,daemon=True);t.start()
   origin=f'http://127.0.0.1:{app.server_port}'
   try:
    if sys.argv[1:]==['--selftest']:
     c=HTTPConnection('127.0.0.1',app.server_port,timeout=10)
     try:
      def call(method,path,status,body=None):
       c.request(method,path,body,{'Origin':origin,'X-Motriz-Federacao':token})
       r=c.getresponse();b=r.read()
       if r.status!=status:raise RuntimeError(f'HTTP {r.status}')
       return b
      assert b'federacao.html' in call('GET','/',200)
      assert token.encode() in call('GET','/federacao.html',200)
      x=json.loads(call('GET','/api/federacao/status',200))
      assert x['counts']=={'slugs':610,'contracts':680}
      e=json.loads(call('POST','/api/federacao/eco-fixture',200,b'{}'))
      assert e['result_sha256']=='806c5c8f2b718fd70ad8dd50e963db24719148c760c3c64258b2d0699b8530fb'
      proof={'version':'0.5.1-fusao-candidato','passed':True,'counts':x['counts'],'eco':e,'gui_opened':False}
      (BASE/'studio-selftest.json').write_text(json.dumps(proof,indent=2),encoding='utf8')
     finally:c.close()
    elif not sys.argv[1:]:janela.abrir(origin+'/',pasta_dados=str(local/'dados'))
    else:raise SystemExit(2)
   finally:app.shutdown();t.join();f.b.con.close()
if __name__=='__main__':
 try:main()
 except Exception as exc:
  import traceback
  (BASE/'studio-selftest-error.txt').write_text(traceback.format_exc(),encoding='utf8')
  raise SystemExit(1)
