"""Opt-in read-only overlay for reviewed MOTRIZ 0.5 API; local proof only."""
import json,re,secrets,sqlite3,subprocess,sys,threading
from contextlib import closing
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from reconcile import validate_index_policy
from runtime import read_selection
BASE=(Path.home()/'Documents'/'GitHub'/'MOTRIZ-fusao-staging-20261222') if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
lock=threading.Lock()
SOURCES=('lab-checkout','teste-2')
def cli(verb,arg=None):
 if verb not in ('select','rollback','run-eco') or (verb=='select' and arg not in SOURCES):raise ValueError()
 if getattr(sys,'frozen',False):
  import hashlib
  exe=Path(sys.executable).with_name('MOTRIZ-Federacao-0.5.1.exe')
  if hashlib.sha256(exe.read_bytes()).hexdigest()!='dec5df74633c5b5e3cd2aa1a9f1c98005418351eba07ce5a4db392da3706248f':raise ValueError('runner integrity')
  cmd=[str(exe),verb]
 else:cmd=[sys.executable,'-B',str(BASE/'runtime.py'),verb]
 run=subprocess.run(cmd+([arg] if arg is not None else []),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
  stdin=subprocess.DEVNULL,capture_output=True,timeout=8,check=True)
 return json.loads(run.stdout)
def attach(handler,web):
 web=Path(web)
 token=secrets.token_hex(24)
 class H(handler):
  def origin(self):return f'http://127.0.0.1:{self.server.server_port}'
  def local(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
  def select_state(self):
   p=BASE/'runtime-selection.json'
   return read_selection(p)
  def serve_file(self,path,mime,transform=lambda s:s):
   if not path.is_file():return self._env({'erro':'painel ainda não integrado'},404)
   b=transform(path.read_text(encoding='utf-8-sig')).encode()
   self.send_response(200);self.send_header('Content-Type',mime+'; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  def do_GET(self):
   if not self.local():return self._env({'erro':'host local obrigatório'},403)
   u=urlparse(self.path)
   if u.path in ('/api/federacao/status','/api/federacao/catalog'):
    try:
     with lock, closing(sqlite3.connect((BASE/'federacao-candidata.sqlite').as_uri()+'?mode=ro',uri=True)) as c:
      validate_index_policy(c)
      selection=self.select_state()
      if u.path=='/api/federacao/status':
       sl,co=c.execute('select count(distinct slug),count(*) from contratos').fetchone()
       return self._env(dict(selection,version='0.5.1-fusao-candidato',mode='read-only-origins',counts={'slugs':sl,'contracts':co}))
      q=parse_qs(u.query);values=q.get('slug',[])
      if set(q)!={'slug'} or len(values)!=1 or not re.fullmatch(r'[a-z0-9_-]{1,80}',values[0]):return self._env({'erro':'slug invalido'},422)
      rows=c.execute('select versao,contrato_sha256,origens from contratos where slug=? order by versao,contrato_sha256',(values[0],)).fetchall()
      return self._env({'selection':selection,'source_candidates':[[v,h,json.loads(origins)] for v,h,origins in rows]})
    except (ValueError,sqlite3.Error,OSError,TypeError):
     return self._env({'erro':'metadados de federacao indisponiveis ou invalidos'},409)
   if u.path=='/federacao.html':
    return self.serve_file(web/'federacao.html','text/html',lambda s:s.replace('name="motriz-federacao-token" content=""', 'name="motriz-federacao-token" content="'+token+'"'))
   if u.path in ('/federacao.mjs','/federacao.css'):
    return self.serve_file(web/u.path[1:],'text/javascript' if u.path.endswith('.mjs') else 'text/css')
   if u.path=='/':
    return self.serve_file(web/'index.html','text/html',lambda s:s.replace('</body>','<p><a href="/federacao.html">Federação candidata</a></p></body>'))
   if u.path in ('/app.js','/app.css','/icone.svg','/icone.png','/icone.ico','/api/motores','/api/design','/api/conexoes','/api/grafo'):
    return super().do_GET()
   return self._env({'erro':'rota fora desta edição de prova'},404)
  def do_POST(self):
   if not self.local() or self.headers.get('Origin')!=self.origin() or self.headers.get('X-Motriz-Federacao')!=token:return self._env({'erro':'requer autorização local'},403)
   p=urlparse(self.path).path
   try:
    n=int(self.headers.get('Content-Length','-1'))
    if not 0<n<=1024:raise ValueError()
    d=json.loads(self.rfile.read(n))
    with lock:
     with closing(sqlite3.connect((BASE/'federacao-candidata.sqlite').as_uri()+'?mode=ro',uri=True)) as c:
      validate_index_policy(c)
      self.select_state()
     if p=='/api/federacao/select' and isinstance(d,dict) and set(d)=={'source'} and d['source'] in SOURCES:r=cli('select',d['source'])
     elif p=='/api/federacao/rollback' and d=={}:r=cli('rollback')
     elif p=='/api/federacao/eco-fixture' and d=={}:r=cli('run-eco')
     else:raise ValueError()
    return self._env(r)
   except (sqlite3.Error,OSError):return self._env({'erro':'metadados de federacao indisponiveis ou invalidos'},409)
   except (ValueError,subprocess.SubprocessError,TypeError):return self._env({'erro':'pedido inválido ou fixture indisponível'},422)
 return H,token
