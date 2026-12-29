"""MOTRIZ Fusão successor candidate, explicit clone-only native runtime."""
from pathlib import Path
import argparse,contextlib,hashlib,json,os,sqlite3,sys,shutil,time,threading,re
from http.server import ThreadingHTTPServer
from http.client import HTTPConnection
from urllib.parse import urlparse,parse_qs
if not getattr(sys,"frozen",False):sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from make_payload import VERSIONS,PIN,digest,canonical_digest
from motriz import banco,contrato as C,design as D
MARKER='fusao-clone-marker.json'
READY='fusao-candidate-receipt.json'
def write_json(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def bundle_path():
 return Path(sys._MEIPASS)/'candidate_bundle' if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]/'candidate_bundle'
def profile(path):
 p=Path(path).resolve()
 marker=p/MARKER
 if not p.is_dir() or not marker.is_file() or marker.is_symlink() or json.loads(marker.read_text('utf8'))!={'type':'motriz-fusao-clone-only','version':1}:raise ValueError('explicit QA clone profile required; no installed profile')
 if not (p/'dados'/'motriz.db').is_file() or (p/'dados'/'motriz.db').resolve()!=p/'dados'/'motriz.db':raise ValueError('registry required')
 return p
def manifest(bundle):
 m=json.loads((bundle/'manifest.json').read_text('utf8'))
 expected={(s,v) for s,vs in VERSIONS.items() for v in vs}
 if m['source_pin']!=PIN or {(r['slug'],r['version']) for r in m['versions']}!=expected or len(m['versions'])!=23:raise ValueError('unexpected payload manifest')
 for r in m['versions']:
  prefix='motores/'+r['slug']+'/'+r['version']+'/'
  if any(not k.startswith(prefix) for k in r['files']):raise ValueError('unapproved payload path')
  for rel,h in r['files'].items():
   p=bundle/rel
   if p.resolve()!=p or not p.is_file() or digest(p)!=h:raise ValueError('payload integrity')
  d=bundle/prefix;c=json.loads((d/'motor.json').read_text('utf8'));proof=json.loads((d/'prova_de_fabrica.json').read_text('utf8'))
  if C.validar(c) or canonical_digest(c)!=r['contract_digest'] or proof.get('estado_distribuicao')!='candidata' or proof.get('aprovado') is not True or proof.get('contract_sha256')!=digest(d/'motor.json') or proof.get('motor_sha256')!=digest(d/'motor.py') or digest(d/'prova_de_fabrica.json')!=r['proof_sha']:raise ValueError('proof mismatch')
 return m
def dbfile(p):return p/'dados'/'motriz.db'
def catalog(p):return p/'dados'/'fusao-catalogo.sqlite'
def receipt(p):return p/'dados'/READY
def backup(p,target):
 if target.exists():raise ValueError('backup exists; preserve')
 with contextlib.closing(sqlite3.connect(dbfile(p))) as a,contextlib.closing(sqlite3.connect(target)) as b:a.backup(b)
 with contextlib.closing(sqlite3.connect(target)) as a:assert a.execute('pragma integrity_check').fetchone()==('ok',)
 return digest(target)
def statehash(p):
 with contextlib.closing(sqlite3.connect(dbfile(p))) as c:
  tables=('motores','versoes','provas','treinos','nos','arestas','programas','consumo','retorno','diario')
  # Local clone-only digest; does not export row data.
  return canonical_digest({t:sorted(c.execute('SELECT * FROM '+t).fetchall(),key=repr) for t in tables})
def create_catalog(p,m,legacy=None):
 target=catalog(p)
 if target.exists():raise ValueError('catalog exists; preserve')
 with contextlib.closing(sqlite3.connect(target)) as c,c:
  c.executescript('CREATE TABLE candidates(slug TEXT,version TEXT,contract_sha TEXT,proof_sha TEXT,source TEXT,active INTEGER CHECK(active=0),PRIMARY KEY(slug,version)); CREATE TABLE legacy_metadata(slug TEXT,version TEXT,contract_sha TEXT,origins TEXT,PRIMARY KEY(slug,version,contract_sha));')
  c.executemany('INSERT INTO candidates VALUES(?,?,?,?,?,0)',[(r['slug'],r['version'],r['contract_digest'],r['proof_sha'],'github:'+PIN) for r in m['versions']])
  if legacy is not None:
   legacy=Path(legacy).resolve(); allowed=p/'dados'/'legacy-catalog-index.sqlite'
   if legacy!=allowed or not legacy.is_file():raise ValueError('approved clone-local metadata index required')
   with contextlib.closing(sqlite3.connect(legacy.as_uri()+'?mode=ro&immutable=1',uri=True)) as old:
    placeholders=','.join('?' for _ in VERSIONS); records=old.execute('SELECT slug,versao,contrato_sha256,origens FROM contratos WHERE slug IN ('+placeholders+')',tuple(VERSIONS)).fetchall()
   for slug,v,h,orig in records:
    origins=json.loads(orig)
    if not re.fullmatch(r'[a-f0-9]{64}',h) or not isinstance(origins,list) or not origins or any(x not in ('lab-checkout','lab-instalado','teste-2') for x in origins):raise ValueError('legacy metadata schema')
    c.execute('INSERT INTO legacy_metadata VALUES(?,?,?,?)',(slug,v,h,json.dumps(origins)))
def validate_replay(p,m):
 with contextlib.closing(sqlite3.connect(dbfile(p))) as c:
  for r in m['versions']:
   s,v=r['slug'],r['version'];row=c.execute('SELECT estado,contrato,pasta FROM versoes WHERE slug=? AND versao=?',(s,v)).fetchone()
   if not row or row[0]!='candidata' or canonical_digest(json.loads(row[1]))!=r['contract_digest'] or row[2]!=f'motores/{s}/{v}':raise ValueError('candidate replay mismatch')
   for rel,h in r['files'].items():
    if not (p/rel).is_file() or digest(p/rel)!=h:raise ValueError('changed candidate file')
def prepare(p,bundle,legacy=None):
 p=profile(p);m=manifest(bundle);rpath=receipt(p)
 if rpath.is_file():validate_replay(p,m);return {'new':0,'replay':True}
 if catalog(p).exists():raise ValueError('catalog conflict')
 # Preflight all registered versions and paths before any copy.
 with contextlib.closing(sqlite3.connect(dbfile(p))) as con:
  for r in m['versions']:
   s,v=r['slug'],r['version']
   if con.execute('SELECT 1 FROM versoes WHERE slug=? AND versao=?',(s,v)).fetchone() or (p/'motores'/s/v).exists():raise ValueError('version collision; no overwrite')
 old=statehash(p);bk=p/'dados'/'fusao-rollback.sqlite';bh=backup(p,bk);created=[]
 try:
  with contextlib.closing(sqlite3.connect(dbfile(p))) as c,c:
   c.execute('BEGIN IMMEDIATE')
   for r in m['versions']:
    s,v=r['slug'],r['version'];src=bundle/'motores'/s/v;dst=p/'motores'/s/v
    if dst.exists() or dst.resolve()!=dst:raise ValueError('concurrent path')
    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(src,dst);created.append(dst)
    co=json.loads((src/'motor.json').read_text('utf8'));pr=json.loads((src/'prova_de_fabrica.json').read_text('utf8'))
    if not c.execute('SELECT 1 FROM motores WHERE slug=?',(s,)).fetchone():
     pal=co.get('paleta') or D.paleta(co.get('categoria','geral'),[],None)
     c.execute('INSERT INTO motores VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(s,co['nome'],co.get('categoria','geral'),co.get('descricao',''),co.get('origem','candidato'),json.dumps(co.get('pais',[])),None,D.icone_svg(co.get('categoria','geral'),pal),json.dumps(pal),'candidata',None,time.time(),time.time()))
    c.execute('INSERT INTO versoes VALUES(?,?,?,?,?,?,?,?)',(s,v,'candidata',f'motores/{s}/{v}',json.dumps(co,ensure_ascii=False),json.dumps(C.parametros_padrao(co)),co.get('nota_versao',''),time.time()))
    c.execute('INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,1)',(s,v,time.time(),json.dumps(pr,ensure_ascii=False)))
    c.execute('INSERT INTO diario(quando,slug,texto) VALUES(?,?,?)',(time.time(),s,'fusao candidato '+v))
   create_catalog(p,m,legacy)
  r={'new':23,'before':old,'after':statehash(p),'backup_sha':bh,'source_pin':PIN,'activated':0}
  write_json(rpath,r);validate_replay(p,m);return r
 except Exception:
  # No deletion of pre-existing folders. If DB committed, preserve evidence and refuse implicit cleanup.
  if statehash(p)==old:
   for d in reversed(created):
    if d.resolve()==d and d.is_relative_to(p/'motores') and d.is_dir():shutil.rmtree(d)
   if catalog(p).exists():catalog(p).unlink()
  raise
def rollback(p,bundle):
 p=profile(p);m=manifest(bundle);r=json.loads(receipt(p).read_text('utf8'));validate_replay(p,m)
 if statehash(p)!=r['after']:raise ValueError('registry changed after import; preserve and stop')
 for x in m['versions']:
  folder=p/'motores'/x['slug']/x['version']; actual={f.relative_to(p).as_posix() for f in folder.rglob('*') if f.is_file()}
  if actual!=set(x['files']):raise ValueError('new candidate files exist; preserve all')
 bk=p/'dados'/'fusao-rollback.sqlite'
 if digest(bk)!=r['backup_sha']:raise ValueError('backup mismatch')
 with contextlib.closing(sqlite3.connect(bk)) as a,contextlib.closing(sqlite3.connect(dbfile(p))) as b:a.backup(b)
 assert statehash(p)==r['before']
 for x in m['versions']:
  d=p/'motores'/x['slug']/x['version']
  if d.resolve()!=d or not d.is_relative_to(p/'motores'):raise ValueError('foreign rollback')
  shutil.rmtree(d)
 catalog(p).rename(p/'dados'/'fusao-catalogo-rolledback.sqlite')
 receipt(p).rename(p/'dados'/'fusao-candidate-rolledback.json')
 return {'restored':True,'state_sha':r['before']}
def seed(p):
 p=Path(p).resolve()
 if p.exists():raise ValueError('empty new QA profile required')
 (p/'dados').mkdir(parents=True);(p/'motores').mkdir();write_json(p/MARKER,{'type':'motriz-fusao-clone-only','version':1})
 write_json(p/'dados'/'config.json',{'raiz_programas':str(p),'raizes':[str(p)]})
 with contextlib.closing(sqlite3.connect(dbfile(p))) as c,c:
  c.executescript(banco.ESQUEMA)
  for s in ('ariadne','proteu','janus','folha'):
   old={'nome':s,'versao':'0.1.0','categoria':'validacao','descricao':'synthetic old','entradas':[],'saidas':[]}
   c.execute('INSERT INTO motores VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(s,s,'validacao','synthetic old','fixture','[]','0.1.0','','{}','ok',None,0,0))
   c.execute('INSERT INTO versoes VALUES(?,?,?,?,?,?,?,?)',(s,'0.1.0','ativa',None,json.dumps(old),'{}','fixture',0))
  c.execute("INSERT INTO nos(tipo,nome,dados,peso,criado) VALUES('conceito','fixture','{}',1,0)")
  c.execute("INSERT INTO programas VALUES('fixture','synthetic','{}',0)")
  c.execute("INSERT INTO consumo VALUES('fixture','ariadne','0.1.0')")
  c.execute("INSERT INTO treinos(slug,versao,quando,receita,curva,resultado) VALUES('ariadne','0.1.0',0,'{}','[]','{}')")
 return {'seeded':True,'state_sha':statehash(p)}
def create_server(p):
 from motriz.servico import Fabrica
 from motriz import servidor
 class PreservingFabrica(Fabrica):
  def registrar_embarcados(self):return [] # explicit, transactional import above only
 f=PreservingFabrica(str(p),str(p))
 Base=servidor.criar(f)
 class H(Base):
  def do_GET(self):
   if self.headers.get_all('Host')!=['127.0.0.1:'+str(self.server.server_port)]:return self._env({'erro':'local host required'},403)
   u=urlparse(self.path)
   if u.path=='/api/fusao/status':
    with contextlib.closing(sqlite3.connect(catalog(p).as_uri()+'?mode=ro',uri=True)) as c:
     n,v=c.execute('SELECT count(distinct slug),count(*) FROM candidates').fetchone()
    return self._env({'mode':'clone-candidate','runtime':'native-0.4.2-r24','candidate_slugs':n,'candidate_versions':v,'autoactivated':0,'legacy_metadata_separate':True})
   if u.path=='/api/fusao/catalog':
    q=parse_qs(u.query);s=q.get('slug',[])
    if set(q)!={'slug'} or len(s)!=1 or s[0] not in VERSIONS:return self._env({'erro':'outside allowed candidate scope'},404)
    with contextlib.closing(sqlite3.connect(catalog(p).as_uri()+'?mode=ro',uri=True)) as c:
     return self._env({'slug':s[0],'versions':c.execute('SELECT version,contract_sha,proof_sha,source,active FROM candidates WHERE slug=? ORDER BY version',(s[0],)).fetchall(),'legacy_versions':c.execute('SELECT version,contract_sha,origins FROM legacy_metadata WHERE slug=? ORDER BY version',(s[0],)).fetchall()})
   return super().do_GET()
  def do_POST(self):
   # native 0.4.x actions in a clone; no activation or arbitrary external scanning via candidate loader.
   if self.headers.get_all('Host')!=['127.0.0.1:'+str(self.server.server_port)]:return self._env({'erro':'local host required'},403)
   if urlparse(self.path).path.startswith('/api/fusao/') or urlparse(self.path).path not in ('/api/cain/gerar-r24','/api/cain/feedback-r24','/api/cain/sugerir','/api/cain/construir','/api/cain/feedback'):
    return self._env({'erro':'candidate clone route not admitted'},403)
   return super().do_POST()
 return ThreadingHTTPServer(('127.0.0.1',0),H),f
def selftest(p,bundle,gui=False):
 from motriz import provas
 validate_replay(p,manifest(bundle));server,f=create_server(p);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
 try:
  def call(path):
   with contextlib.closing(HTTPConnection('127.0.0.1',server.server_port,timeout=30)) as h:
    h.request('GET',path);r=h.getresponse();body=r.read();assert r.status==200,path;return body
  assert b'MOTRIZ' in call('/')
  n=json.loads(call('/api/motores'));assert len(n)>=20
  status=json.loads(call('/api/fusao/status'));assert status['candidate_versions']==23
  j=json.loads(call('/api/fusao/catalog?slug=janus'));assert j['versions'][0][-1]==0
  if (p/'dados'/'legacy-catalog-index.sqlite').exists():assert j['legacy_versions'] and len(j['legacy_versions'])==1
  c=json.loads(call('/api/cain/status'));assert isinstance(c,dict) and 'erro' not in c
  src=p/'motores'/'janus'/'0.1.1'
  co=C.ler(str(src));ex=co['exemplos'][0];r=C.rodar(str(src),[{'entrada':ex['entrada'],'parametros':ex.get('parametros',{})}],limite_s=45)
  assert r['resultados'][0]['ok'] and provas.nota(r['resultados'][0]['saida'],ex['esperado'])==1
  native_gui=None
  if gui:
   from motriz import janela
   native_gui,det=janela.testar('http://127.0.0.1:'+str(server.server_port))
   assert native_gui,det
  return {'http':True,'native_catalog':len(n),'candidate_versions':23,'native_executor':True,'cain_status':True,'native_gui':native_gui,'frozen':bool(getattr(sys,'frozen',False))}
 finally:server.shutdown();t.join();server.server_close();f.b.con.close()
def main():
 if len(sys.argv)>2 and sys.argv[1]=='--motriz-executor':
  from motriz import executor
  sys.argv=[sys.argv[0],sys.argv[2]];executor.main();return
 q=argparse.ArgumentParser();q.add_argument('verb',choices=['qa-seed','prepare','selftest','gui-selftest','rollback','open']);q.add_argument('--profile',required=True);q.add_argument('--bundle');q.add_argument('--legacy-index');args=q.parse_args();b=Path(args.bundle).resolve() if args.bundle else bundle_path().resolve()
 if args.verb=='qa-seed':print(json.dumps(seed(args.profile)));return
 p=profile(args.profile)
 if args.verb=='prepare':result=prepare(p,b,args.legacy_index)
 elif args.verb=='rollback':result=rollback(p,b)
 elif args.verb in ('selftest','gui-selftest'):result=selftest(p,b,args.verb=='gui-selftest')
 else:
  validate_replay(p,manifest(b));from motriz import janela
  server,f=create_server(p);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  try:result={'window':janela.abrir('http://127.0.0.1:'+str(server.server_port),pasta_dados=str(p/'dados'))}
  finally:server.shutdown();t.join();server.server_close();f.b.con.close()
 print(json.dumps(result))
if __name__=='__main__':main()
